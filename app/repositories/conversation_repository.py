from sqlalchemy.orm import Session
from sqlalchemy import and_, desc, asc, func
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.conversation_user import ConversationUser
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

class ConversationRepository:
    """
    Repository class for conversation-related database operations.
    
    This repository handles all database interactions for conversation management,
    including CRUD operations and user access queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ConversationRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_conversation(self, name: str, created_by: int) -> Conversation:
        """
        Create a new conversation.
        
        Args:
            name: Name of the conversation
            created_by: ID of the user creating the conversation
            
        Returns:
            Conversation: Created conversation object
        """
        conversation = Conversation(
            name=name.strip(),
            created_by=created_by
        )
        self.db.add(conversation)
        self.db.flush()
        return conversation

    def add_conversation_users(self, conversation_id: int, user_ids: List[int]) -> None:
        """
        Add users to a conversation.
        
        Args:
            conversation_id: ID of the conversation
            user_ids: List of user IDs to add
        """
        for user_id in user_ids:
            if not self.check_user_access_to_conversation(conversation_id, user_id):
                conversation_user = ConversationUser(
                    conversation_id=conversation_id,
                    user_id=user_id
                )
                self.db.add(conversation_user)

    def get_conversation_by_uuid(self, conversation_uuid: str, include_deleted: bool = False, include_archived: bool = False) -> Optional[Conversation]:
        """
        Get conversation by UUID.
        
        Args:
            conversation_uuid: UUID of the conversation
            include_deleted: Whether to include deleted conversations
            include_archived: Whether to include archived conversations
            
        Returns:
            Optional[Conversation]: Conversation object if found, None otherwise
        """
        query = self.db.query(Conversation).filter(Conversation.uuid == conversation_uuid)
        
        if not include_deleted:
            query = query.filter(Conversation.deleted_at.is_(None))
        
        if not include_archived:
            query = query.filter(
                (Conversation.is_archived == False) | (Conversation.is_archived.is_(None))
            )
        
        return query.first()

    def get_conversation_by_id(self, conversation_id: int, include_deleted: bool = False, include_archived: bool = False) -> Optional[Conversation]:
        """
        Get conversation by ID.
        
        Args:
            conversation_id: ID of the conversation
            include_deleted: Whether to include deleted conversations
            include_archived: Whether to include archived conversations
            
        Returns:
            Optional[Conversation]: Conversation object if found, None otherwise
        """
        query = self.db.query(Conversation).filter(Conversation.id == conversation_id)
        
        if not include_deleted:
            query = query.filter(Conversation.deleted_at.is_(None))
        
        if not include_archived:
            query = query.filter(
                (Conversation.is_archived == False) | (Conversation.is_archived.is_(None))
            )
        
        return query.first()

    def get_conversations_for_user(self, user_id: int, page: int = 1, per_page: int = 10, order_by: str = "created_at") -> Dict[str, Any]:
        """
        Get conversations for a specific user with pagination and ordering.
        Excludes conversations that are linked to any project.
        
        Args:
            user_id: ID of the user
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Dict containing conversations data with pagination info
        """
        from app.models.project_conversation import ProjectConversation
        from sqlalchemy import not_
        
        offset = (page - 1) * per_page
        
        # Subquery to get conversation IDs linked to projects (excluding soft deleted)
        project_linked_subquery = self.db.query(ProjectConversation.conversation_id).filter(
            ProjectConversation.deleted_at.is_(None)
        ).distinct().subquery()
        
        conversations_query = self.db.query(Conversation).join(
            ConversationUser,
            Conversation.id == ConversationUser.conversation_id
        ).outerjoin(
            project_linked_subquery,
            Conversation.id == project_linked_subquery.c.conversation_id
        ).filter(
            ConversationUser.user_id == user_id,
            project_linked_subquery.c.conversation_id.is_(None),
            Conversation.deleted_at.is_(None),
            (Conversation.is_archived == False) | (Conversation.is_archived.is_(None))
        )
        
        # Apply ordering
        conversations_query = self._apply_ordering(conversations_query, order_by)
        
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

    def get_archived_conversations_for_user(self, user_id: int, page: int = 1, per_page: int = 10, order_by: str = "created_at") -> Dict[str, Any]:
        """
        Get archived conversations for a specific user with pagination and ordering.
        Excludes conversations that are linked to any project.
        
        Args:
            user_id: ID of the user
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Dict containing archived conversations data with pagination info
        """
        from app.models.project_conversation import ProjectConversation
        
        offset = (page - 1) * per_page
        
        project_linked_subquery = self.db.query(ProjectConversation.conversation_id).filter(
            ProjectConversation.deleted_at.is_(None)
        ).distinct().subquery()
        
        conversations_query = self.db.query(Conversation).join(
            ConversationUser,
            Conversation.id == ConversationUser.conversation_id
        ).outerjoin(
            project_linked_subquery,
            Conversation.id == project_linked_subquery.c.conversation_id
        ).filter(
            ConversationUser.user_id == user_id,
            project_linked_subquery.c.conversation_id.is_(None),
            Conversation.deleted_at.is_(None),
            Conversation.is_archived == True
        )
        
        conversations_query = self._apply_ordering(conversations_query, order_by)
        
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

    def check_user_access_to_conversation(self, conversation_id: int, user_id: int) -> bool:
        """
        Check if user has access to a conversation.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user
            
        Returns:
            bool: True if user has access, False otherwise
        """
        conversation_user = self.db.query(ConversationUser).filter(
            and_(
                ConversationUser.conversation_id == conversation_id,
                ConversationUser.user_id == user_id
            )
        ).first()
        
        return conversation_user is not None

    def check_user_is_creator(self, conversation_id: int, user_id: int) -> bool:
        """
        Check if user is the creator of a conversation.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user
            
        Returns:
            bool: True if user is creator, False otherwise
        """
        conversation = self.db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.deleted_at.is_(None)
        ).first()
        return conversation and conversation.created_by == user_id

    def delete_conversation(self, conversation_id: int) -> bool:
        """
        Soft delete a conversation by setting deleted_at timestamp.
        
        Args:
            conversation_id: ID of the conversation to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        conversation = self.db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.deleted_at.is_(None)
        ).first()
        if conversation:
            conversation.deleted_at = datetime.now(timezone.utc)
            return True
        return False
    
    def archive_conversation(self, conversation_id: int) -> bool:
        """
        Archive a conversation by setting is_archived to True.
        
        Args:
            conversation_id: ID of the conversation to archive
            
        Returns:
            bool: True if archiving successful, False otherwise
        """
        conversation = self.db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.deleted_at.is_(None)
        ).first()
        if conversation:
            conversation.is_archived = True
            return True
        return False
    
    def unarchive_conversation(self, conversation_id: int) -> bool:
        """
        Unarchive a conversation by setting is_archived to False.
        
        Args:
            conversation_id: ID of the conversation to unarchive
            
        Returns:
            bool: True if unarchiving successful, False otherwise
        """
        conversation = self.db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.deleted_at.is_(None)
        ).first()
        if conversation:
            conversation.is_archived = False
            return True
        return False

    def get_conversation_participants(self, conversation_id: int) -> List[int]:
        """
        Get list of user IDs participating in a conversation.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            List[int]: List of user IDs
        """
        conversation_users = self.db.query(ConversationUser).filter(
            ConversationUser.conversation_id == conversation_id
        ).all()
        
        return [cu.user_id for cu in conversation_users]

    def update_conversation_name(self, conversation_id: int, new_name: str) -> bool:
        """
        Update conversation name.
        
        Args:
            conversation_id: ID of the conversation
            new_name: New name for the conversation
            
        Returns:
            bool: True if update successful, False otherwise
        """
        conversation = self.db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.deleted_at.is_(None),
            (Conversation.is_archived == False) | (Conversation.is_archived.is_(None))
        ).first()
        if conversation:
            conversation.name = new_name.strip()
            return True
        return False

    def _apply_ordering(self, query, order_by: str):
        """
        Apply ordering to the query based on the order_by parameter.
        
        Args:
            query: SQLAlchemy query object
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Query with ordering applied
        """
        # Valid fields for ordering
        valid_fields = {
            "id": Conversation.id,
            "name": Conversation.name,
            "created_at": Conversation.created_at,
            "updated_at": Conversation.updated_at,
            "created_by": Conversation.created_by
        }
        
        # Determine sort direction and field
        if order_by.startswith("-"):
            field_name = order_by[1:]  # Remove the minus sign
            direction = desc
        else:
            field_name = order_by
            direction = asc
        
        # Special handling for ordering by last message timestamp
        if field_name == "last_message_at":
            # Subquery to compute last message timestamp per conversation
            last_msg_subq = (
                self.db.query(
                    Message.conversation_id.label("conversation_id"),
                    func.max(Message.created_at).label("last_message_at")
                )
                .group_by(Message.conversation_id)
                .subquery()
            )

            # Left join to include conversations without messages
            query = query.outerjoin(last_msg_subq, Conversation.id == last_msg_subq.c.conversation_id)
            # Order by the aggregated last_message_at field
            return query.order_by(direction(last_msg_subq.c.last_message_at))

        # Validate field name
        if field_name not in valid_fields:
            # Default to created_at if invalid field
            field_name = "created_at"
        
        # Apply ordering
        return query.order_by(direction(valid_fields[field_name])) 
    
    def get_conversation_by_message_uuid(self, message_uuid: str) -> Optional[Conversation]:
        """
        Get conversation by message UUID.
        
        Args:
            message_uuid: UUID of the message
            
        Returns:
            Optional[Conversation]: Conversation object if found, None otherwise
        """
        return self.db.query(Conversation).join(
            Message, Conversation.id == Message.conversation_id
        ).filter(
            Message.uuid == message_uuid,
            Conversation.deleted_at.is_(None),
            (Conversation.is_archived == False) | (Conversation.is_archived.is_(None))
        ).first()