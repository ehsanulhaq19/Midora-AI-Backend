import pytest
import os
from unittest.mock import Mock, patch, AsyncMock
from app.services.storage.s3_storage_service import S3StorageService
from app.services.storage.offline_storage_service import OfflineStorageService
from app.services.storage.storage_factory import StorageFactory
from app.constants.error_types import ERROR_FILE_STORAGE_ERROR

class TestS3StorageService:
    """
    Unit tests for S3StorageService.
    """
    
    @pytest.fixture
    def s3_service(self):
        """S3 storage service instance."""
        with patch('app.services.storage.s3_storage_service.boto3.client') as mock_boto3:
            with patch('app.services.storage.s3_storage_service.settings') as mock_settings:
                mock_settings.aws_access_key_id = "test-key"
                mock_settings.aws_secret_access_key = "test-secret"
                mock_settings.aws_region = "us-east-1"
                mock_settings.s3_bucket_name = "test-bucket"
                mock_settings.s3_folder_prefix = "files"
                
                service = S3StorageService()
                service.s3_client = mock_boto3.return_value
                return service
    
    @pytest.mark.asyncio
    async def test_upload_file_success(self, s3_service):
        """Test successful file upload to S3."""
        file_content = b"test file content"
        filename = "test.txt"
        folder = "documents"
        
        s3_service.s3_client.put_object = Mock()
        
        result = await s3_service.upload_file(file_content, filename, folder)
        
        assert result["success"] is True
        assert result["file_path"].startswith("files/documents/")
        assert result["original_filename"] == filename
        assert result["bucket"] == "test-bucket"
        assert result["size"] == len(file_content)
        s3_service.s3_client.put_object.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_upload_file_no_folder(self, s3_service):
        """Test file upload to S3 without folder."""
        file_content = b"test file content"
        filename = "test.txt"
        
        s3_service.s3_client.put_object = Mock()
        
        result = await s3_service.upload_file(file_content, filename)
        
        assert result["success"] is True
        assert result["file_path"].startswith("files/")
        assert not result["file_path"].startswith("files/documents/")
    
    @pytest.mark.asyncio
    async def test_upload_file_s3_error(self, s3_service):
        """Test file upload with S3 error."""
        file_content = b"test file content"
        filename = "test.txt"
        
        from botocore.exceptions import ClientError
        s3_service.s3_client.put_object.side_effect = ClientError(
            error_response={'Error': {'Code': 'AccessDenied', 'Message': 'Access denied'}},
            operation_name='PutObject'
        )
        
        result = await s3_service.upload_file(file_content, filename)
        
        assert result["success"] is False
        assert ERROR_FILE_STORAGE_ERROR in result["error_type"]
        assert "AccessDenied" in result["error_message"]
    
    @pytest.mark.asyncio
    async def test_upload_file_credentials_error(self, s3_service):
        """Test file upload with credentials error."""
        file_content = b"test file content"
        filename = "test.txt"
        
        from botocore.exceptions import NoCredentialsError
        s3_service.s3_client.put_object.side_effect = NoCredentialsError()
        
        result = await s3_service.upload_file(file_content, filename)
        
        assert result["success"] is False
        assert ERROR_FILE_STORAGE_ERROR in result["error_type"]
        assert "credentials not found" in result["error_message"]
    
    @pytest.mark.asyncio
    async def test_delete_file_success(self, s3_service):
        """Test successful file deletion from S3."""
        file_path = "files/test-uuid.txt"
        
        s3_service.s3_client.delete_object = Mock()
        
        result = await s3_service.delete_file(file_path)
        
        assert result is True
        s3_service.s3_client.delete_object.assert_called_once_with(
            Bucket="test-bucket",
            Key=file_path
        )
    
    @pytest.mark.asyncio
    async def test_delete_file_error(self, s3_service):
        """Test file deletion with error."""
        file_path = "files/test-uuid.txt"
        
        from botocore.exceptions import ClientError
        s3_service.s3_client.delete_object.side_effect = ClientError(
            error_response={'Error': {'Code': 'NoSuchKey', 'Message': 'Key not found'}},
            operation_name='DeleteObject'
        )
        
        result = await s3_service.delete_file(file_path)
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_get_file_url_success(self, s3_service):
        """Test successful URL generation."""
        file_path = "files/test-uuid.txt"
        expected_url = "https://s3.amazonaws.com/test-bucket/files/test-uuid.txt?presigned-params"
        
        s3_service.s3_client.generate_presigned_url.return_value = expected_url
        
        result = await s3_service.get_file_url(file_path)
        
        assert result == expected_url
        s3_service.s3_client.generate_presigned_url.assert_called_once_with(
            'get_object',
            Params={'Bucket': 'test-bucket', 'Key': file_path},
            ExpiresIn=3600
        )
    
    @pytest.mark.asyncio
    async def test_get_file_url_error(self, s3_service):
        """Test URL generation with error."""
        file_path = "files/test-uuid.txt"
        
        from botocore.exceptions import ClientError
        s3_service.s3_client.generate_presigned_url.side_effect = ClientError(
            error_response={'Error': {'Code': 'NoSuchKey', 'Message': 'Key not found'}},
            operation_name='GeneratePresignedUrl'
        )
        
        result = await s3_service.get_file_url(file_path)
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_file_exists_true(self, s3_service):
        """Test file existence check - file exists."""
        file_path = "files/test-uuid.txt"
        
        s3_service.s3_client.head_object = Mock()
        
        result = await s3_service.file_exists(file_path)
        
        assert result is True
        s3_service.s3_client.head_object.assert_called_once_with(
            Bucket="test-bucket",
            Key=file_path
        )
    
    @pytest.mark.asyncio
    async def test_file_exists_false(self, s3_service):
        """Test file existence check - file does not exist."""
        file_path = "files/nonexistent.txt"
        
        from botocore.exceptions import ClientError
        s3_service.s3_client.head_object.side_effect = ClientError(
            error_response={'Error': {'Code': '404'}},
            operation_name='HeadObject'
        )
        
        result = await s3_service.file_exists(file_path)
        
        assert result is False
    
    def test_get_content_type(self, s3_service):
        """Test content type detection."""
        assert s3_service._get_content_type("test.txt") == "text/plain"
        assert s3_service._get_content_type("document.pdf") == "application/pdf"
        assert s3_service._get_content_type("image.jpg") == "image/jpeg"
        assert s3_service._get_content_type("unknown.xyz") == "application/octet-stream"


