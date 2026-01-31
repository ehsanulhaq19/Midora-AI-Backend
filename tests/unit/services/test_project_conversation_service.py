"""
Unit tests for Project Conversation Service
Tests the business logic for linking and unlinking conversations with projects
"""

import pytest
from sqlalchemy.orm import Session
from app.services.project_conversation_service import ProjectConversationService
from app.models.project import Project
from app.models.conversation import Conversation
from app.models.project_conversation import ProjectConversation
from app.constants.error_types import (
    ERROR_PROJECT_NOT_FOUND,
    ERROR_PROJECT_ACCESS_DENIED,
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED,
    ERROR_PROJECT_CONVERSATION_NOT_FOUND,
    ERROR_PROJECT_CONVERSATION_CREATION_FAILED
)


class TestProjectConversationService:
    """
    Test suite for ProjectConversationService
    """

    @pytest.fixture
    def db_session(self):
        """
        Fixture providing a mock database session
        """
        from unittest.mock import MagicMock
        return MagicMock(spec=Session)

    @pytest.fixture
    def project_conversation_service(self, db_session):
        """
        Fixture providing ProjectConversationService instance
        """
        return ProjectConversationService(db_session)

    def test_link_conversation_to_project_success(self, project_conversation_service, db_session):
        """
        Test successful linking of conversation to project
        """
        from unittest.mock import MagicMock
        
        user_id = 1
        project = MagicMock(spec=Project)
        project.id = 1
        conversation = MagicMock(spec=Conversation)
        conversation.id = 1
        project_uuid = "test_project_uuid"
        conversation_uuid = "test_conversation_uuid"
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=True
        )
        project_conversation_service.conversation_repository.get_conversation_by_uuid = MagicMock(
            return_value=conversation
        )
        project_conversation_service._check_user_owns_conversation = MagicMock(
            return_value=True
        )
        project_conversation_service.project_conversation_repository.get_project_conversation = MagicMock(
            return_value=None
        )
        project_conversation_service.project_conversation_repository.get_project_conversations_by_conversation_id = MagicMock(
            return_value=[]
        )
        
        project_conversation = MagicMock(spec=ProjectConversation)
        project_conversation.to_dict = MagicMock(return_value={"uuid": "test_uuid"})
        
        project_conversation_service.project_conversation_repository.create_project_conversation = MagicMock(
            return_value=project_conversation
        )
        
        result = project_conversation_service.link_conversation_to_project(
            project_uuid=project_uuid,
            conversation_uuid=conversation_uuid,
            user_id=user_id
        )
        
        assert result["success"] is True
        assert result["message"] == "Conversation linked to project successfully"
        db_session.commit.assert_called_once()

    def test_link_conversation_project_not_found(self, project_conversation_service):
        """
        Test linking when project is not found
        """
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=None
        )
        
        result = project_conversation_service.link_conversation_to_project(
            project_uuid="invalid_project",
            conversation_uuid="test_conversation",
            user_id=1
        )
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_PROJECT_NOT_FOUND

    def test_link_conversation_project_access_denied(self, project_conversation_service):
        """
        Test linking when user is not project creator
        """
        from unittest.mock import MagicMock
        
        project = MagicMock(spec=Project)
        project.id = 1
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=False
        )
        
        result = project_conversation_service.link_conversation_to_project(
            project_uuid="test_project",
            conversation_uuid="test_conversation",
            user_id=999
        )
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_PROJECT_ACCESS_DENIED

    def test_link_conversation_conversation_not_found(self, project_conversation_service):
        """
        Test linking when conversation is not found
        """
        from unittest.mock import MagicMock
        
        project = MagicMock(spec=Project)
        project.id = 1
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=True
        )
        project_conversation_service.conversation_repository.get_conversation_by_uuid = MagicMock(
            return_value=None
        )
        
        result = project_conversation_service.link_conversation_to_project(
            project_uuid="test_project",
            conversation_uuid="invalid_conversation",
            user_id=1
        )
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_CONVERSATION_NOT_FOUND

    def test_link_conversation_conversation_access_denied(self, project_conversation_service):
        """
        Test linking when user is not conversation creator
        """
        from unittest.mock import MagicMock
        
        project = MagicMock(spec=Project)
        project.id = 1
        conversation = MagicMock(spec=Conversation)
        conversation.id = 1
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=True
        )
        project_conversation_service.conversation_repository.get_conversation_by_uuid = MagicMock(
            return_value=conversation
        )
        project_conversation_service._check_user_owns_conversation = MagicMock(
            return_value=False
        )
        
        result = project_conversation_service.link_conversation_to_project(
            project_uuid="test_project",
            conversation_uuid="test_conversation",
            user_id=999
        )
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_CONVERSATION_ACCESS_DENIED

    def test_link_conversation_already_linked(self, project_conversation_service):
        """
        Test linking when conversation is already linked to the same project
        """
        from unittest.mock import MagicMock
        
        project = MagicMock(spec=Project)
        project.id = 1
        conversation = MagicMock(spec=Conversation)
        conversation.id = 1
        existing_link = MagicMock(spec=ProjectConversation)
        existing_link.to_dict = MagicMock(return_value={"uuid": "existing_link_uuid"})
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=True
        )
        project_conversation_service.conversation_repository.get_conversation_by_uuid = MagicMock(
            return_value=conversation
        )
        project_conversation_service._check_user_owns_conversation = MagicMock(
            return_value=True
        )
        project_conversation_service.project_conversation_repository.get_project_conversation = MagicMock(
            return_value=existing_link
        )
        
        result = project_conversation_service.link_conversation_to_project(
            project_uuid="test_project",
            conversation_uuid="test_conversation",
            user_id=1
        )
        
        assert result["success"] is True
        assert result["message"] == "Conversation already linked to project"

    def test_link_conversation_removes_previous_link(self, project_conversation_service, db_session):
        """
        Test that linking removes previous project association
        """
        from unittest.mock import MagicMock
        
        user_id = 1
        project = MagicMock(spec=Project)
        project.id = 1
        conversation = MagicMock(spec=Conversation)
        conversation.id = 1
        
        previous_link = MagicMock(spec=ProjectConversation)
        previous_link.project_id = 2
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=True
        )
        project_conversation_service.conversation_repository.get_conversation_by_uuid = MagicMock(
            return_value=conversation
        )
        project_conversation_service._check_user_owns_conversation = MagicMock(
            return_value=True
        )
        project_conversation_service.project_conversation_repository.get_project_conversation = MagicMock(
            return_value=None
        )
        project_conversation_service.project_conversation_repository.get_project_conversations_by_conversation_id = MagicMock(
            return_value=[previous_link]
        )
        project_conversation_service.project_conversation_repository.soft_delete_project_conversation = MagicMock(
            return_value=True
        )
        
        new_link = MagicMock(spec=ProjectConversation)
        new_link.to_dict = MagicMock(return_value={"uuid": "new_link_uuid"})
        
        project_conversation_service.project_conversation_repository.create_project_conversation = MagicMock(
            return_value=new_link
        )
        
        result = project_conversation_service.link_conversation_to_project(
            project_uuid="test_project",
            conversation_uuid="test_conversation",
            user_id=user_id
        )
        
        assert result["success"] is True
        project_conversation_service.project_conversation_repository.soft_delete_project_conversation.assert_called_once_with(
            previous_link.project_id, conversation.id
        )
        db_session.commit.assert_called_once()

    def test_unlink_conversation_success(self, project_conversation_service, db_session):
        """
        Test successful unlinking of conversation from project
        """
        from unittest.mock import MagicMock
        
        user_id = 1
        project = MagicMock(spec=Project)
        project.id = 1
        conversation = MagicMock(spec=Conversation)
        conversation.id = 1
        existing_link = MagicMock(spec=ProjectConversation)
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=True
        )
        project_conversation_service.conversation_repository.get_conversation_by_uuid = MagicMock(
            return_value=conversation
        )
        project_conversation_service._check_user_owns_conversation = MagicMock(
            return_value=True
        )
        project_conversation_service.project_conversation_repository.get_project_conversation = MagicMock(
            return_value=existing_link
        )
        project_conversation_service.project_conversation_repository.soft_delete_project_conversation = MagicMock(
            return_value=True
        )
        
        result = project_conversation_service.unlink_conversation_from_project(
            project_uuid="test_project",
            conversation_uuid="test_conversation",
            user_id=user_id
        )
        
        assert result["success"] is True
        assert result["message"] == "Conversation unlinked from project successfully"
        db_session.commit.assert_called_once()

    def test_unlink_conversation_not_linked(self, project_conversation_service):
        """
        Test unlinking when conversation is not linked to project
        """
        from unittest.mock import MagicMock
        
        project = MagicMock(spec=Project)
        project.id = 1
        conversation = MagicMock(spec=Conversation)
        conversation.id = 1
        
        project_conversation_service.project_repository.get_project_by_uuid = MagicMock(
            return_value=project
        )
        project_conversation_service.project_repository.check_user_is_creator = MagicMock(
            return_value=True
        )
        project_conversation_service.conversation_repository.get_conversation_by_uuid = MagicMock(
            return_value=conversation
        )
        project_conversation_service._check_user_owns_conversation = MagicMock(
            return_value=True
        )
        project_conversation_service.project_conversation_repository.get_project_conversation = MagicMock(
            return_value=None
        )
        
        result = project_conversation_service.unlink_conversation_from_project(
            project_uuid="test_project",
            conversation_uuid="test_conversation",
            user_id=1
        )
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_PROJECT_CONVERSATION_NOT_FOUND

    def test_check_user_owns_conversation(self, project_conversation_service):
        """
        Test user ownership check for conversation
        """
        from unittest.mock import MagicMock
        
        conversation = MagicMock(spec=Conversation)
        conversation.created_by = 1
        
        project_conversation_service.conversation_repository.get_conversation_by_id = MagicMock(
            return_value=conversation
        )
        
        result = project_conversation_service._check_user_owns_conversation(
            conversation_id=1,
            user_id=1
        )
        
        assert result is True
        
        result = project_conversation_service._check_user_owns_conversation(
            conversation_id=1,
            user_id=999
        )
        
        assert result is False

    def test_check_user_owns_conversation_not_found(self, project_conversation_service):
        """
        Test user ownership check when conversation is not found
        """
        project_conversation_service.conversation_repository.get_conversation_by_id = MagicMock(
            return_value=None
        )
        
        result = project_conversation_service._check_user_owns_conversation(
            conversation_id=999,
            user_id=1
        )
        
        assert result is False

