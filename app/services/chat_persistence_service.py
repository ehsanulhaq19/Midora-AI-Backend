# app/services/chat_persistence_service.py
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from app.models.chat_session import ChatSession, ChatMessage, MessageRole
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime


class ChatPersistenceService:
    def __init__(self, db: Session):
        self.db = db

    def create_session(self, user_id: str, model_name: str = None, title: str = None) -> ChatSession:
        """Create a new chat session"""
        session = ChatSession(
            user_id=user_id,
            model_name=model_name,
            title=title or "New Chat"
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def save_message(self, session_id: str, role: str, content: str) -> ChatMessage:
        """Save a single message to a session"""
        # Get current message count for ordering
        message_count = self.db.query(func.count(ChatMessage.id)).filter(
            ChatMessage.session_id == session_id
        ).scalar()

        message = ChatMessage(
            session_id=session_id,
            role=MessageRole(role),
            content=content,
            message_order=message_count + 1
        )

        self.db.add(message)

        # Update session's updated_at timestamp
        session = self.db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if session:
            session.updated_at = datetime.utcnow()

            # Auto-generate title from first user message
            if not session.title or session.title == "New Chat":
                if role == "user" and message_count == 0:
                    # Use first 50 characters of first message as title
                    session.title = content[:50] + "..." if len(content) > 50 else content

        self.db.commit()
        self.db.refresh(message)
        return message

    def save_messages_batch(self, session_id: str, messages: List[Dict[str, str]]) -> List[ChatMessage]:
        """Save multiple messages at once"""
        saved_messages = []

        # Get current message count
        current_count = self.db.query(func.count(ChatMessage.id)).filter(
            ChatMessage.session_id == session_id
        ).scalar()

        for i, msg in enumerate(messages):
            message = ChatMessage(
                session_id=session_id,
                role=MessageRole(msg["role"]),
                content=msg["content"],
                message_order=current_count + i + 1
            )
            self.db.add(message)
            saved_messages.append(message)

        # Update session timestamp and title
        session = self.db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if session:
            session.updated_at = datetime.utcnow()

            # Auto-generate title from first user message if needed
            if not session.title or session.title == "New Chat":
                first_user_msg = next((msg for msg in messages if msg["role"] == "user"), None)
                if first_user_msg:
                    content = first_user_msg["content"]
                    session.title = content[:50] + "..." if len(content) > 50 else content

        self.db.commit()
        return saved_messages

    def get_user_sessions(self, user_id: str, limit: int = 50, offset: int = 0) -> List[ChatSession]:
        """Get all chat sessions for a user"""
        return self.db.query(ChatSession).filter(
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False
        ).order_by(desc(ChatSession.updated_at)).limit(limit).offset(offset).all()

    def get_session_with_messages(self, session_id: str, user_id: str) -> Optional[ChatSession]:
        """Get a session with all its messages"""
        session = self.db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False
        ).first()

        if session:
            # Messages are loaded via relationship, ordered by message_order
            session.messages = sorted(session.messages, key=lambda x: x.message_order)

        return session

    def get_session_messages(self, session_id: str, user_id: str) -> List[ChatMessage]:
        """Get all messages for a session"""
        session = self.db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False
        ).first()

        if not session:
            return []

        return self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).order_by(ChatMessage.message_order).all()

    def update_session(self, session_id: str, user_id: str, title: str = None, model_name: str = None) -> Optional[
        ChatSession]:
        """Update session details"""
        session = self.db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False
        ).first()

        if session:
            if title is not None:
                session.title = title
            if model_name is not None:
                session.model_name = model_name
            session.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(session)

        return session

    def delete_session(self, session_id: str, user_id: str) -> bool:
        """Soft delete a session"""
        session = self.db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id
        ).first()

        if session:
            session.is_deleted = True
            session.updated_at = datetime.utcnow()
            self.db.commit()
            return True
        return False

    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user's chat statistics"""
        total_sessions = self.db.query(func.count(ChatSession.id)).filter(
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False
        ).scalar()

        total_messages = self.db.query(func.count(ChatMessage.id)).join(ChatSession).filter(
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False
        ).scalar()

        # Most used model
        favorite_model = self.db.query(
            ChatSession.model_name,
            func.count(ChatSession.model_name).label('count')
        ).filter(
            ChatSession.user_id == user_id,
            ChatSession.is_deleted == False,
            ChatSession.model_name.isnot(None)
        ).group_by(ChatSession.model_name).order_by(desc('count')).first()

        return {
            "total_sessions": total_sessions or 0,
            "total_messages": total_messages or 0,
            "favorite_model": favorite_model[0] if favorite_model else "Claude Sonnet 4"
        }