class TestOfflineStorageService:
    """
    Unit tests for OfflineStorageService.
    """
    
    @pytest.fixture
    def offline_service(self):
        """Offline storage service instance."""
        with patch('app.services.storage.offline_storage_service.settings') as mock_settings:
            mock_settings.file_upload_folder = "/tmp/test-uploads"
            
            service = OfflineStorageService()
            return service
    
    @pytest.fixture
    def temp_dir(self, tmp_path):
        """Temporary directory for testing."""
        return tmp_path
    
    @pytest.mark.asyncio
    async def test_upload_file_success(self, offline_service, temp_dir):
        """Test successful file upload to offline storage."""
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            file_content = b"test file content"
            filename = "test.txt"
            folder = "documents"
            
            result = await offline_service.upload_file(file_content, filename, folder)
            
            assert result["success"] is True
            assert result["file_path"].startswith("documents/")
            assert result["original_filename"] == filename
            assert result["size"] == len(file_content)
            
            # Check if file was actually created
            full_path = offline_service.get_full_path(result["file_path"])
            assert os.path.exists(full_path)
    
    @pytest.mark.asyncio
    async def test_upload_file_no_folder(self, offline_service, temp_dir):
        """Test file upload without folder."""
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            file_content = b"test file content"
            filename = "test.txt"
            
            result = await offline_service.upload_file(file_content, filename)
            
            assert result["success"] is True
            assert not result["file_path"].startswith("documents/")
            assert result["file_path"].endswith(".txt")
    
    @pytest.mark.asyncio
    async def test_upload_file_os_error(self, offline_service):
        """Test file upload with OS error."""
        with patch.object(offline_service, 'upload_folder', "/invalid/path"):
            file_content = b"test file content"
            filename = "test.txt"
            
            result = await offline_service.upload_file(file_content, filename)
            
            assert result["success"] is False
            assert ERROR_FILE_STORAGE_ERROR in result["error_type"]
    
    @pytest.mark.asyncio
    async def test_delete_file_success(self, offline_service, temp_dir):
        """Test successful file deletion."""
        # Create a test file first
        test_file = temp_dir / "test.txt"
        test_file.write_text("test content")
        
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            result = await offline_service.delete_file("test.txt")
            
            assert result is True
            assert not os.path.exists(test_file)
    
    @pytest.mark.asyncio
    async def test_delete_file_not_exists(self, offline_service, temp_dir):
        """Test file deletion when file doesn't exist."""
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            result = await offline_service.delete_file("nonexistent.txt")
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_get_file_url_success(self, offline_service, temp_dir):
        """Test successful URL generation."""
        # Create a test file
        test_file = temp_dir / "test.txt"
        test_file.write_text("test content")
        
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            result = await offline_service.get_file_url("test.txt")
            
            assert result == "/static/files/test.txt"
    
    @pytest.mark.asyncio
    async def test_get_file_url_not_exists(self, offline_service, temp_dir):
        """Test URL generation when file doesn't exist."""
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            result = await offline_service.get_file_url("nonexistent.txt")
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_file_exists_true(self, offline_service, temp_dir):
        """Test file existence check - file exists."""
        # Create a test file
        test_file = temp_dir / "test.txt"
        test_file.write_text("test content")
        
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            result = await offline_service.file_exists("test.txt")
            
            assert result is True
    
    @pytest.mark.asyncio
    async def test_file_exists_false(self, offline_service, temp_dir):
        """Test file existence check - file doesn't exist."""
        with patch.object(offline_service, 'upload_folder', str(temp_dir)):
            result = await offline_service.file_exists("nonexistent.txt")
            
            assert result is False
    
    def test_get_full_path(self, offline_service):
        """Test full path generation."""
        with patch.object(offline_service, 'upload_folder', "/tmp/uploads"):
            result = offline_service.get_full_path("test.txt")
            assert result == "/tmp/uploads/test.txt"


