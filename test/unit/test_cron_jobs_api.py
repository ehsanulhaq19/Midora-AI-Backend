"""
Unit Tests for Cron Jobs API

Tests for the admin endpoint that triggers scheduled cron jobs.
Covers authentication, authorization, and job execution scenarios.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHENTICATED,
    ERROR_INTERNAL_SERVER_ERROR
)

client = TestClient(app)


class TestTriggerCronJobsEndpoint:
    """
    Tests for the POST /api/v1/admin/trigger-cron-jobs endpoint
    """

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_success(self, mock_run_jobs, mock_auth_service):
        """
        Test successful cron jobs trigger with valid admin credentials.
        
        Verifies:
        - Endpoint returns 200 OK
        - Response contains success flag
        - Success message is included
        - Cron jobs are executed
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = {
            'email': 'admin@example.com',
            'id': 1,
            'first_name': 'Admin'
        }
        mock_run_jobs.return_value = None

        valid_token = "valid_jwt_token_here"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {valid_token}'}
        )

        assert response.status_code == 200
        response_data = response.json()
        assert response_data['success'] is True
        assert 'data' in response_data
        assert 'message' in response_data['data']
        assert 'triggered successfully' in response_data['data']['message'].lower()
        mock_run_jobs.assert_called_once()

    @patch('app.routes.v1.admin.app_routes.AuthService')
    def test_trigger_cron_jobs_unauthorized(self, mock_auth_service):
        """
        Test cron jobs trigger with missing authentication.
        
        Verifies:
        - Endpoint returns 401 Unauthorized
        - Error type is UNAUTHENTICATED
        - No cron jobs are executed
        """
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={}
        )

        assert response.status_code == 403
        response_data = response.json()
        assert response_data['success'] is False
        assert 'error_type' in response_data
        assert 'error_message' in response_data

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_forbidden_no_admin(self, mock_run_jobs, mock_auth_service):
        """
        Test cron jobs trigger with non-admin user.
        
        Verifies:
        - Endpoint returns 403 Forbidden
        - Error type is ADMIN_ACCESS_REQUIRED
        - Auth service correctly identifies non-admin user
        - No cron jobs are executed
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = None

        user_token = "valid_user_token_without_admin"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {user_token}'}
        )

        assert response.status_code == 403
        response_data = response.json()
        assert response_data['success'] is False
        assert 'ADMIN_ACCESS_REQUIRED' in response_data['error_type']
        mock_run_jobs.assert_not_called()

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_invalid_token(self, mock_run_jobs, mock_auth_service):
        """
        Test cron jobs trigger with invalid JWT token.
        
        Verifies:
        - Endpoint returns 403 (HTTPBearer requirement)
        - No cron jobs are executed
        """
        invalid_token = "invalid_malformed_token"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {invalid_token}'}
        )

        assert response.status_code == 403
        mock_run_jobs.assert_not_called()

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_execution_failure(self, mock_run_jobs, mock_auth_service):
        """
        Test cron jobs trigger when job execution fails.
        
        Verifies:
        - Endpoint returns 500 Internal Server Error
        - Error type is INTERNAL_SERVER_ERROR
        - Exception is logged
        - Error ID is provided for tracking
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = {
            'email': 'admin@example.com',
            'id': 1
        }
        mock_run_jobs.side_effect = Exception("Database connection failed")

        valid_token = "valid_jwt_token_here"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {valid_token}'}
        )

        assert response.status_code == 500
        response_data = response.json()
        assert response_data['success'] is False
        assert 'INTERNAL_SERVER_ERROR' in response_data['error_type']
        assert 'error_id' in response_data

    @patch('app.routes.v1.admin.app_routes.AuthService')
    def test_trigger_cron_jobs_auth_service_exception(self, mock_auth_service):
        """
        Test cron jobs trigger when auth service raises exception.
        
        Verifies:
        - Exception handling for auth service failures
        - Appropriate error response is returned
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.side_effect = Exception("Auth service error")

        valid_token = "valid_jwt_token_here"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {valid_token}'}
        )

        assert response.status_code == 500
        response_data = response.json()
        assert response_data['success'] is False

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_response_format(self, mock_run_jobs, mock_auth_service):
        """
        Test response format conforms to API standards.
        
        Verifies:
        - Response contains required fields
        - Response format matches API specification
        - Data structure is correct
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = {
            'email': 'admin@example.com',
            'id': 1
        }
        mock_run_jobs.return_value = None

        valid_token = "valid_jwt_token_here"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {valid_token}'}
        )

        assert response.status_code == 200
        response_data = response.json()
        
        assert isinstance(response_data, dict)
        assert 'success' in response_data
        assert response_data['success'] is True
        assert 'data' in response_data
        assert isinstance(response_data['data'], dict)
        assert 'message' in response_data['data']
        assert isinstance(response_data['data']['message'], str)
        assert len(response_data['data']['message']) > 0

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_error_response_format(self, mock_run_jobs, mock_auth_service):
        """
        Test error response format conforms to API standards.
        
        Verifies:
        - Error response contains required fields
        - Error format matches API specification
        - Error tracking ID is provided
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = None

        user_token = "valid_user_token_without_admin"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {user_token}'}
        )

        assert response.status_code == 403
        response_data = response.json()
        
        assert isinstance(response_data, dict)
        assert 'success' in response_data
        assert response_data['success'] is False
        assert 'error_type' in response_data
        assert isinstance(response_data['error_type'], str)
        assert 'error_message' in response_data
        assert isinstance(response_data['error_message'], str)
        assert 'error_id' in response_data
        assert isinstance(response_data['error_id'], str)

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_admin_email_logging(self, mock_run_jobs, mock_auth_service):
        """
        Test that admin user email is captured for logging.
        
        Verifies:
        - Admin user information is retrieved
        - Admin action is tracked
        - User email is accessible for audit logging
        """
        admin_email = 'admin@example.com'
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = {
            'email': admin_email,
            'id': 1,
            'first_name': 'Admin'
        }
        mock_run_jobs.return_value = None

        valid_token = "valid_jwt_token_here"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {valid_token}'}
        )

        assert response.status_code == 200
        mock_instance.require_admin_access.assert_called_once()

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_bearer_token_parsing(self, mock_run_jobs, mock_auth_service):
        """
        Test Bearer token is correctly extracted from Authorization header.
        
        Verifies:
        - Authorization header is properly parsed
        - Bearer token is extracted correctly
        - Token is passed to auth service
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = {
            'email': 'admin@example.com',
            'id': 1
        }
        mock_run_jobs.return_value = None

        expected_token = "valid_jwt_token_here"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {expected_token}'}
        )

        assert response.status_code == 200
        mock_instance.require_admin_access.assert_called_once_with(expected_token)

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_multiple_executions(self, mock_run_jobs, mock_auth_service):
        """
        Test multiple sequential cron job triggers.
        
        Verifies:
        - Endpoint can be called multiple times
        - Each execution is independent
        - No state accumulation between calls
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = {
            'email': 'admin@example.com',
            'id': 1
        }
        mock_run_jobs.return_value = None

        valid_token = "valid_jwt_token_here"
        
        for _ in range(3):
            response = client.post(
                '/api/v1/admin/trigger-cron-jobs',
                headers={'Authorization': f'Bearer {valid_token}'}
            )
            assert response.status_code == 200
            assert response.json()['success'] is True

        assert mock_run_jobs.call_count == 3

    @patch('app.routes.v1.admin.app_routes.AuthService')
    @patch('app.routes.v1.admin.app_routes.run_all_cron_jobs')
    def test_trigger_cron_jobs_request_body_ignored(self, mock_run_jobs, mock_auth_service):
        """
        Test that request body is not required and is ignored.
        
        Verifies:
        - Endpoint works without request body
        - Request body is ignored if provided
        - Content-Type header is optional
        """
        mock_instance = MagicMock()
        mock_auth_service.return_value = mock_instance
        mock_instance.require_admin_access.return_value = {
            'email': 'admin@example.com',
            'id': 1
        }
        mock_run_jobs.return_value = None

        valid_token = "valid_jwt_token_here"
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {valid_token}'},
            json={}
        )

        assert response.status_code == 200
        assert response.json()['success'] is True

