"""
Unit tests for MessageFileRepository
"""

import pytest
from unittest.mock import Mock, patch
from app.repositories.message_file_repository import MessageFileRepository
from app.models.message_file import MessageFile


class TestMessageFileRepository:
    """Test cases for MessageFileRepository"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock()
    
    @pytest.fixture
    def message_file_repo(self, mock_db):
        """MessageFileRepository instance"""
        return MessageFileRepository(mock_db)
    
    def test_create_message_file_success(self, message_file_repo, mock_db):
        """Test successful message file creation"""
        # Mock data
        message_id = 1
        file_id = 2
        
        # Mock database query for existing relationship
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        # Mock new message file
        mock_message_file = Mock()
        mock_message_file.to_dict.return_value = {
            "id": 1,
            "message_id": message_id,
            "file_id": file_id
        }
        
        # Mock database operations
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock(side_effect=lambda obj: setattr(obj, 'id', 1))
        
        with patch('app.repositories.message_file_repository.MessageFile', return_value=mock_message_file):
            # Execute
            result = message_file_repo.create_message_file(message_id, file_id)
            
            # Assertions
            assert result["success"] is True
            assert result["data"]["message_id"] == message_id
            assert result["data"]["file_id"] == file_id
            mock_db.add.assert_called_once()
            mock_db.commit.assert_called_once()
    
    def test_create_message_file_existing_relationship(self, message_file_repo, mock_db):
        """Test message file creation when relationship already exists"""
        # Mock data
        message_id = 1
        file_id = 2
        
        # Mock existing relationship
        existing_message_file = Mock()
        existing_message_file.to_dict.return_value = {
            "id": 1,
            "message_id": message_id,
            "file_id": file_id
        }
        
        mock_db.query.return_value.filter.return_value.first.return_value = existing_message_file
        
        # Execute
        result = message_file_repo.create_message_file(message_id, file_id)
        
        # Assertions
        assert result["success"] is True
        assert result["data"]["message_id"] == message_id
        assert result["data"]["file_id"] == file_id
        mock_db.add.assert_not_called()
    
    def test_create_message_file_database_error(self, message_file_repo, mock_db):
        """Test message file creation with database error"""
        # Mock data
        message_id = 1
        file_id = 2
        
        # Mock database error
        mock_db.query.return_value.filter.return_value.first.return_value = None
        mock_db.add.side_effect = Exception("Database error")
        mock_db.rollback = Mock()
        
        with patch('app.repositories.message_file_repository.MessageFile'):
            # Execute
            result = message_file_repo.create_message_file(message_id, file_id)
            
            # Assertions
            assert result["success"] is False
            assert result["error_type"] == "MESSAGE_FILE_CREATION_FAILED"
            assert "Failed to create message file relationship" in result["error_message"]
            mock_db.rollback.assert_called_once()
    
    def test_create_multiple_message_files(self, message_file_repo):
        """Test creating multiple message file relationships"""
        # Mock data
        message_id = 1
        file_ids = [2, 3, 4]
        
        # Mock individual creation results
        with patch.object(message_file_repo, 'create_message_file') as mock_create:
            mock_create.side_effect = [
                {"success": True, "data": {"id": 1, "message_id": 1, "file_id": 2}},
                {"success": True, "data": {"id": 2, "message_id": 1, "file_id": 3}},
                {"success": False, "error_message": "File not found", "error_type": "FILE_NOT_FOUND"}
            ]
            
            # Execute
            result = message_file_repo.create_multiple_message_files(message_id, file_ids)
            
            # Assertions
            assert result["success"] is True
            assert result["data"]["total_requested"] == 3
            assert result["data"]["successful_creations"] == 2
            assert result["data"]["failed_creations"] == 1
            assert len(result["data"]["created_relationships"]) == 2
            assert len(result["data"]["failed_relationships"]) == 1
    
    def test_get_message_files_by_message_id(self, message_file_repo, mock_db):
        """Test getting message files by message ID"""
        # Mock data
        message_id = 1
        
        # Mock message files
        mock_message_file1 = Mock()
        mock_message_file1.to_dict.return_value = {"id": 1, "message_id": message_id, "file_id": 2}
        
        mock_message_file2 = Mock()
        mock_message_file2.to_dict.return_value = {"id": 2, "message_id": message_id, "file_id": 3}
        
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_message_file1, mock_message_file2]
        
        # Execute
        result = message_file_repo.get_message_files_by_message_id(message_id)
        
        # Assertions
        assert result["success"] is True
        assert len(result["data"]) == 2
        assert result["data"][0]["message_id"] == message_id
        assert result["data"][1]["message_id"] == message_id
    
    def test_get_message_files_by_file_id(self, message_file_repo, mock_db):
        """Test getting message files by file ID"""
        # Mock data
        file_id = 2
        
        # Mock message files
        mock_message_file = Mock()
        mock_message_file.to_dict.return_value = {"id": 1, "message_id": 1, "file_id": file_id}
        
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_message_file]
        
        # Execute
        result = message_file_repo.get_message_files_by_file_id(file_id)
        
        # Assertions
        assert result["success"] is True
        assert len(result["data"]) == 1
        assert result["data"][0]["file_id"] == file_id
    
    def test_get_message_file_by_ids_success(self, message_file_repo, mock_db):
        """Test getting message file by message and file IDs"""
        # Mock data
        message_id = 1
        file_id = 2
        
        # Mock message file
        mock_message_file = Mock()
        mock_message_file.to_dict.return_value = {"id": 1, "message_id": message_id, "file_id": file_id}
        
        mock_db.query.return_value.filter.return_value.first.return_value = mock_message_file
        
        # Execute
        result = message_file_repo.get_message_file_by_ids(message_id, file_id)
        
        # Assertions
        assert result["success"] is True
        assert result["data"]["message_id"] == message_id
        assert result["data"]["file_id"] == file_id
    
    def test_get_message_file_by_ids_not_found(self, message_file_repo, mock_db):
        """Test getting message file by IDs when not found"""
        # Mock data
        message_id = 1
        file_id = 2
        
        # Mock no result
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        # Execute
        result = message_file_repo.get_message_file_by_ids(message_id, file_id)
        
        # Assertions
        assert result["success"] is False
        assert result["error_type"] == "MESSAGE_FILE_NOT_FOUND"
        assert "Message file relationship not found" in result["error_message"]
    
    def test_delete_message_file_success(self, message_file_repo, mock_db):
        """Test successful message file deletion"""
        # Mock data
        message_id = 1
        file_id = 2
        
        # Mock message file
        mock_message_file = Mock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_message_file
        
        # Execute
        result = message_file_repo.delete_message_file(message_id, file_id)
        
        # Assertions
        assert result["success"] is True
        assert result["data"]["deleted"] is True
        mock_db.delete.assert_called_once_with(mock_message_file)
        mock_db.commit.assert_called_once()
    
    def test_delete_message_file_not_found(self, message_file_repo, mock_db):
        """Test message file deletion when not found"""
        # Mock data
        message_id = 1
        file_id = 2
        
        # Mock no result
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        # Execute
        result = message_file_repo.delete_message_file(message_id, file_id)
        
        # Assertions
        assert result["success"] is False
        assert result["error_type"] == "MESSAGE_FILE_NOT_FOUND"
        assert "Message file relationship not found" in result["error_message"]
    
    def test_delete_message_files_by_message_id(self, message_file_repo, mock_db):
        """Test deleting all message files by message ID"""
        # Mock data
        message_id = 1
        
        # Mock message files
        mock_message_file1 = Mock()
        mock_message_file2 = Mock()
        
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_message_file1, mock_message_file2]
        
        # Execute
        result = message_file_repo.delete_message_files_by_message_id(message_id)
        
        # Assertions
        assert result["success"] is True
        assert result["data"]["deleted"] is True
        assert result["data"]["deleted_count"] == 2
        assert mock_db.delete.call_count == 2
        mock_db.commit.assert_called_once()
    
    def test_get_files_for_message(self, message_file_repo, mock_db):
        """Test getting files for a message"""
        # Mock data
        message_id = 1
        
        # Mock files
        mock_file1 = Mock()
        mock_file1.to_dict.return_value = {"id": 2, "filename": "file1.txt"}
        
        mock_file2 = Mock()
        mock_file2.to_dict.return_value = {"id": 3, "filename": "file2.txt"}
        
        mock_db.query.return_value.join.return_value.filter.return_value.all.return_value = [mock_file1, mock_file2]
        
        # Execute
        result = message_file_repo.get_files_for_message(message_id)
        
        # Assertions
        assert result["success"] is True
        assert len(result["data"]) == 2
        assert result["data"][0]["filename"] == "file1.txt"
        assert result["data"][1]["filename"] == "file2.txt"
    
    def test_get_messages_for_file(self, message_file_repo, mock_db):
        """Test getting messages for a file"""
        # Mock data
        file_id = 2
        
        # Mock messages
        mock_message = Mock()
        mock_message.to_dict.return_value = {"id": 1, "content": "Test message"}
        
        mock_db.query.return_value.join.return_value.filter.return_value.all.return_value = [mock_message]
        
        # Execute
        result = message_file_repo.get_messages_for_file(file_id)
        
        # Assertions
        assert result["success"] is True
        assert len(result["data"]) == 1
        assert result["data"][0]["content"] == "Test message"