class TestStorageFactory:
    """
    Unit tests for StorageFactory.
    """
    
    def test_create_storage_service_s3(self):
        """Test creating S3 storage service."""
        with patch('app.services.storage.storage_factory.settings') as mock_settings:
            mock_settings.file_storage_type = "s3"
            
            with patch('app.services.storage.storage_factory.S3StorageService') as mock_s3_service:
                mock_instance = Mock()
                mock_s3_service.return_value = mock_instance
                
                result = StorageFactory.create_storage_service()
                
                assert result == mock_instance
                mock_s3_service.assert_called_once()
    
    def test_create_storage_service_offline(self):
        """Test creating offline storage service."""
        with patch('app.services.storage.storage_factory.settings') as mock_settings:
            mock_settings.file_storage_type = "offline"
            
            with patch('app.services.storage.storage_factory.OfflineStorageService') as mock_offline_service:
                mock_instance = Mock()
                mock_offline_service.return_value = mock_instance
                
                result = StorageFactory.create_storage_service()
                
                assert result == mock_instance
                mock_offline_service.assert_called_once()
    
    def test_create_storage_service_unsupported(self):
        """Test creating unsupported storage service."""
        with patch('app.services.storage.storage_factory.settings') as mock_settings:
            mock_settings.file_storage_type = "unsupported"
            
            with pytest.raises(ValueError, match="Unsupported storage type"):
                StorageFactory.create_storage_service()
    
    def test_create_storage_service_s3_configuration_error(self):
        """Test creating S3 storage service with configuration error."""
        with patch('app.services.storage.storage_factory.settings') as mock_settings:
            mock_settings.file_storage_type = "s3"
            
            with patch('app.services.storage.storage_factory.S3StorageService') as mock_s3_service:
                mock_s3_service.side_effect = ValueError("S3 configuration error")
                
                with pytest.raises(ValueError, match="Failed to initialize S3 storage service"):
                    StorageFactory.create_storage_service()
    
    def test_get_storage_service_info(self):
        """Test getting storage service information."""
        with patch('app.services.storage.storage_factory.settings') as mock_settings:
            mock_settings.file_storage_type = "s3"
            mock_settings.file_max_size_mb = 10
            mock_settings.file_upload_folder = "uploads"
            mock_settings.aws_access_key_id = "test-key"
            mock_settings.aws_secret_access_key = "test-secret"
            mock_settings.aws_region = "us-east-1"
            mock_settings.s3_bucket_name = "test-bucket"
            
            result = StorageFactory.get_storage_service_info()
            
            assert result["storage_type"] == "s3"
            assert result["max_file_size_mb"] == 10
            assert result["upload_folder"] == "uploads"
            assert result["s3_configured"] is True
    
    def test_get_storage_service_info_s3_not_configured(self):
        """Test getting storage service info when S3 is not configured."""
        with patch('app.services.storage.storage_factory.settings') as mock_settings:
            mock_settings.file_storage_type = "s3"
            mock_settings.file_max_size_mb = 10
            mock_settings.file_upload_folder = "uploads"
            mock_settings.aws_access_key_id = None
            mock_settings.aws_secret_access_key = "test-secret"
            mock_settings.aws_region = "us-east-1"
            mock_settings.s3_bucket_name = "test-bucket"
            
            result = StorageFactory.get_storage_service_info()
            
            assert result["storage_type"] == "s3"
            assert result["s3_configured"] is False
