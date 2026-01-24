from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, desc, asc
from app.models.message import Message
from app.models.message_file import MessageFile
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
        Create a new message with automatic content splitting.
        
        If the content exceeds 20000 characters, it will be split:
        - First 20000 characters stored in 'content' field
        - Remaining characters stored in 'content_2' field
        
        Args:
            content: Content of the message
            sender_id: ID of the user sending the message
            conversation_id: ID of the conversation
            parent_message_id: ID of the parent message (optional)
            
        Returns:
            Message: Created message object
        """
        content_stripped = content.strip()
        content_part_1 = content_stripped[:20000]
        content_part_2 = content_stripped[20000:] if len(content_stripped) > 20000 else None
        
        message = Message(
            content=content_part_1,
            content_2=content_part_2,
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
            joinedload(Message.output_query_usages),
            joinedload(Message.message_files).joinedload(MessageFile.file),
            joinedload(Message.message_files).joinedload(MessageFile.file)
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
            joinedload(Message.output_query_usages),
            joinedload(Message.message_files).joinedload(MessageFile.file),
            joinedload(Message.message_files).joinedload(MessageFile.file)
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
            joinedload(Message.output_query_usages),
            joinedload(Message.message_files).joinedload(MessageFile.file)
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

    def get_grouped_messages_for_conversation(self, conversation_id: int, user_id: int, page: int = 1, per_page: int = 20, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Get grouped messages for a specific conversation with pagination and ordering.
        Messages are grouped by parent_message_id, treating each group as a single pagination item.
        
        The messages are ordered in a conversation flow:
        - Parent messages appear first, followed immediately by their child messages
        - Within each group, messages are ordered chronologically (ascending)
        - If order_by is descending (e.g., "-created_at"), the entire conversation flow is reversed
        - Message type is "multi_message" only if there are multiple child messages with the same parent
        - Single child messages are treated as "single_message" type
        - This creates a natural conversation thread appearance
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user requesting messages (kept for compatibility but not used in filtering)
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Order by field with optional '-' prefix for descending
            
        Returns:
            Dict containing grouped messages data with pagination info
        """
        # First, get all messages for the conversation to group them
        all_messages_query = self.db.query(Message).outerjoin(
            QueryUsage,
            Message.id == QueryUsage.output_message_id
        ).options(
            joinedload(Message.sender),
            joinedload(Message.output_query_usages),
            joinedload(Message.message_files).joinedload(MessageFile.file)
        ).filter(
            Message.conversation_id == conversation_id
        ).order_by(self._parse_order_by(order_by))
        
        all_messages = all_messages_query.all()
        
        # Create a dictionary to map message IDs to message objects for quick lookup
        messages_by_id = {msg.id: msg for msg in all_messages}
        
        # Separate parent and child messages
        parent_messages = []
        child_messages_by_parent = {}
        for message in all_messages:
            if message.parent_message_id is None:
                # This is a parent message (no parent)
                parent_messages.append(message)
            else:
                # This is a child message
                parent_id = message.parent_message_id
                if parent_id not in child_messages_by_parent:
                    child_messages_by_parent[parent_id] = []
                child_messages_by_parent[parent_id].append(message)
        
        # Sort parent messages by created_at (ascending for conversation flow)
        parent_messages.sort(key=lambda x: x.created_at)
        # Create grouped items in conversation order
        grouped_items = []
        for parent_message in parent_messages:
            # Add parent message as single_message group
            grouped_items.append({
                "type": "single_message",
                "messages": [parent_message],
                "parent_message_id": None
            })
            
            # Add child messages if they exist
            if parent_message.id in child_messages_by_parent:
                child_messages = child_messages_by_parent[parent_message.id]
                # Sort child messages by created_at (ascending for conversation flow)
                child_messages.sort(key=lambda x: x.created_at)
                
                # Determine message type based on number of child messages
                message_type = "multi_message" if len(child_messages) > 1 else "single_message"
                
                grouped_items.append({
                    "type": message_type,
                    "messages": child_messages,
                    "parent_message_id": parent_message.id
                })
        # If order_by is descending (like "-created_at"), reverse the entire list
        # to maintain conversation flow but show most recent conversations first
        if order_by.startswith('-'):
            grouped_items.reverse()
        
        # Apply pagination to grouped items
        total_groups = len(grouped_items)
        offset = (page - 1) * per_page
        paginated_groups = grouped_items[offset:offset + per_page]
        
        total_pages = (total_groups + per_page - 1) // per_page
        
        return {
            "grouped_items": paginated_groups,
            "total": total_groups,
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

    def update_message_content(self, message_id: int, new_content: str) -> Optional[Message]:
        """
        Update message content with automatic splitting if it exceeds 20000 characters.
        
        If the content exceeds 20000 characters, it will be split:
        - First 20000 characters stored in 'content' field
        - Remaining characters stored in 'content_2' field
        
        Args:
            message_id: ID of the message
            new_content: New content for the message
            
        Returns:
            Message: Updated message object if successful, None otherwise
        """
        try:
            message = self.db.query(Message).filter(Message.id == message_id).first()
            if message:
                content_stripped = new_content.strip()
                message.content = content_stripped[:20000]
                message.content_2 = content_stripped[20000:] if len(content_stripped) > 20000 else None
                self.db.flush()
                self.db.refresh(message)
            return message
        except Exception:
            self.db.rollback()
            return None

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

    def get_messages_by_conversation_uuid(self, conversation_uuid: str, limit: int = 10) -> List[Message]:
        """
        Get recent messages for a conversation by UUID with limit.
        
        Args:
            conversation_uuid: UUID of the conversation
            limit: Maximum number of messages to return
            
        Returns:
            List[Message]: List of recent messages ordered by created_at desc
        """
        from app.models.conversation import Conversation
        
        # First get the conversation by UUID
        conversation = self.db.query(Conversation).filter(Conversation.uuid == conversation_uuid).first()
        if not conversation:
            return []
        
        # Get recent messages for the conversation
        messages = (
            self.db.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .order_by(desc(Message.created_at))
            .limit(limit)
            .all()
        )
        
        return messages 