import pytest
import json
import tempfile
import shutil
from pathlib import Path
from datetime import date, datetime
from app.repositories.system_log_repository import SystemLogRepository


@pytest.fixture
def temp_logs_dir():
    """
    Create a temporary logs directory for testing.
    """
    temp_dir = tempfile.mkdtemp()
    logs_dir = Path(temp_dir) / "logs" / "error"
    logs_dir.mkdir(parents=True)
    yield logs_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def system_log_repo(temp_logs_dir, monkeypatch):
    """
    Create a SystemLogRepository instance with temporary logs directory.
    """
    repo = SystemLogRepository()
    monkeypatch.setattr(repo, "logs_dir", temp_logs_dir.parent.parent)
    monkeypatch.setattr(repo, "error_logs_dir", temp_logs_dir)
    return repo


@pytest.fixture
def sample_log_entry():
    """
    Create a sample log entry for testing.
    """
    return {
        "timestamp": "2025-11-28T18:26:51.020288",
        "level": "ERROR",
        "error_id": "test-error-id-123",
        "error_type": "TEST_ERROR",
        "message": "Test error message",
        "status_code": 500,
        "details": {"test": "data"},
        "user_id": 1,
        "request_id": "test-request-id",
        "endpoint": "/api/test",
        "method": "GET",
        "ip_address": "127.0.0.1",
        "user_agent": "test-agent"
    }


def create_log_file(logs_dir: Path, filename: str, entries: list):
    """
    Helper function to create a log file with entries.
    """
    log_file = logs_dir / filename
    with open(log_file, 'w', encoding='utf-8') as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    return log_file


