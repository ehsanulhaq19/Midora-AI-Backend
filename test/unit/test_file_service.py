import pytest
import os
from unittest.mock import Mock, patch, AsyncMock
from fastapi import UploadFile
from io import BytesIO
from app.services.file_service import FileService
from app.models.file import File
from app.constants.error_types import (
    ERROR_FILE_TOO_LARGE,
    ERROR_INVALID_FILE_TYPE,
    ERROR_FILE_UPLOAD_FAILED,
    ERROR_FILE_NOT_FOUND,
    ERROR_FILE_ACCESS_DENIED
)

class TestFileService:
    """
    Unit tests for FileService.
    """
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return Mock()
    
    @pytest.fixture
    def file_service(self, mock_db):
        """File service instance with mocked dependencies."""
        with patch('app.services.file_service.StorageFactory') as mock_factory:
            mock_storage = Mock()
            mock_factory.create_storage_service.return_value = mock_storage
            service = FileService(mock_db)
            service.storage_service = mock_storage
            return service
    
    @pytest.fixture
    def sample_file(self):
        """Sample file for testing."""
        file_content = b"Sample file content"
        file_obj = BytesIO(file_content)
        upload_file = UploadFile(
            file=file_obj,
            filename="test.txt",
            size=len(file_content)
        )
        upload_file.content_type = "text/plain"
        return upload_file
    
    def test_validate_file_success(self, file_service, sample_file):
        """Test successful file validation."""
        result = file_service.validate_file(sample_file)
        
        assert result["success"] is True
        assert result["data"]["filename"] == "test.txt"
        assert result["data"]["content_type"] == "text/plain"
        assert result["data"]["file_size"] == 18
        assert result["data"]["file_extension"] == ".txt"
    
    def test_validate_file_too_large(self, file_service):
        """Test file validation with oversized file."""
        # Create a large file (11MB)
        large_content = b"x" * (11 * 1024 * 1024)
        file_obj = BytesIO(large_content)
        upload_file = UploadFile(
            file=file_obj,
            filename="large.txt",
            size=len(large_content)
        )
        upload_file.content_type = "text/plain"
        
        result = file_service.validate_file(upload_file)
        
        assert result["success"] is False
        assert ERROR_FILE_TOO_LARGE in result["error_type"]
    
    def test_validate_file_invalid_type_video(self, file_service):
        """Test file validation with video file."""
        file_content = b"fake video content"
        file_obj = BytesIO(file_content)
        upload_file = UploadFile(
            file=file_obj,
            filename="video.mp4",
            size=len(file_content)
        )
        upload_file.content_type = "video/mp4"
        
        result = file_service.validate_file(upload_file)
        
        assert result["success"] is False
        assert ERROR_INVALID_FILE_TYPE in result["error_type"]
    
    def test_validate_file_invalid_type_audio(self, file_service):
        """Test file validation with audio file."""
        file_content = b"fake audio content"
        file_obj = BytesIO(file_content)
        upload_file = UploadFile(
            file=file_obj,
            filename="audio.mp3",
            size=len(file_content)
        )
        upload_file.content_type = "audio/mp3"
        
        result = file_service.validate_file(upload_file)
        
        assert result["success"] is False
        assert ERROR_INVALID_FILE_TYPE in result["error_type"]
    
    @pytest.mark.asyncio
    async def test_upload_file_success(self, file_service, sample_file):
        """Test successful file upload."""
        # Mock storage service response
        file_service.storage_service.upload_file = AsyncMock(return_value={
            "success": True,
            "file_path": "files/test-uuid.txt",
            "stored_filename": "test-uuid.txt",
            "bucket": "test-bucket",
            "size": 18
        })
        
        # Mock repository response
        file_service.file_repository.create_file = Mock(return_value={
            "success": True,
            "data": {
                "id": 1,
                "uuid": "test-uuid",
                "filename": "test.txt",
                "file_extension": ".txt",
                "file_type": "text/plain",
                "file_size": 18,
                "file_path": "files/test-uuid.txt",
                "user_id": 1,
                "created_at": "2025-01-27T12:00:00Z",
                "updated_at": "2025-01-27T12:00:00Z"
            }
        })
        
        result = await file_service.upload_file(sample_file, 1, "documents")
        
        assert result["success"] is True
        assert "file" in result["data"]
        assert "storage_info" in result["data"]
        assert result["data"]["file"]["filename"] == "test.txt"
    
    @pytest.mark.asyncio
    async def test_upload_file_storage_failure(self, file_service, sample_file):
        """Test file upload with storage failure."""
        # Mock storage service failure
        file_service.storage_service.upload_file = AsyncMock(return_value={
            "success": False,
            "error_type": ERROR_FILE_STORAGE_ERROR,
            "error_message": "Storage upload failed"
        })
        
        result = await file_service.upload_file(sample_file, 1)
        
        assert result["success"] is False
        assert ERROR_FILE_STORAGE_ERROR in result["error_type"]
    
    @pytest.mark.asyncio
    async def test_upload_file_db_failure(self, file_service, sample_file):
        """Test file upload with database failure."""
        # Mock storage service success
        file_service.storage_service.upload_file = AsyncMock(return_value={
            "success": True,
            "file_path": "files/test-uuid.txt",
            "stored_filename": "test-uuid.txt",
            "bucket": "test-bucket",
            "size": 18
        })
        
        # Mock repository failure
        file_service.file_repository.create_file = Mock(return_value={
            "success": False,
            "error_type": "DATABASE_ERROR",
            "error_message": "Database creation failed"
        })
        
        # Mock storage deletion for cleanup
        file_service.storage_service.delete_file = AsyncMock(return_value=True)
        
        result = await file_service.upload_file(sample_file, 1)
        
        assert result["success"] is False
        assert "DATABASE_ERROR" in result["error_type"]
    
    def test_get_file_by_uuid_success(self, file_service):
        """Test successful file retrieval by UUID."""
        file_service.file_repository.get_file_by_uuid = Mock(return_value={
            "success": True,
            "data": {
                "id": 1,
                "uuid": "test-uuid",
                "filename": "test.txt",
                "file_extension": ".txt",
                "file_type": "text/plain",
                "file_size": 18,
                "file_path": "files/test-uuid.txt",
                "user_id": 1,
                "created_at": "2025-01-27T12:00:00Z",
                "updated_at": "2025-01-27T12:00:00Z"
            }
        })
        
        result = file_service.get_file_by_uuid("test-uuid", 1)
        
        assert result["success"] is True
        assert result["data"]["filename"] == "test.txt"
    
    def test_get_file_by_uuid_access_denied(self, file_service):
        """Test file retrieval with access denied."""
        file_service.file_repository.get_file_by_uuid = Mock(return_value={
            "success": True,
            "data": {
                "id": 1,
                "uuid": "test-uuid",
                "filename": "test.txt",
                "file_extension": ".txt",
                "file_type": "text/plain",
                "file_size": 18,
                "file_path": "files/test-uuid.txt",
                "user_id": 2,  # Different user
                "created_at": "2025-01-27T12:00:00Z",
                "updated_at": "2025-01-27T12:00:00Z"
            }
        })
        
        result = file_service.get_file_by_uuid("test-uuid", 1)  # Requesting user 1
        
        assert result["success"] is False
        assert ERROR_FILE_ACCESS_DENIED in result["error_type"]
    
    def test_get_file_by_uuid_not_found(self, file_service):
        """Test file retrieval with file not found."""
        file_service.file_repository.get_file_by_uuid = Mock(return_value={
            "success": False,
            "error_type": ERROR_FILE_NOT_FOUND,
            "error_message": "File not found"
        })
        
        result = file_service.get_file_by_uuid("nonexistent-uuid", 1)
        
        assert result["success"] is False
        assert ERROR_FILE_NOT_FOUND in result["error_type"]
    
    def test_get_user_files_success(self, file_service):
        """Test successful user files retrieval."""
        file_service.file_repository.get_files_by_user_id = Mock(return_value={
            "success": True,
            "data": {
                "items": [
                    {
                        "id": 1,
                        "uuid": "test-uuid",
                        "filename": "test.txt",
                        "file_extension": ".txt",
                        "file_type": "text/plain",
                        "file_size": 18,
                        "file_path": "files/test-uuid.txt",
                        "user_id": 1,
                        "created_at": "2025-01-27T12:00:00Z",
                        "updated_at": "2025-01-27T12:00:00Z"
                    }
                ],
                "total": 1,
                "page": 1,
                "per_page": 10,
                "total_pages": 1
            }
        })
        
        result = file_service.get_user_files(1, 1, 10)
        
        assert result["success"] is True
        assert len(result["data"]["items"]) == 1
        assert result["data"]["total"] == 1
    
    def test_search_user_files_success(self, file_service):
        """Test successful file search."""
        file_service.file_repository.search_files = Mock(return_value={
            "success": True,
            "data": {
                "items": [
                    {
                        "id": 1,
                        "uuid": "test-uuid",
                        "filename": "test-document.txt",
                        "file_extension": ".txt",
                        "file_type": "text/plain",
                        "file_size": 18,
                        "file_path": "files/test-uuid.txt",
                        "user_id": 1,
                        "created_at": "2025-01-27T12:00:00Z",
                        "updated_at": "2025-01-27T12:00:00Z"
                    }
                ],
                "total": 1,
                "page": 1,
                "per_page": 10,
                "total_pages": 1,
                "search_term": "document"
            }
        })
        
        result = file_service.search_user_files(1, "document", 1, 10)
        
        assert result["success"] is True
        assert len(result["data"]["items"]) == 1
        assert result["data"]["search_term"] == "document"
    
    @pytest.mark.asyncio
    async def test_delete_file_success(self, file_service):
        """Test successful file deletion."""
        # Mock file retrieval
        file_service.file_repository.get_file_by_uuid = Mock(return_value={
            "success": True,
            "data": {
                "id": 1,
                "uuid": "test-uuid",
                "filename": "test.txt",
                "file_extension": ".txt",
                "file_type": "text/plain",
                "file_size": 18,
                "file_path": "files/test-uuid.txt",
                "user_id": 1,
                "created_at": "2025-01-27T12:00:00Z",
                "updated_at": "2025-01-27T12:00:00Z"
            }
        })
        
        # Mock storage deletion
        file_service.storage_service.delete_file = AsyncMock(return_value=True)
        
        # Mock database deletion
        file_service.file_repository.delete_file = Mock(return_value={
            "success": True,
            "data": {"message": "File deleted successfully"}
        })
        
        result = await file_service.delete_file("test-uuid", 1)
        
        assert result["success"] is True
        assert "message" in result["data"]
        assert result["data"]["storage_deleted"] is True
    
    @pytest.mark.asyncio
    async def test_get_file_download_url_success(self, file_service):
        """Test successful download URL generation."""
        # Mock file retrieval
        file_service.file_repository.get_file_by_uuid = Mock(return_value={
            "success": True,
            "data": {
                "id": 1,
                "uuid": "test-uuid",
                "filename": "test.txt",
                "file_extension": ".txt",
                "file_type": "text/plain",
                "file_size": 18,
                "file_path": "files/test-uuid.txt",
                "user_id": 1,
                "created_at": "2025-01-27T12:00:00Z",
                "updated_at": "2025-01-27T12:00:00Z"
            }
        })
        
        # Mock URL generation
        file_service.storage_service.get_file_url = AsyncMock(return_value="https://example.com/download-url")
        
        result = await file_service.get_file_download_url("test-uuid", 1)
        
        assert result["success"] is True
        assert "download_url" in result["data"]
        assert result["data"]["download_url"] == "https://example.com/download-url"
    
    def test_get_file_extension(self, file_service):
        """Test file extension extraction."""
        assert file_service._get_file_extension("test.txt") == ".txt"
        assert file_service._get_file_extension("document.pdf") == ".pdf"
        assert file_service._get_file_extension("image.jpeg") == ".jpeg"
        assert file_service._get_file_extension("file") == ""
    
    def test_get_storage_info(self, file_service):
        """Test storage information retrieval."""
        with patch('app.services.file_service.StorageFactory') as mock_factory:
            mock_factory.get_storage_service_info.return_value = {
                "storage_type": "s3",
                "max_file_size_mb": 10,
                "upload_folder": "uploads",
                "s3_configured": True
            }
            
            result = file_service.get_storage_info()
            
            assert result["storage_type"] == "s3"
            assert result["max_file_size_mb"] == 10
            assert result["s3_configured"] is True
