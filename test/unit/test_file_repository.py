import pytest
from unittest.mock import Mock, patch
from app.repositories.file_repository import FileRepository
from app.models.file import File
from app.constants.error_types import ERROR_FILE_NOT_FOUND, ERROR_DATABASE_QUERY_FAILED

class TestFileRepository:
    """
    Unit tests for FileRepository.
    """
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return Mock()
    
    @pytest.fixture
    def file_repository(self, mock_db):
        """File repository instance with mocked database."""
        return FileRepository(mock_db)
    
    @pytest.fixture
    def sample_file_data(self):
        """Sample file data for testing."""
        return {
            "filename": "test.txt",
            "file_extension": ".txt",
            "file_type": "text/plain",
            "file_size": 1024,
            "file_path": "files/test-uuid.txt",
            "user_id": 1
        }
    
    @pytest.fixture
    def mock_file_record(self):
        """Mock file record."""
        file_record = Mock(spec=File)
        file_record.id = 1
        file_record.uuid = "test-uuid"
        file_record.filename = "test.txt"
        file_record.file_extension = ".txt"
        file_record.file_type = "text/plain"
        file_record.file_size = 1024
        file_record.file_path = "files/test-uuid.txt"
        file_record.user_id = 1
        file_record.created_at = "2025-01-27T12:00:00Z"
        file_record.updated_at = "2025-01-27T12:00:00Z"
        file_record.to_dict.return_value = {
            "id": 1,
            "uuid": "test-uuid",
            "filename": "test.txt",
            "file_extension": ".txt",
            "file_type": "text/plain",
            "file_size": 1024,
            "file_path": "files/test-uuid.txt",
            "user_id": 1,
            "created_at": "2025-01-27T12:00:00Z",
            "updated_at": "2025-01-27T12:00:00Z"
        }
        return file_record
    
    def test_create_file_success(self, file_repository, mock_db, sample_file_data, mock_file_record):
        """Test successful file creation."""
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock()
        mock_db.refresh.side_effect = lambda obj: setattr(obj, 'id', 1)
        
        with patch('app.repositories.file_repository.File', return_value=mock_file_record):
            result = file_repository.create_file(sample_file_data)
        
        assert result["success"] is True
        assert result["data"]["filename"] == "test.txt"
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()
    
    def test_create_file_database_error(self, file_repository, mock_db, sample_file_data):
        """Test file creation with database error."""
        mock_db.add.side_effect = Exception("Database error")
        mock_db.rollback = Mock()
        
        result = file_repository.create_file(sample_file_data)
        
        assert result["success"] is False
        assert ERROR_DATABASE_QUERY_FAILED in result["error_type"]
        mock_db.rollback.assert_called_once()
    
    def test_get_file_by_uuid_success(self, file_repository, mock_db, mock_file_record):
        """Test successful file retrieval by UUID."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=mock_file_record)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = mock_file_record
        
        with patch('app.repositories.file_repository.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = "test-uuid"
            
            result = file_repository.get_file_by_uuid("encoded-uuid")
        
        assert result["success"] is True
        assert result["data"]["filename"] == "test.txt"
    
    def test_get_file_by_uuid_not_found(self, file_repository, mock_db):
        """Test file retrieval with file not found."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=None)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        with patch('app.repositories.file_repository.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = "nonexistent-uuid"
            
            result = file_repository.get_file_by_uuid("encoded-uuid")
        
        assert result["success"] is False
        assert ERROR_FILE_NOT_FOUND in result["error_type"]
    
    def test_get_file_by_uuid_database_error(self, file_repository, mock_db):
        """Test file retrieval with database error."""
        mock_db.query.side_effect = Exception("Database error")
        
        result = file_repository.get_file_by_uuid("test-uuid")
        
        assert result["success"] is False
        assert ERROR_DATABASE_QUERY_FAILED in result["error_type"]
    
    def test_get_files_by_user_id_success(self, file_repository, mock_db, mock_file_record):
        """Test successful user files retrieval with pagination."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_order_by = Mock()
        mock_offset = Mock()
        mock_limit = Mock()
        mock_count = Mock(return_value=1)
        mock_all = Mock(return_value=[mock_file_record])
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.order_by.return_value = mock_order_by
        mock_order_by.offset.return_value = mock_offset
        mock_offset.limit.return_value = mock_limit
        mock_limit.all.return_value = [mock_file_record]
        mock_filter.count.return_value = 1
        
        result = file_repository.get_files_by_user_id(1, 1, 10)
        
        assert result["success"] is True
        assert len(result["data"]["items"]) == 1
        assert result["data"]["total"] == 1
        assert result["data"]["page"] == 1
        assert result["data"]["per_page"] == 10
        assert result["data"]["total_pages"] == 1
    
    def test_get_files_by_user_id_database_error(self, file_repository, mock_db):
        """Test user files retrieval with database error."""
        mock_db.query.side_effect = Exception("Database error")
        
        result = file_repository.get_files_by_user_id(1, 1, 10)
        
        assert result["success"] is False
        assert ERROR_DATABASE_QUERY_FAILED in result["error_type"]
    
    def test_update_file_success(self, file_repository, mock_db, mock_file_record):
        """Test successful file update."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=mock_file_record)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = mock_file_record
        mock_db.commit = Mock()
        mock_db.refresh = Mock()
        
        update_data = {"filename": "updated.txt"}
        
        with patch('app.repositories.file_repository.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = "test-uuid"
            
            result = file_repository.update_file("encoded-uuid", update_data)
        
        assert result["success"] is True
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()
    
    def test_update_file_not_found(self, file_repository, mock_db):
        """Test file update with file not found."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=None)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        update_data = {"filename": "updated.txt"}
        
        with patch('app.repositories.file_repository.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = "nonexistent-uuid"
            
            result = file_repository.update_file("encoded-uuid", update_data)
        
        assert result["success"] is False
        assert ERROR_FILE_NOT_FOUND in result["error_type"]
    
    def test_update_file_database_error(self, file_repository, mock_db):
        """Test file update with database error."""
        mock_db.query.side_effect = Exception("Database error")
        mock_db.rollback = Mock()
        
        update_data = {"filename": "updated.txt"}
        
        result = file_repository.update_file("test-uuid", update_data)
        
        assert result["success"] is False
        assert ERROR_DATABASE_QUERY_FAILED in result["error_type"]
        mock_db.rollback.assert_called_once()
    
    def test_delete_file_success(self, file_repository, mock_db, mock_file_record):
        """Test successful file deletion."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=mock_file_record)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = mock_file_record
        mock_db.delete = Mock()
        mock_db.commit = Mock()
        
        with patch('app.repositories.file_repository.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = "test-uuid"
            
            result = file_repository.delete_file("encoded-uuid")
        
        assert result["success"] is True
        assert "message" in result["data"]
        mock_db.delete.assert_called_once_with(mock_file_record)
        mock_db.commit.assert_called_once()
    
    def test_delete_file_not_found(self, file_repository, mock_db):
        """Test file deletion with file not found."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=None)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        with patch('app.repositories.file_repository.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = "nonexistent-uuid"
            
            result = file_repository.delete_file("encoded-uuid")
        
        assert result["success"] is False
        assert ERROR_FILE_NOT_FOUND in result["error_type"]
    
    def test_delete_file_database_error(self, file_repository, mock_db):
        """Test file deletion with database error."""
        mock_db.query.side_effect = Exception("Database error")
        mock_db.rollback = Mock()
        
        result = file_repository.delete_file("test-uuid")
        
        assert result["success"] is False
        assert ERROR_DATABASE_QUERY_FAILED in result["error_type"]
        mock_db.rollback.assert_called_once()
    
    def test_get_file_by_filename_and_user_success(self, file_repository, mock_db, mock_file_record):
        """Test successful file retrieval by filename and user."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=mock_file_record)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = mock_file_record
        
        result = file_repository.get_file_by_filename_and_user("test.txt", 1)
        
        assert result == mock_file_record
    
    def test_get_file_by_filename_and_user_not_found(self, file_repository, mock_db):
        """Test file retrieval by filename and user with no results."""
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock(return_value=None)
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = file_repository.get_file_by_filename_and_user("nonexistent.txt", 1)
        
        assert result is None
    
    def test_get_file_by_filename_and_user_error(self, file_repository, mock_db):
        """Test file retrieval by filename and user with database error."""
        mock_db.query.side_effect = Exception("Database error")
        
        result = file_repository.get_file_by_filename_and_user("test.txt", 1)
        
        assert result is None
    
    def test_search_files_success(self, file_repository, mock_db, mock_file_record):
        """Test successful file search."""
        mock_query = Mock()
        mock_filter1 = Mock()
        mock_filter2 = Mock()
        mock_order_by = Mock()
        mock_offset = Mock()
        mock_limit = Mock()
        mock_count = Mock(return_value=1)
        mock_all = Mock(return_value=[mock_file_record])
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter1
        mock_filter1.filter.return_value = mock_filter2
        mock_filter2.order_by.return_value = mock_order_by
        mock_order_by.offset.return_value = mock_offset
        mock_offset.limit.return_value = mock_limit
        mock_limit.all.return_value = [mock_file_record]
        mock_filter2.count.return_value = 1
        
        result = file_repository.search_files(1, "test", 1, 10)
        
        assert result["success"] is True
        assert len(result["data"]["items"]) == 1
        assert result["data"]["search_term"] == "test"
        assert result["data"]["total"] == 1
    
    def test_search_files_database_error(self, file_repository, mock_db):
        """Test file search with database error."""
        mock_db.query.side_effect = Exception("Database error")
        
        result = file_repository.search_files(1, "test", 1, 10)
        
        assert result["success"] is False
        assert ERROR_DATABASE_QUERY_FAILED in result["error_type"]