class TestSystemLogRepository:
    """
    Test suite for SystemLogRepository.
    """
    
    def test_get_log_files_for_date_existing_file(self, system_log_repo, temp_logs_dir):
        """
        Test getting log files for a specific date when file exists.
        """
        test_date = date(2025, 11, 28)
        log_file = create_log_file(temp_logs_dir, "error_2025-11-28.log", [])
        
        files = system_log_repo.get_log_files_for_date(test_date)
        
        assert len(files) == 1
        assert files[0] == log_file
    
    def test_get_log_files_for_date_nonexistent_file(self, system_log_repo):
        """
        Test getting log files for a specific date when file doesn't exist.
        """
        test_date = date(2025, 12, 31)
        
        files = system_log_repo.get_log_files_for_date(test_date)
        
        assert len(files) == 0
    
    def test_get_log_files_for_date_all_files(self, system_log_repo, temp_logs_dir):
        """
        Test getting all log files when no date is specified.
        """
        create_log_file(temp_logs_dir, "error_2025-11-28.log", [])
        create_log_file(temp_logs_dir, "error_2025-11-29.log", [])
        create_log_file(temp_logs_dir, "error_2025-11-30.log", [])
        
        files = system_log_repo.get_log_files_for_date(None)
        
        assert len(files) == 3
    
    def test_read_log_file_single_entry(self, system_log_repo, temp_logs_dir, sample_log_entry):
        """
        Test reading a log file with a single entry.
        """
        log_file = create_log_file(temp_logs_dir, "error_2025-11-28.log", [sample_log_entry])
        
        entries = system_log_repo.read_log_file(log_file)
        
        assert len(entries) == 1
        assert entries[0]["error_id"] == sample_log_entry["error_id"]
        assert entries[0]["_line_number"] == 1
        assert entries[0]["_file_name"] == "error_2025-11-28.log"
    
    def test_read_log_file_multiple_entries(self, system_log_repo, temp_logs_dir, sample_log_entry):
        """
        Test reading a log file with multiple entries.
        """
        entries_data = [sample_log_entry, {**sample_log_entry, "error_id": "test-error-id-456"}]
        log_file = create_log_file(temp_logs_dir, "error_2025-11-28.log", entries_data)
        
        entries = system_log_repo.read_log_file(log_file)
        
        assert len(entries) == 2
        assert entries[0]["_line_number"] == 1
        assert entries[1]["_line_number"] == 2
    
    def test_read_log_file_invalid_json(self, system_log_repo, temp_logs_dir):
        """
        Test reading a log file with invalid JSON entries.
        """
        log_file = temp_logs_dir / "error_2025-11-28.log"
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write('{"valid": "json"}\n')
            f.write('invalid json line\n')
            f.write('{"another": "valid"}\n')
        
        entries = system_log_repo.read_log_file(log_file)
        
        assert len(entries) == 2
    
    def test_read_log_file_empty_file(self, system_log_repo, temp_logs_dir):
        """
        Test reading an empty log file.
        """
        log_file = create_log_file(temp_logs_dir, "error_2025-11-28.log", [])
        
        entries = system_log_repo.read_log_file(log_file)
        
        assert len(entries) == 0
    
    def test_read_log_file_nonexistent_file(self, system_log_repo, temp_logs_dir):
        """
        Test reading a nonexistent log file.
        """
        log_file = temp_logs_dir / "nonexistent.log"
        
        entries = system_log_repo.read_log_file(log_file)
        
        assert len(entries) == 0
    
    def test_get_all_logs_for_date(self, system_log_repo, temp_logs_dir, sample_log_entry):
        """
        Test getting all logs for a specific date.
        """
        test_date = date(2025, 11, 28)
        create_log_file(temp_logs_dir, "error_2025-11-28.log", [sample_log_entry])
        
        logs = system_log_repo.get_all_logs_for_date(test_date)
        
        assert len(logs) == 1
        assert logs[0]["error_id"] == sample_log_entry["error_id"]
    
    def test_filter_logs_by_date_range(self, system_log_repo, temp_logs_dir, sample_log_entry):
        """
        Test filtering logs by date range.
        """
        start_date = date(2025, 11, 28)
        end_date = date(2025, 11, 30)
        
        create_log_file(temp_logs_dir, "error_2025-11-28.log", [sample_log_entry])
        create_log_file(temp_logs_dir, "error_2025-11-29.log", [{**sample_log_entry, "error_id": "test-2"}])
        create_log_file(temp_logs_dir, "error_2025-11-30.log", [{**sample_log_entry, "error_id": "test-3"}])
        
        logs = system_log_repo.filter_logs_by_date_range(start_date, end_date)
        
        assert len(logs) >= 3
    
    def test_filter_logs_by_start_date_only(self, system_log_repo, temp_logs_dir, sample_log_entry):
        """
        Test filtering logs by start date only.
        """
        start_date = date(2025, 11, 29)
        
        create_log_file(temp_logs_dir, "error_2025-11-28.log", [sample_log_entry])
        create_log_file(temp_logs_dir, "error_2025-11-29.log", [{**sample_log_entry, "error_id": "test-2"}])
        
        logs = system_log_repo.filter_logs_by_date_range(start_date=start_date)
        
        assert len(logs) >= 1
    
    def test_filter_logs_by_end_date_only(self, system_log_repo, temp_logs_dir, sample_log_entry):
        """
        Test filtering logs by end date only.
        """
        end_date = date(2025, 11, 29)
        
        create_log_file(temp_logs_dir, "error_2025-11-28.log", [sample_log_entry])
        create_log_file(temp_logs_dir, "error_2025-11-29.log", [{**sample_log_entry, "error_id": "test-2"}])
        create_log_file(temp_logs_dir, "error_2025-11-30.log", [{**sample_log_entry, "error_id": "test-3"}])
        
        logs = system_log_repo.filter_logs_by_date_range(end_date=end_date)
        
        assert len(logs) >= 2
    
    def test_filter_logs_no_dates(self, system_log_repo, temp_logs_dir, sample_log_entry):
        """
        Test filtering logs with no date filters.
        """
        create_log_file(temp_logs_dir, "error_2025-11-28.log", [sample_log_entry])
        create_log_file(temp_logs_dir, "error_2025-11-29.log", [{**sample_log_entry, "error_id": "test-2"}])
        
        logs = system_log_repo.filter_logs_by_date_range()
        
        assert len(logs) >= 2



