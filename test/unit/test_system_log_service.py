import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import date, datetime
from app.services.system_log_service import SystemLogService
from app.constants.error_types import (
    ERROR_INVALID_INPUT,
    ERROR_INTERNAL_SERVER_ERROR
)


@pytest.fixture
def system_log_service():
    """
    Create a SystemLogService instance for testing.
    """
    return SystemLogService()


@pytest.fixture
def sample_log_entries():
    """
    Create sample log entries for testing.
    """
    return [
        {
            "timestamp": "2025-11-28T18:26:51.020288",
            "level": "ERROR",
            "error_id": "test-error-1",
            "error_type": "TEST_ERROR",
            "message": "Test error 1"
        },
        {
            "timestamp": "2025-11-28T19:26:51.020288",
            "level": "ERROR",
            "error_id": "test-error-2",
            "error_type": "TEST_ERROR",
            "message": "Test error 2"
        },
        {
            "timestamp": "2025-11-28T20:26:51.020288",
            "level": "ERROR",
            "error_id": "test-error-3",
            "error_type": "TEST_ERROR",
            "message": "Test error 3"
        }
    ]


class TestSystemLogService:
    """
    Test suite for SystemLogService.
    """
    
    @patch('app.services.system_log_service.SystemLogRepository')
    def test_get_logs_success(self, mock_repo_class, system_log_service, sample_log_entries):
        """
        Test successfully getting logs with pagination.
        """
        mock_repo = Mock()
        mock_repo.filter_logs_by_date_range.return_value = sample_log_entries
        system_log_service.log_repository = mock_repo
        
        result = system_log_service.get_logs(page=1, per_page=2)
        
        assert result["success"] is True
        assert "data" in result
        assert len(result["data"]["items"]) == 2
        assert result["data"]["total"] == 3
        assert result["data"]["page"] == 1
        assert result["data"]["per_page"] == 2
        assert result["data"]["total_pages"] == 2
        assert result["data"]["has_next"] is True
        assert result["data"]["has_prev"] is False
    
    @patch('app.services.system_log_service.SystemLogRepository')
    def test_get_logs_pagination_second_page(self, mock_repo_class, system_log_service, sample_log_entries):
        """
        Test getting logs for the second page.
        """
        mock_repo = Mock()
        mock_repo.filter_logs_by_date_range.return_value = sample_log_entries
        system_log_service.log_repository = mock_repo
        
        result = system_log_service.get_logs(page=2, per_page=2)
        
        assert result["success"] is True
        assert len(result["data"]["items"]) == 1
        assert result["data"]["page"] == 2
        assert result["data"]["has_next"] is False
        assert result["data"]["has_prev"] is True
    
    @patch('app.services.system_log_service.SystemLogRepository')
    def test_get_logs_with_date_filters(self, mock_repo_class, system_log_service, sample_log_entries):
        """
        Test getting logs with date filters.
        """
        mock_repo = Mock()
        mock_repo.filter_logs_by_date_range.return_value = sample_log_entries
        system_log_service.log_repository = mock_repo
        
        result = system_log_service.get_logs(
            page=1,
            per_page=50,
            start_date="2025-11-28",
            end_date="2025-11-30"
        )
        
        assert result["success"] is True
        mock_repo.filter_logs_by_date_range.assert_called_once()
    
    def test_get_logs_invalid_start_date_format(self, system_log_service):
        """
        Test getting logs with invalid start date format.
        """
        result = system_log_service.get_logs(start_date="invalid-date")
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "start_date format" in result["error_message"]
    
    def test_get_logs_invalid_end_date_format(self, system_log_service):
        """
        Test getting logs with invalid end date format.
        """
        result = system_log_service.get_logs(end_date="invalid-date")
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "end_date format" in result["error_message"]
    
    def test_get_logs_start_date_after_end_date(self, system_log_service):
        """
        Test getting logs when start date is after end date.
        """
        result = system_log_service.get_logs(
            start_date="2025-11-30",
            end_date="2025-11-28"
        )
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "start_date cannot be after end_date" in result["error_message"]
    
    def test_get_logs_invalid_page_number(self, system_log_service):
        """
        Test getting logs with invalid page number.
        """
        result = system_log_service.get_logs(page=0)
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "Page number must be greater than 0" in result["error_message"]
    
    def test_get_logs_invalid_per_page_too_small(self, system_log_service):
        """
        Test getting logs with per_page too small.
        """
        result = system_log_service.get_logs(per_page=0)
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "per_page must be between 1 and 1000" in result["error_message"]
    
    def test_get_logs_invalid_per_page_too_large(self, system_log_service):
        """
        Test getting logs with per_page too large.
        """
        result = system_log_service.get_logs(per_page=2000)
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "per_page must be between 1 and 1000" in result["error_message"]
    
    @patch('app.services.system_log_service.SystemLogRepository')
    def test_get_logs_empty_result(self, mock_repo_class, system_log_service):
        """
        Test getting logs when no logs are found.
        """
        mock_repo = Mock()
        mock_repo.filter_logs_by_date_range.return_value = []
        system_log_service.log_repository = mock_repo
        
        result = system_log_service.get_logs(page=1, per_page=50)
        
        assert result["success"] is True
        assert len(result["data"]["items"]) == 0
        assert result["data"]["total"] == 0
        assert result["data"]["total_pages"] == 0
    
    @patch('app.services.system_log_service.SystemLogRepository')
    def test_get_logs_exception_handling(self, mock_repo_class, system_log_service):
        """
        Test exception handling in get_logs.
        """
        mock_repo = Mock()
        mock_repo.filter_logs_by_date_range.side_effect = Exception("Test exception")
        system_log_service.log_repository = mock_repo
        
        result = system_log_service.get_logs(page=1, per_page=50)
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
        assert "Failed to retrieve system logs" in result["error_message"]
    
    @patch('app.services.system_log_service.SystemLogRepository')
    def test_get_logs_sorted_by_timestamp(self, mock_repo_class, system_log_service):
        """
        Test that logs are sorted by timestamp in descending order.
        """
        mock_repo = Mock()
        unsorted_logs = [
            {"timestamp": "2025-11-28T10:00:00", "message": "First"},
            {"timestamp": "2025-11-28T12:00:00", "message": "Second"},
            {"timestamp": "2025-11-28T11:00:00", "message": "Third"}
        ]
        mock_repo.filter_logs_by_date_range.return_value = unsorted_logs
        system_log_service.log_repository = mock_repo
        
        result = system_log_service.get_logs(page=1, per_page=50)
        
        assert result["success"] is True
        items = result["data"]["items"]
        assert items[0]["timestamp"] == "2025-11-28T12:00:00"
        assert items[1]["timestamp"] == "2025-11-28T11:00:00"
        assert items[2]["timestamp"] == "2025-11-28T10:00:00"















