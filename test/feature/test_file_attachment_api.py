"""
Feature tests for file attachment functionality in AI content generation
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from app.main import app
from app.models.message_file import MessageFile
from app.models.file import File
from app.models.message import Message


class TestFileAttachmentAPI:
    """Test cases for file attachment functionality in AI content APIs"""
    
    @pytest.fixture
    def client(self):
        """Test client"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_auth_token(self):
        """Mock authentication token"""
        return "Bearer mock-jwt-token"
    
    @pytest.fixture
    def mock_user_data(self):
        """Mock user data"""
        return {
            "id": 1,
            "email": "test@example.com",
            "is_verified": True
        }
    
    @pytest.fixture
    def mock_file_data(self):
        """Mock file data"""
        return {
            "id": 1,
            "uuid": "original-file-uuid",
            "encoded_uuid": "encoded-file-uuid",
            "filename": "test.txt",
            "file_extension": ".txt",
            "file_type": "text/plain",
            "file_size": 13,
            "file_path": "/path/to/test.txt",
            "storage_type": "offline",
            "user_id": 1
        }
    
    @pytest.fixture
    def mock_message_data(self):
        """Mock message data"""
        return {
            "id": 1,
            "uuid": "original-message-uuid",
            "encoded_uuid": "encoded-message-uuid",
            "content": "Test message",
            "sender_id": 1,
            "conversation_id": 1,
            "parent_message_id": None
        }
    
    @pytest.fixture
    def mock_file_content(self):
        """Mock file content"""
        return {
            "success": True,
            "data": {
                "file_uuid": "encoded-file-uuid",
                "filename": "test.txt",
                "file_type": "text/plain",
                "content": "Hello, World!",
                "content_type": "text",
                "file_info": {"filename": "test.txt", "size": 13}
            }
        }
    
    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.ConversationService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.FileReadService')
    @patch('app.routes.v1.ai_content.MessageFileRepository')
    @patch('app.routes.v1.ai_content.AIContentStreamingService')
    def test_generate_stream_with_file_attachments(
        self, 
        mock_streaming_service, 
        mock_message_file_repo, 
        mock_file_read_service, 
        mock_bot_service, 
        mock_message_service, 
        mock_conversation_service, 
        mock_auth_service,
        client, 
        mock_auth_token, 
        mock_user_data, 
        mock_file_data, 
        mock_message_data,
        mock_file_content
    ):
        """Test generate-stream API with file attachments"""
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = mock_user_data
        
        # Mock bot service
        mock_bot_instance = mock_bot_service.return_value
        mock_bot_instance.get_bot_user.return_value = {"id": 2, "email": "bot@midora.ai"}
        
        # Mock conversation service
        mock_conv_instance = mock_conversation_service.return_value
        mock_conv_instance.create_conversation.return_value = {
            "success": True,
            "data": {"uuid": "original-conv-uuid"}
        }
        
        # Mock message service
        mock_msg_instance = mock_message_service.return_value
        mock_msg_instance.create_message.return_value = {
            "success": True,
            "data": mock_message_data
        }
        
        # Mock file read service
        mock_file_read_instance = mock_file_read_service.return_value
        mock_file_read_instance.read_multiple_files_content = AsyncMock(return_value={
            "success": True,
            "data": {
                "files": [mock_file_content["data"]],
                "total_files": 1,
                "successful_reads": 1,
                "failed_reads": 0
            }
        })
        
        # Mock message file repository
        mock_msg_file_repo_instance = mock_message_file_repo.return_value
        mock_msg_file_repo_instance.create_multiple_message_files.return_value = {
            "success": True,
            "data": {"created_relationships": [{"id": 1}]}
        }
        
        # Mock streaming service
        mock_streaming_instance = mock_streaming_service.return_value
        mock_streaming_instance.generate_stream = AsyncMock()
        mock_streaming_instance.generate_stream.return_value = [
            'data: {"type": "initial_metadata"}\n\n',
            'data: {"type": "content", "chunk": "Hello"}\n\n'
        ]
        
        # Mock file repository
        with patch('app.routes.v1.ai_content.FileRepository') as mock_file_repo:
            mock_file_repo_instance = mock_file_repo.return_value
            mock_file_repo_instance.get_file_by_uuid.return_value = {
                "success": True,
                "data": mock_file_data
            }
            
            # Mock UUID service
            with patch('app.routes.v1.ai_content.uuid_service') as mock_uuid:
                mock_uuid.decode_uuid.return_value = "original-file-uuid"
                mock_uuid.encode_uuid.return_value = "encoded-conv-uuid"
                
                # Mock conversation repository
                with patch('app.routes.v1.ai_content.ConversationRepository') as mock_conv_repo:
                    mock_conv_repo_instance = mock_conv_repo.return_value
                    mock_conv_repo_instance.get_conversation_by_uuid.return_value = Mock()
                    mock_conv_repo_instance.add_conversation_users = Mock()
                    
                    # Mock user repository
                    with patch('app.routes.v1.ai_content.UserRepository') as mock_user_repo:
                        mock_user_repo_instance = mock_user_repo.return_value
                        mock_user_repo_instance.get_user_by_email.return_value = Mock()
                        
                        # Execute
                        response = client.post(
                            "/api/v1/ai-content/generate-stream",
                            headers={"Authorization": mock_auth_token},
                            json={
                                "query": "What is in the attached file?",
                                "file_uuids": ["encoded-file-uuid"]
                            }
                        )
                        
                        # Assertions
                        assert response.status_code == 200
                        assert "text/event-stream" in response.headers["content-type"]
                        
                        # Verify file read service was called
                        mock_file_read_instance.read_multiple_files_content.assert_called_once_with(["encoded-file-uuid"])
                        
                        # Verify message file relationships were created
                        mock_msg_file_repo_instance.create_multiple_message_files.assert_called_once()
                        
                        # Verify streaming service was called with file contents
                        mock_streaming_instance.generate_stream.assert_called_once()
                        call_args = mock_streaming_instance.generate_stream.call_args
                        assert "file_contents" in call_args.kwargs
                        assert len(call_args.kwargs["file_contents"]) == 1
    
    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.FileReadService')
    @patch('app.routes.v1.ai_content.MessageFileRepository')
    @patch('app.routes.v1.ai_content.AIContentStreamingService')
    def test_regenerate_stream_with_file_attachments(
        self, 
        mock_streaming_service, 
        mock_message_file_repo, 
        mock_file_read_service, 
        mock_bot_service, 
        mock_message_service, 
        mock_auth_service,
        client, 
        mock_auth_token, 
        mock_user_data, 
        mock_file_data, 
        mock_message_data,
        mock_file_content
    ):
        """Test regenerate-stream API with file attachments"""
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = mock_user_data
        
        # Mock bot service
        mock_bot_instance = mock_bot_service.return_value
        mock_bot_instance.get_bot_user.return_value = {"id": 2, "email": "bot@midora.ai"}
        
        # Mock message service
        mock_msg_instance = mock_message_service.return_value
        mock_msg_instance.get_message_for_regeneration.return_value = {
            "success": True,
            "data": {
                "parent_message": mock_message_data,
                "current_message": mock_message_data
            }
        }
        
        # Mock conversation service
        with patch('app.routes.v1.ai_content.ConversationService') as mock_conv_service:
            mock_conv_instance = mock_conv_service.return_value
            mock_conv_instance.get_conversation_by_message_uuid.return_value = Mock(uuid="original-conv-uuid")
            
            # Mock message file repository
            mock_msg_file_repo_instance = mock_message_file_repo.return_value
            mock_msg_file_repo_instance.get_files_for_message.return_value = {
                "success": True,
                "data": [mock_file_data]
            }
            
            # Mock file read service
            mock_file_read_instance = mock_file_read_service.return_value
            mock_file_read_instance.read_multiple_files_content = AsyncMock(return_value={
                "success": True,
                "data": {
                    "files": [mock_file_content["data"]],
                    "total_files": 1,
                    "successful_reads": 1,
                    "failed_reads": 0
                }
            })
            
            # Mock streaming service
            mock_streaming_instance = mock_streaming_service.return_value
            mock_streaming_instance.generate_stream = AsyncMock()
            mock_streaming_instance.generate_stream.return_value = [
                'data: {"type": "initial_metadata"}\n\n',
                'data: {"type": "content", "chunk": "Hello"}\n\n'
            ]
            
            # Mock UUID service
            with patch('app.routes.v1.ai_content.uuid_service') as mock_uuid:
                mock_uuid.decode_uuid.return_value = "original-message-uuid"
                mock_uuid.encode_uuid.return_value = "encoded-conv-uuid"
                
                # Execute
                response = client.post(
                    "/api/v1/ai-content/regenerate-stream",
                    headers={"Authorization": mock_auth_token},
                    json={
                        "message_uuid": "encoded-message-uuid"
                    }
                )
                
                # Assertions
                assert response.status_code == 200
                assert "text/event-stream" in response.headers["content-type"]
                
                # Verify file attachments were retrieved
                mock_msg_file_repo_instance.get_files_for_message.assert_called_once()
                
                # Verify file content was read
                mock_file_read_instance.read_multiple_files_content.assert_called_once()
                
                # Verify streaming service was called with file contents and skip_file_embedding=True
                mock_streaming_instance.generate_stream.assert_called_once()
                call_args = mock_streaming_instance.generate_stream.call_args
                assert "file_contents" in call_args.kwargs
                assert call_args.kwargs["skip_file_embedding"] is True
    
    @patch('app.routes.v1.ai_content.AuthService')
    def test_generate_stream_invalid_file_uuid(
        self, 
        mock_auth_service,
        client, 
        mock_auth_token, 
        mock_user_data
    ):
        """Test generate-stream API with invalid file UUID"""
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = mock_user_data
        
        # Mock UUID service to raise ValueError
        with patch('app.routes.v1.ai_content.uuid_service') as mock_uuid:
            mock_uuid.decode_uuid.side_effect = ValueError("Invalid UUID")
            
            # Execute
            response = client.post(
                "/api/v1/ai-content/generate-stream",
                headers={"Authorization": mock_auth_token},
                json={
                    "query": "What is in the attached file?",
                    "file_uuids": ["invalid-uuid"]
                }
            )
            
            # Assertions
            assert response.status_code == 200  # Should still work, just skip invalid files
            assert "text/event-stream" in response.headers["content-type"]
    
    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.ConversationService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.FileReadService')
    @patch('app.routes.v1.ai_content.MessageFileRepository')
    @patch('app.routes.v1.ai_content.AIContentStreamingService')
    def test_generate_stream_file_read_error(
        self, 
        mock_streaming_service, 
        mock_message_file_repo, 
        mock_file_read_service, 
        mock_bot_service, 
        mock_message_service, 
        mock_conversation_service, 
        mock_auth_service,
        client, 
        mock_auth_token, 
        mock_user_data, 
        mock_message_data
    ):
        """Test generate-stream API when file reading fails"""
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = mock_user_data
        
        # Mock bot service
        mock_bot_instance = mock_bot_service.return_value
        mock_bot_instance.get_bot_user.return_value = {"id": 2, "email": "bot@midora.ai"}
        
        # Mock conversation service
        mock_conv_instance = mock_conversation_service.return_value
        mock_conv_instance.create_conversation.return_value = {
            "success": True,
            "data": {"uuid": "original-conv-uuid"}
        }
        
        # Mock message service
        mock_msg_instance = mock_message_service.return_value
        mock_msg_instance.create_message.return_value = {
            "success": True,
            "data": mock_message_data
        }
        
        # Mock file read service to return error
        mock_file_read_instance = mock_file_read_service.return_value
        mock_file_read_instance.read_multiple_files_content = AsyncMock(return_value={
            "success": False,
            "error_message": "File not found"
        })
        
        # Mock streaming service
        mock_streaming_instance = mock_streaming_service.return_value
        mock_streaming_instance.generate_stream = AsyncMock()
        mock_streaming_instance.generate_stream.return_value = [
            'data: {"type": "initial_metadata"}\n\n',
            'data: {"type": "content", "chunk": "Hello"}\n\n'
        ]
        
        # Mock other dependencies
        with patch('app.routes.v1.ai_content.FileRepository'), \
             patch('app.routes.v1.ai_content.uuid_service') as mock_uuid, \
             patch('app.routes.v1.ai_content.ConversationRepository') as mock_conv_repo, \
             patch('app.routes.v1.ai_content.UserRepository') as mock_user_repo:
            
            mock_uuid.decode_uuid.return_value = "original-file-uuid"
            mock_uuid.encode_uuid.return_value = "encoded-conv-uuid"
            mock_conv_repo_instance = mock_conv_repo.return_value
            mock_conv_repo_instance.get_conversation_by_uuid.return_value = Mock()
            mock_conv_repo_instance.add_conversation_users = Mock()
            mock_user_repo_instance = mock_user_repo.return_value
            mock_user_repo_instance.get_user_by_email.return_value = Mock()
            
            # Execute
            response = client.post(
                "/api/v1/ai-content/generate-stream",
                headers={"Authorization": mock_auth_token},
                json={
                    "query": "What is in the attached file?",
                    "file_uuids": ["encoded-file-uuid"]
                }
            )
            
            # Assertions
            assert response.status_code == 200  # Should still work, just skip failed files
            assert "text/event-stream" in response.headers["content-type"]
            
            # Verify streaming service was called with empty file contents
            mock_streaming_instance.generate_stream.assert_called_once()
            call_args = mock_streaming_instance.generate_stream.call_args
            assert "file_contents" in call_args.kwargs
            assert len(call_args.kwargs["file_contents"]) == 0
