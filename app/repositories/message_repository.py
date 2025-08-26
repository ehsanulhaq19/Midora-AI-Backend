from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.message import Message
from app.models.message_user import MessageUser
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

    def create_message(self, content: str, sender_id: int, conversation_id: int) -> Message:
        """
        Create a new message.
        
        Args:
            content: Content of the message
            sender_id: ID of the user sending the message
            conversation_id: ID of the conversation
            
        Returns:
            Message: Created message object
        """
        message = Message(
            content=content.strip(),
            sender_id=sender_id,
            conversation_id=conversation_id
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
        return self.db.query(Message).filter(Message.uuid == message_uuid).first()

    def get_messages_for_conversation(self, conversation_id: int, user_id: int, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """
        Get messages for a specific conversation with pagination.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user requesting messages
            page: Page number for pagination
            per_page: Number of items per page
            
        Returns:
            Dict containing messages data with pagination info
        """
        offset = (page - 1) * per_page
        
        messages_query = self.db.query(Message).join(
            MessageUser,
            Message.id == MessageUser.message_id
        ).filter(
            and_(
                Message.conversation_id == conversation_id,
                MessageUser.user_id == user_id
            )
        ).order_by(Message.created_at.desc())
        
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