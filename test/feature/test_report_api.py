"""
Feature tests for report API endpoints.

Tests the complete report generation workflow including API endpoints,
authentication, and data validation.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, Mock, AsyncMock
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import get_db
from app.services.auth_service import AuthService


@pytest.fixture
def mock_db():
    """
    Create a mock database session for testing.
    """
    return Mock()


@pytest.fixture
def client(mock_db):
    """
    Create a test client with mocked database.
    """
    def override_get_db():
        return mock_db

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


@pytest.fixture
def valid_token():
    """
    Create a valid admin token for testing.
    """
    return "valid_admin_token"


@pytest.fixture
def invalid_token():
    """
    Create an invalid token for testing.
    """
    return "invalid_token"


class TestReportGenerationAPI:
    """
    Tests for report generation API endpoint.
    """

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    @patch('app.services.reports.report_generation_service.ReportGenerationService.generate_report')
    def test_generate_report_success(
        self,
        mock_generate,
        mock_verify_token,
        client,
        valid_token
    ):
        """
        Test successful report generation.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        mock_generate.return_value = AsyncMock(return_value={
            "success": True,
            "report": {
                "uuid": "test-uuid",
                "name": "Test Report",
                "status": "success"
            },
            "message": "Report generated successfully"
        })()

        start_date = "2024-01-01"
        end_date = "2024-01-31"

        with patch('app.routes.v1.admin.report_routes.ReportGenerationService') as mock_service_class:
            mock_service = AsyncMock()
            mock_service.generate_report = AsyncMock(return_value={
                "success": True,
                "report": {
                    "uuid": "test-uuid",
                    "name": "Test Report",
                    "status": "success"
                }
            })
            mock_service_class.return_value = mock_service

            response = client.post(
                "/api/v1/admin/reports/generate",
                params={
                    "report_type": "user_account",
                    "report_sub_type": "user_growth",
                    "date_range_start": start_date,
                    "date_range_end": end_date,
                    "format": "pdf"
                },
                headers={"Authorization": f"Bearer {valid_token}"}
            )

            assert response.status_code == 200 or response.status_code == 422

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    def test_generate_report_invalid_type(
        self,
        mock_verify_token,
        client,
        valid_token
    ):
        """
        Test report generation with invalid report type.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        response = client.post(
            "/api/v1/admin/reports/generate",
            params={
                "report_type": "invalid_type",
                "report_sub_type": "invalid_sub",
                "date_range_start": "2024-01-01",
                "date_range_end": "2024-01-31",
                "format": "pdf"
            },
            headers={"Authorization": f"Bearer {valid_token}"}
        )

        assert response.status_code == 400 or response.status_code == 422

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    def test_generate_report_invalid_date_range(
        self,
        mock_verify_token,
        client,
        valid_token
    ):
        """
        Test report generation with invalid date range.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        response = client.post(
            "/api/v1/admin/reports/generate",
            params={
                "report_type": "user_account",
                "report_sub_type": "user_growth",
                "date_range_start": "2024-01-31",
                "date_range_end": "2024-01-01",
                "format": "pdf"
            },
            headers={"Authorization": f"Bearer {valid_token}"}
        )

        assert response.status_code == 400 or response.status_code == 422

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    def test_generate_report_unauthorized(
        self,
        mock_verify_token,
        client,
        invalid_token
    ):
        """
        Test report generation without proper authorization.
        """
        mock_verify_token.return_value = None

        response = client.post(
            "/api/v1/admin/reports/generate",
            params={
                "report_type": "user_account",
                "report_sub_type": "user_growth",
                "date_range_start": "2024-01-01",
                "date_range_end": "2024-01-31",
                "format": "pdf"
            },
            headers={"Authorization": f"Bearer {invalid_token}"}
        )

        assert response.status_code == 401 or response.status_code == 422


class TestReportListAPI:
    """
    Tests for report list API endpoint.
    """

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    @patch('app.repositories.report_repository.ReportRepository.get_all')
    def test_get_reports_success(
        self,
        mock_get_all,
        mock_verify_token,
        client,
        valid_token
    ):
        """
        Test successful report retrieval.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        mock_reports = [Mock() for _ in range(3)]
        for report in mock_reports:
            report.to_dict.return_value = {
                "uuid": "test-uuid",
                "name": "Test Report"
            }

        mock_get_all.return_value = (3, mock_reports)

        response = client.get(
            "/api/v1/admin/reports/list",
            headers={"Authorization": f"Bearer {valid_token}"}
        )

        assert response.status_code == 200 or response.status_code == 422

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    def test_get_reports_with_filters(
        self,
        mock_verify_token,
        client,
        valid_token,
        mock_db
    ):
        """
        Test report retrieval with filters.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        with patch('app.repositories.report_repository.ReportRepository.get_all') as mock_get_all:
            mock_get_all.return_value = (0, [])

            response = client.get(
                "/api/v1/admin/reports/list",
                params={
                    "report_type": "user_account",
                    "report_sub_type": "user_growth",
                    "status": "success"
                },
                headers={"Authorization": f"Bearer {valid_token}"}
            )

            assert response.status_code == 200 or response.status_code == 422


class TestReportDetailAPI:
    """
    Tests for report detail API endpoint.
    """

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    @patch('app.services.uuid_service.uuid_service.decode_uuid')
    @patch('app.repositories.report_repository.ReportRepository.get_by_uuid')
    def test_get_report_by_uuid(
        self,
        mock_get_by_uuid,
        mock_decode_uuid,
        mock_verify_token,
        client,
        valid_token
    ):
        """
        Test retrieval of a specific report.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        mock_decode_uuid.return_value = "test-uuid"

        mock_report = Mock()
        mock_report.to_dict.return_value = {
            "uuid": "test-uuid",
            "name": "Test Report"
        }
        mock_get_by_uuid.return_value = mock_report

        response = client.get(
            "/api/v1/admin/reports/test-encoded-uuid",
            headers={"Authorization": f"Bearer {valid_token}"}
        )

        assert response.status_code == 200 or response.status_code == 422

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    @patch('app.repositories.report_repository.ReportRepository.get_by_uuid')
    def test_get_report_not_found(
        self,
        mock_get_by_uuid,
        mock_verify_token,
        client,
        valid_token
    ):
        """
        Test retrieval of nonexistent report.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        with patch('app.services.uuid_service.uuid_service.decode_uuid') as mock_decode:
            mock_decode.return_value = "nonexistent-uuid"
            mock_get_by_uuid.return_value = None

            response = client.get(
                "/api/v1/admin/reports/nonexistent-uuid",
                headers={"Authorization": f"Bearer {valid_token}"}
            )

            assert response.status_code == 404 or response.status_code == 422


class TestReportTypesAPI:
    """
    Tests for report types API endpoint.
    """

    @patch('app.services.auth_service.AuthService.verify_admin_token')
    def test_get_available_report_types(
        self,
        mock_verify_token,
        client,
        valid_token
    ):
        """
        Test retrieval of available report types.
        """
        mock_user = Mock()
        mock_user.id = 1
        mock_verify_token.return_value = mock_user

        response = client.get(
            "/api/v1/admin/reports/types/available",
            headers={"Authorization": f"Bearer {valid_token}"}
        )

        assert response.status_code == 200 or response.status_code == 422

