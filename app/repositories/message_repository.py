from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, desc, asc
from app.models.message import Message
from app.models.message_user import MessageUser
from app.models.query_usage import QueryUsage
from typing import Optional, List, Dict, Any
from datetime import datetime

class MessageRepository:
    """
    Repository class for message-related database operations.
    
    This repository handles all database interactions for message management,
    including CRUD operations and user access queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize MessageRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def _parse_order_by(self, order_by: str):
        """
        Parse order_by parameter and return appropriate SQLAlchemy ordering.
        
        Args:
            order_by: Order by field with optional '-' prefix for descending
            
        Returns:
            SQLAlchemy ordering expression
        """
        # Valid fields for ordering
        valid_fields = {
            'id': Message.id,
            'created_at': Message.created_at,
            'updated_at': Message.updated_at,
            'content': Message.content,
            'sender_id': Message.sender_id,
            'conversation_id': Message.conversation_id
        }
        
        # Check if descending order is requested
        if order_by.startswith('-'):
            field_name = order_by[1:]
            if field_name in valid_fields:
                return desc(valid_fields[field_name])
        else:
            if order_by in valid_fields:
                return asc(valid_fields[order_by])
        
        # Default to descending created_at if invalid field
        return desc(Message.created_at)

    def create_message(self, content: str, sender_id: int, conversation_id: int, parent_message_id: int = None) -> Message:
        """
        Create a new message.
        
        Args:
            content: Content of the message
            sender_id: ID of the user sending the message
            conversation_id: ID of the conversation
            parent_message_id: ID of the parent message (optional)
            
        Returns:
            Message: Created message object
        """
        print(f"parent_message_id repo: {parent_message_id}")
        message = Message(
            content=content.strip(),
            sender_id=sender_id,
            conversation_id=conversation_id,
            parent_message_id=parent_message_id
        )
        self.db.add(message)
        self.db.flush()
        return message

    def add_message_users(self, message_id: int, user_ids: List[int]) -> None:
        """
        Add message-user relationships for all conversation participants.
        
        Args:
            message_id: ID of the message
            user_ids: List of user IDs to add
        """
        for user_id in user_ids:
            message_user = MessageUser(
                message_id=message_id,
                user_id=user_id
            )
            self.db.add(message_user)

    def get_message_by_uuid(self, message_uuid: str) -> Optional[Message]:
        """
        Get message by UUID.
        
        Args:
            message_uuid: UUID of the message
            
        Returns:
            Optional[Message]: Message object if found, None otherwise
        """
        return self.db.query(Message).options(
            joinedload(Message.sender),
            joinedload(Message.output_query_usages)
        ).filter(Message.uuid == message_uuid).first()

    def get_message_by_id(self, message_id: int) -> Optional[Message]:
        """
        Get message by ID.
        
        Args:
            message_id: ID of the message
            
        Returns:
            Optional[Message]: Message object if found, None otherwise
        """
        return self.db.query(Message).options(
            joinedload(Message.sender),
            joinedload(Message.output_query_usages)
        ).filter(Message.id == message_id).first()

    def get_messages_by_parent_id(self, parent_message_id: int) -> List[Message]:
        """
        Get all messages that have the specified parent message ID.
        
        Args:
            parent_message_id: ID of the parent message
            
        Returns:
            List[Message]: List of child messages
        """
        return self.db.query(Message).filter(Message.parent_message_id == parent_message_id).all()

    def get_messages_for_conversation(self, conversation_id: int, user_id: int, page: int = 1, per_page: int = 20, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Get messages for a specific conversation with pagination and ordering.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user requesting messages
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Order by field with optional '-' prefix for descending
            
        Returns:
            Dict containing messages data with pagination info
        """
        offset = (page - 1) * per_page
        
        messages_query = self.db.query(Message).join(
            MessageUser,
            Message.id == MessageUser.message_id
        ).outerjoin(
            QueryUsage,
            Message.id == QueryUsage.output_message_id
        ).options(
            joinedload(Message.sender),
            joinedload(Message.output_query_usages)
        ).filter(
            and_(
                Message.conversation_id == conversation_id,
                MessageUser.user_id == user_id
            )
        ).order_by(self._parse_order_by(order_by))
        
        total = messages_query.count()
        messages = messages_query.offset(offset).limit(per_page).all()
        
        total_pages = (total + per_page - 1) // per_page
        
        return {
            "messages": messages,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }

    def check_user_is_sender(self, message_id: int, user_id: int) -> bool:
        """
        Check if user is the sender of a message.
        
        Args:
            message_id: ID of the message
            user_id: ID of the user
            
        Returns:
            bool: True if user is sender, False otherwise
        """
        message = self.db.query(Message).filter(Message.id == message_id).first()
        return message and message.sender_id == user_id

    def update_message_content(self, message_id: int, new_content: str) -> bool:
        """
        Update message content.
        
        Args:
            message_id: ID of the message
            new_content: New content for the message
            
        Returns:
            bool: True if update successful, False otherwise
        """
        message = self.db.query(Message).filter(Message.id == message_id).first()
        if message:
            message.content = new_content.strip()
            return True
        return False

    def delete_message(self, message_id: int) -> bool:
        """
        Delete a message.
        
        Args:
            message_id: ID of the message to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        message = self.db.query(Message).filter(Message.id == message_id).first()
        if message:
            self.db.delete(message)
            return True
        return False 