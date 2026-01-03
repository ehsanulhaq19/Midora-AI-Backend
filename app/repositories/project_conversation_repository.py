from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, asc
from app.models.project_conversation import ProjectConversation
from app.models.conversation import Conversation
from typing import Optional, List, Dict, Any
from datetime import datetime

class ProjectConversationRepository:
    """
    Repository class for project conversation relationship database operations.
    
    This repository handles all database interactions for project-conversation relationships,
    including CRUD operations with soft delete support.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ProjectConversationRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_project_conversation(self, project_id: int, conversation_id: int) -> ProjectConversation:
        """
        Create a new project conversation relationship.
        
        Args:
            project_id: ID of the project
            conversation_id: ID of the conversation
            
        Returns:
            ProjectConversation: Created project conversation object
        """
        project_conversation = ProjectConversation(
            project_id=project_id,
            conversation_id=conversation_id,
            deleted_at=None
        )
        self.db.add(project_conversation)
        self.db.flush()
        return project_conversation

    def get_project_conversation(self, project_id: int, conversation_id: int) -> Optional[ProjectConversation]:
        """
        Get project conversation relationship by project and conversation IDs (excluding soft deleted).
        
        Args:
            project_id: ID of the project
            conversation_id: ID of the conversation
            
        Returns:
            Optional[ProjectConversation]: ProjectConversation object if found, None otherwise
        """
        return self.db.query(ProjectConversation).filter(
            and_(
                ProjectConversation.project_id == project_id,
                ProjectConversation.conversation_id == conversation_id,
                ProjectConversation.deleted_at.is_(None)
            )
        ).first()

    def get_project_conversations_by_project_id(self, project_id: int, page: int = 1, per_page: int = 10, order_by: str = "-created_at", is_archived: bool = False) -> Dict[str, Any]:
        """
        Get all conversations for a project with pagination (excluding soft deleted).
        
        Args:
            project_id: ID of the project
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Field to order by (default: "-created_at" for descending)
            is_archived: Whether to include archived conversations (default: False)
        Returns:
            Dict containing conversations data with pagination info
        """
        offset = (page - 1) * per_page
        
        conversations_query = self.db.query(Conversation).join(
            ProjectConversation,
            Conversation.id == ProjectConversation.conversation_id
        ).filter(
            and_(
                ProjectConversation.project_id == project_id,
                ProjectConversation.deleted_at.is_(None),
                Conversation.is_archived.is_(is_archived)
            )
        )
        
        # Apply ordering
        if order_by.startswith("-"):
            field_name = order_by[1:]
            direction = desc
        else:
            field_name = order_by
            direction = asc
        
        valid_fields = {
            "id": Conversation.id,
            "name": Conversation.name,
            "created_at": Conversation.created_at,
            "updated_at": Conversation.updated_at
        }
        
        if field_name not in valid_fields:
            field_name = "created_at"
            direction = desc
        
        conversations_query = conversations_query.order_by(direction(valid_fields[field_name]))
        
        total = conversations_query.count()
        conversations = conversations_query.offset(offset).limit(per_page).all()
        
        total_pages = (total + per_page - 1) // per_page
        
        return {
            "conversations": conversations,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }

    def get_project_conversations_by_conversation_id(self, conversation_id: int) -> List[ProjectConversation]:
        """
        Get all project conversations for a conversation (excluding soft deleted).
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            List[ProjectConversation]: List of project conversation relationships
        """
        return self.db.query(ProjectConversation).filter(
            and_(
                ProjectConversation.conversation_id == conversation_id,
                ProjectConversation.deleted_at.is_(None)
            )
        ).all()

    def soft_delete_project_conversation(self, project_id: int, conversation_id: int) -> bool:
        """
        Soft delete a project conversation relationship by setting deleted_at timestamp.
        
        Args:
            project_id: ID of the project
            conversation_id: ID of the conversation
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        project_conversation = self.get_project_conversation(project_id, conversation_id)
        if project_conversation:
            project_conversation.deleted_at = datetime.utcnow()
            return True
        return False

