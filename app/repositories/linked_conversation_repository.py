from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.linked_conversation import LinkedConversation
from app.models.conversation import Conversation
from app.utils.response_handler import create_error_response
from app.constants.error_types import ERROR_DATABASE_QUERY_FAILED

class LinkedConversationRepository:
    """
    Repository for linked conversation database operations.
    """
    def __init__(self, db: Session):
        """
        Initialize repository with db session.
        """
        self.db = db

    def create_link(self, conversation_id: int, linked_conversation_id: int) -> Dict[str, Any]:
        """
        Create a bidirectional link entry between two conversations.
        If a link already exists (in either direction and not deleted), return it.
        """
        try:
            # check existing non-deleted link
            existing = self.db.query(LinkedConversation).filter(
                ((LinkedConversation.conversation_id == conversation_id) & (LinkedConversation.linked_conversation_id == linked_conversation_id)) |
                ((LinkedConversation.conversation_id == linked_conversation_id) & (LinkedConversation.linked_conversation_id == conversation_id))
            ).filter(LinkedConversation.deleted_at.is_(None)).first()

            if existing:
                return {"success": True, "data": existing.to_dict()}

            link = LinkedConversation(
                conversation_id=conversation_id,
                linked_conversation_id=linked_conversation_id
            )
            self.db.add(link)
            self.db.flush()
            return {"success": True, "data": link.to_dict()}
        except Exception as e:
            self.db.rollback()
            return create_error_response(ERROR_DATABASE_QUERY_FAILED, f"Failed to create link: {str(e)}")

    def soft_delete_link(self, conversation_id: int, linked_conversation_id: int) -> Dict[str, Any]:
        """
        Soft delete a link between two conversations (either direction).
        """
        try:
            link = self.db.query(LinkedConversation).filter(
                ((LinkedConversation.conversation_id == conversation_id) & (LinkedConversation.linked_conversation_id == linked_conversation_id)) |
                ((LinkedConversation.conversation_id == linked_conversation_id) & (LinkedConversation.linked_conversation_id == conversation_id))
            ).filter(LinkedConversation.deleted_at.is_(None)).first()

            if not link:
                return {"success": False, "error_message": "Link not found"}

            link.deleted_at = datetime.now(timezone.utc)
            return {"success": True, "data": link.to_dict()}
        except Exception as e:
            self.db.rollback()
            return create_error_response(ERROR_DATABASE_QUERY_FAILED, f"Failed to delete link: {str(e)}")

    def get_linked_conversation_uuids(self, conversation_id: int) -> List[str]:
        """
        Return a list of UUIDs of conversations linked to the given conversation_id (non-deleted).
        """
        try:
            links = self.db.query(LinkedConversation).filter(
                ((LinkedConversation.conversation_id == conversation_id) | (LinkedConversation.linked_conversation_id == conversation_id)),
                LinkedConversation.deleted_at.is_(None)
            ).all()

            result_uuids: List[str] = []
            for link in links:
                other_id = link.linked_conversation_id if link.conversation_id == conversation_id else link.conversation_id
                conv = self.db.query(Conversation).filter(Conversation.id == other_id, Conversation.deleted_at.is_(None)).first()
                if conv:
                    result_uuids.append(conv.uuid)

            return result_uuids
        except Exception:
            return []


