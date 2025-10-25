import pytest
import os
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from fastapi import UploadFile
from io import BytesIO
from app.main import app
from app.models.user import User
from app.models.file import File
from app.services.auth_service import AuthService
from app.constants.error_types import (
    ERROR_FILE_TOO_LARGE,
    ERROR_INVALID_FILE_TYPE,
    ERROR_FILE_UPLOAD_FAILED,
    ERROR_FILE_NOT_FOUND,
    ERROR_FILE_ACCESS_DENIED,
    ERROR_UNAUTHENTICATED
)

class TestFileManagementAPI:
    """
    Feature tests for File Management API endpoints.
    """
    
    @pytest.fixture
    def client(self):
        """Test client for the FastAPI application."""
        return TestClient(app)
    
    @pytest.fixture
    def mock_user(self):
        """Mock user for testing."""
        user = Mock(spec=User)
        user.id = 1
        user.email = "test@example.com"
        user.username = "testuser"
        user.is_active = True
        user.is_verified = True
        return user
    
    @pytest.fixture
    def sample_file_content(self):
        """Sample file content for testing."""
        return b"Sample file content for testing"
    
    @pytest.fixture
    def sample_file(self, sample_file_content):
        """Sample file for testing."""
        file_obj = BytesIO(sample_file_content)
        upload_file = UploadFile(
            file=file_obj,
            filename="test.txt",
            size=len(sample_file_content)
        )
        upload_file.content_type = "text/plain"
        return upload_file
    
    @pytest.fixture
    def auth_headers(self, mock_user):
        """Authentication headers for testing."""
        with patch.object(AuthService, 'get_current_user', return_value=mock_user):
            # Mock JWT token validation
            with patch.object(AuthService, 'verify_token', return_value={"user_id": mock_user.id}):
                return {"Authorization": "Bearer mock-jwt-token"}
    
    def test_upload_file_success(self, client, auth_headers, sample_file_content):
        """Test successful file upload."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.upload_file = AsyncMock(return_value={
                "success": True,
                "data": {
                    "file": {
                        "id": 1,
                        "uuid": "test-uuid",
                        "filename": "test.txt",
                        "file_extension": ".txt",
                        "file_type": "text/plain",
                        "file_size": len(sample_file_content),
                        "file_path": "files/test-uuid.txt",
                        "user_id": 1,
                        "created_at": "2025-01-27T12:00:00Z",
                        "updated_at": "2025-01-27T12:00:00Z"
                    },
                    "storage_info": {
                        "stored_filename": "test-uuid.txt",
                        "bucket": "test-bucket",
                        "size": len(sample_file_content)
                    }
                }
            })
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.post(
                    "/api/v1/files/upload",
                    files={"file": ("test.txt", BytesIO(sample_file_content), "text/plain")},
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["file"]["filename"] == "test.txt"
        assert data["data"]["file"]["file_size"] == len(sample_file_content)
    
    def test_upload_file_with_folder(self, client, auth_headers, sample_file_content):
        """Test file upload with folder parameter."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.upload_file = AsyncMock(return_value={
                "success": True,
                "data": {
                    "file": {
                        "id": 1,
                        "uuid": "test-uuid",
                        "filename": "test.txt",
                        "file_extension": ".txt",
                        "file_type": "text/plain",
                        "file_size": len(sample_file_content),
                        "file_path": "files/documents/test-uuid.txt",
                        "user_id": 1,
                        "created_at": "2025-01-27T12:00:00Z",
                        "updated_at": "2025-01-27T12:00:00Z"
                    },
                    "storage_info": {
                        "stored_filename": "test-uuid.txt",
                        "bucket": "test-bucket",
                        "size": len(sample_file_content)
                    }
                }
            })
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.post(
                    "/api/v1/files/upload?folder=documents",
                    files={"file": ("test.txt", BytesIO(sample_file_content), "text/plain")},
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "documents" in data["data"]["file"]["file_path"]
    
    def test_upload_file_no_file(self, client, auth_headers):
        """Test file upload without file."""
        with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
            response = client.post(
                "/api/v1/files/upload",
                headers=auth_headers
            )
        
        assert response.status_code == 422  # Validation error
    
    def test_upload_file_unauthorized(self, client, sample_file_content):
        """Test file upload without authentication."""
        response = client.post(
            "/api/v1/files/upload",
            files={"file": ("test.txt", BytesIO(sample_file_content), "text/plain")}
        )
        
        assert response.status_code == 401  # Unauthorized
    
    def test_upload_file_too_large(self, client, auth_headers):
        """Test file upload with oversized file."""
        # Create a large file (11MB)
        large_content = b"x" * (11 * 1024 * 1024)
        
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.upload_file = AsyncMock(return_value={
                "success": False,
                "error_type": ERROR_FILE_TOO_LARGE,
                "error_message": "File size exceeds maximum allowed limit"
            })
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.post(
                    "/api/v1/files/upload",
                    files={"file": ("large.txt", BytesIO(large_content), "text/plain")},
                    headers=auth_headers
                )
        
        assert response.status_code == 413  # Payload too large
        data = response.json()
        assert data["success"] is False
        assert ERROR_FILE_TOO_LARGE in data["error_type"]
    
    def test_upload_file_invalid_type(self, client, auth_headers):
        """Test file upload with invalid file type."""
        file_content = b"fake video content"
        
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.upload_file = AsyncMock(return_value={
                "success": False,
                "error_type": ERROR_INVALID_FILE_TYPE,
                "error_message": "Invalid file type. Video and audio files are not allowed."
            })
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.post(
                    "/api/v1/files/upload",
                    files={"file": ("video.mp4", BytesIO(file_content), "video/mp4")},
                    headers=auth_headers
                )
        
        assert response.status_code == 400  # Bad request
        data = response.json()
        assert data["success"] is False
        assert ERROR_INVALID_FILE_TYPE in data["error_type"]
    
    def test_get_file_success(self, client, auth_headers):
        """Test successful file retrieval."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.get_file_by_uuid.return_value = {
                "success": True,
                "data": {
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
            }
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/test-uuid",
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["filename"] == "test.txt"
    
    def test_get_file_not_found(self, client, auth_headers):
        """Test file retrieval with file not found."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.get_file_by_uuid.return_value = {
                "success": False,
                "error_type": ERROR_FILE_NOT_FOUND,
                "error_message": "File not found"
            }
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/nonexistent-uuid",
                    headers=auth_headers
                )
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert ERROR_FILE_NOT_FOUND in data["error_type"]
    
    def test_get_file_access_denied(self, client, auth_headers):
        """Test file retrieval with access denied."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.get_file_by_uuid.return_value = {
                "success": False,
                "error_type": ERROR_FILE_ACCESS_DENIED,
                "error_message": "Access denied to this file"
            }
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/other-user-uuid",
                    headers=auth_headers
                )
        
        assert response.status_code == 403
        data = response.json()
        assert data["success"] is False
        assert ERROR_FILE_ACCESS_DENIED in data["error_type"]
    
    def test_list_user_files_success(self, client, auth_headers):
        """Test successful user files listing."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.get_user_files.return_value = {
                "success": True,
                "data": {
                    "items": [
                        {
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
                    ],
                    "total": 1,
                    "page": 1,
                    "per_page": 10,
                    "total_pages": 1
                }
            }
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/?page=1&per_page=10",
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]["items"]) == 1
        assert data["data"]["total"] == 1
    
    def test_search_files_success(self, client, auth_headers):
        """Test successful file search."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.search_user_files.return_value = {
                "success": True,
                "data": {
                    "items": [
                        {
                            "id": 1,
                            "uuid": "test-uuid",
                            "filename": "test-document.txt",
                            "file_extension": ".txt",
                            "file_type": "text/plain",
                            "file_size": 1024,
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
            }
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/search?q=document&page=1&per_page=10",
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data"]["items"]) == 1
        assert data["data"]["search_term"] == "document"
    
    def test_search_files_no_query(self, client, auth_headers):
        """Test file search without query parameter."""
        with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
            response = client.get(
                "/api/v1/files/search",
                headers=auth_headers
            )
        
        assert response.status_code == 422  # Validation error
    
    def test_delete_file_success(self, client, auth_headers):
        """Test successful file deletion."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.delete_file = AsyncMock(return_value={
                "success": True,
                "data": {
                    "message": "File deleted successfully",
                    "storage_deleted": True
                }
            })
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.delete(
                    "/api/v1/files/test-uuid",
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "message" in data["data"]
    
    def test_delete_file_not_found(self, client, auth_headers):
        """Test file deletion with file not found."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.delete_file = AsyncMock(return_value={
                "success": False,
                "error_type": ERROR_FILE_NOT_FOUND,
                "error_message": "File not found"
            })
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.delete(
                    "/api/v1/files/nonexistent-uuid",
                    headers=auth_headers
                )
        
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert ERROR_FILE_NOT_FOUND in data["error_type"]
    
    def test_get_download_url_success(self, client, auth_headers):
        """Test successful download URL generation."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.get_file_download_url = AsyncMock(return_value={
                "success": True,
                "data": {
                    "download_url": "https://example.com/download-url",
                    "file_info": {
                        "filename": "test.txt",
                        "file_size": 1024,
                        "file_type": "text/plain"
                    }
                }
            })
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/test-uuid/download",
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "download_url" in data["data"]
        assert data["data"]["download_url"] == "https://example.com/download-url"
    
    def test_get_storage_info_success(self, client, auth_headers):
        """Test successful storage information retrieval."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.get_storage_info.return_value = {
                "storage_type": "s3",
                "max_file_size_mb": 10,
                "upload_folder": "uploads",
                "s3_configured": True
            }
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/info/storage",
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["storage_type"] == "s3"
        assert data["data"]["max_file_size_mb"] == 10
    
    def test_unauthorized_access(self, client, sample_file_content):
        """Test unauthorized access to protected endpoints."""
        endpoints = [
            ("GET", "/api/v1/files/"),
            ("GET", "/api/v1/files/test-uuid"),
            ("GET", "/api/v1/files/search?q=test"),
            ("DELETE", "/api/v1/files/test-uuid"),
            ("GET", "/api/v1/files/test-uuid/download"),
            ("GET", "/api/v1/files/info/storage")
        ]
        
        for method, endpoint in endpoints:
            if method == "GET":
                response = client.get(endpoint)
            elif method == "DELETE":
                response = client.delete(endpoint)
            
            assert response.status_code == 401  # Unauthorized
    
    def test_file_upload_pagination_parameters(self, client, auth_headers):
        """Test file listing with various pagination parameters."""
        with patch('app.routes.v1.file_routes.FileService') as mock_file_service_class:
            mock_file_service = Mock()
            mock_file_service_class.return_value = mock_file_service
            
            mock_file_service.get_user_files.return_value = {
                "success": True,
                "data": {
                    "items": [],
                    "total": 0,
                    "page": 2,
                    "per_page": 50,
                    "total_pages": 0
                }
            }
            
            with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
                response = client.get(
                    "/api/v1/files/?page=2&per_page=50",
                    headers=auth_headers
                )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["page"] == 2
        assert data["data"]["per_page"] == 50
    
    def test_file_upload_invalid_pagination(self, client, auth_headers):
        """Test file listing with invalid pagination parameters."""
        with patch.object(AuthService, 'get_current_user', return_value=Mock(id=1)):
            response = client.get(
                "/api/v1/files/?page=0&per_page=200",
                headers=auth_headers
            )
        
        assert response.status_code == 422  # Validation error
