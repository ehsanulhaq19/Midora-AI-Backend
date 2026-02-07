"""
Conversation Message WebSocket Service
Handles broadcasting message events to all users in a conversation via WebSocket
"""

import logging
import asyncio
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from app.core.websocket_manager import connection_manager
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.user_repository import UserRepository
from app.constants.websocket_events import MESSAGE_CREATED, MESSAGE_UPDATED, MESSAGE_DELETED
from app.services.uuid_service import UUIDService

logger = logging.getLogger(__name__)
uuid_service = UUIDService()


class ConversationMessageWebSocketService:
    """
    Service for broadcasting message events to conversation participants via WebSocket.
    
    Sends real-time notifications using participants' encoded UUIDs for secure routing.
    """

    def __init__(self, db: Session):
        """
        Initialize the conversation message websocket service.
        
        Args:
            db: Database session
        """
        self.db = db
        self.conversation_repository = ConversationRepository(db)
        self.user_repository = UserRepository(db)

    def get_conversation_user_encoded_uuids(self, conversation_id: int) -> List[str]:
        """
        Get all encoded UUIDs of users participating in a conversation.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            List[str]: List of encoded UUIDs for conversation participants
        """
        try:
            participant_ids = self.conversation_repository.get_conversation_participants(conversation_id)
            if not participant_ids:
                return []
            
            # Get encoded UUIDs for all participants
            encoded_uuids = []
            for user_id in participant_ids:
                user = self.user_repository.get_user_by_id(user_id)
                if user:
                    encoded_uuid = uuid_service.encode_uuid(user.uuid)
                    encoded_uuids.append(encoded_uuid)
            
            return encoded_uuids
        except Exception as e:
            logger.error(f"Error getting conversation participant UUIDs: {str(e)}")
            return []

    async def broadcast_message_created(
        self,
        conversation_id: int,
        message_data: Dict[str, Any],
        exclude_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Broadcast message_created event to all conversation participants.
        
        Sends to all participants except optionally the sender using encoded UUIDs.
        
        Args:
            conversation_id: ID of the conversation
            message_data: Message data to broadcast
            exclude_user_id: Optional user ID to exclude from broadcast (sender)
            
        Returns:
            Dict with success status and broadcast statistics
        """
        try:
            participant_ids = self.conversation_repository.get_conversation_participants(conversation_id)
            
            if not participant_ids:
                logger.warning(f"No participants found for conversation {conversation_id}")
                return {
                    "success": False,
                    "error": "No participants found for conversation"
                }

            # Prepare WebSocket message
            ws_message = {
                "type": MESSAGE_CREATED,
                "data": message_data
            }

            # Broadcast to all participants except sender
            sent_count = 0
            failed_count = 0
            
            for user_id in participant_ids:
                print("--------user_id: ", user_id)
                print("--------exclude_user_id: ", exclude_user_id)
                if exclude_user_id and user_id == exclude_user_id:
                    continue
                
                try:
                    user = self.user_repository.get_user_by_id(user_id)
                    print("--------user: ", user)
                    if not user:
                        print("--------user not found")
                        failed_count += 1
                        continue
                    
                    # Send using encoded UUID
                    user_encoded_uuid = uuid_service.encode_uuid(user.uuid)
                    print("--------user_encoded_uuid: ", user_encoded_uuid)
                    sent = await connection_manager.send_to_user(ws_message, user_encoded_uuid)
                    print("--------sent: ", sent)
                    if sent:
                        print("--------sent: ", sent)
                        sent_count += 1
                    else:
                        print("--------failed to send message to user")
                        failed_count += 1
                except Exception as e:
                    logger.warning(f"Failed to send message to user {user_id}: {str(e)}")
                    print("--------failed to send message to user: ", e)
                    failed_count += 1

            logger.info(
                f"Broadcasted message_created event for conversation {conversation_id}: "
                f"{sent_count} sent, {failed_count} failed"
            )
            print("--------success: ", {
                "success": True,
                "data": {
                    "event_type": MESSAGE_CREATED,
                    "conversation_id": conversation_id,
                    "sent_count": sent_count,
                    "failed_count": failed_count,
                    "total_participants": len(participant_ids)
                }
            })
            return {
                "success": True,
                "data": {
                    "event_type": MESSAGE_CREATED,
                    "conversation_id": conversation_id,
                    "sent_count": sent_count,
                    "failed_count": failed_count,
                    "total_participants": len(participant_ids)
                }
            }
        except Exception as e:
            logger.error(f"Error broadcasting message_created event: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to broadcast message event: {str(e)}"
            }

    async def broadcast_message_updated(
        self,
        conversation_id: int,
        message_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Broadcast message_updated event to all conversation participants.
        
        Args:
            conversation_id: ID of the conversation
            message_data: Updated message data to broadcast
            
        Returns:
            Dict with success status and broadcast statistics
        """
        try:
            participant_ids = self.conversation_repository.get_conversation_participants(conversation_id)
            
            if not participant_ids:
                logger.warning(f"No participants found for conversation {conversation_id}")
                return {
                    "success": False,
                    "error": "No participants found for conversation"
                }

            # Prepare WebSocket message
            ws_message = {
                "type": MESSAGE_UPDATED,
                "data": message_data
            }

            # Broadcast to all participants
            sent_count = 0
            failed_count = 0
            
            for user_id in participant_ids:
                try:
                    user = self.user_repository.get_user_by_id(user_id)
                    if not user:
                        failed_count += 1
                        continue
                    
                    user_encoded_uuid = uuid_service.encode_uuid(user.uuid)
                    sent = await connection_manager.send_to_user(ws_message, user_encoded_uuid)
                    if sent:
                        sent_count += 1
                    else:
                        failed_count += 1
                except Exception as e:
                    logger.warning(f"Failed to send message to user {user_id}: {str(e)}")
                    failed_count += 1

            logger.info(
                f"Broadcasted message_updated event for conversation {conversation_id}: "
                f"{sent_count} sent, {failed_count} failed"
            )

            return {
                "success": True,
                "data": {
                    "event_type": MESSAGE_UPDATED,
                    "conversation_id": conversation_id,
                    "sent_count": sent_count,
                    "failed_count": failed_count,
                    "total_participants": len(participant_ids)
                }
            }
        except Exception as e:
            logger.error(f"Error broadcasting message_updated event: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to broadcast message update event: {str(e)}"
            }

    async def broadcast_message_deleted(
        self,
        conversation_id: int,
        message_uuid: str,
        message_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Broadcast message_deleted event to all conversation participants.
        
        Args:
            conversation_id: ID of the conversation
            message_uuid: UUID of the deleted message (encoded)
            message_id: Optional ID of the deleted message
            
        Returns:
            Dict with success status and broadcast statistics
        """
        try:
            participant_ids = self.conversation_repository.get_conversation_participants(conversation_id)
            
            if not participant_ids:
                logger.warning(f"No participants found for conversation {conversation_id}")
                return {
                    "success": False,
                    "error": "No participants found for conversation"
                }

            # Prepare WebSocket message
            ws_message = {
                "type": MESSAGE_DELETED,
                "data": {
                    "message_uuid": message_uuid,
                    "message_id": message_id,
                    "conversation_id": conversation_id
                }
            }

            # Broadcast to all participants
            sent_count = 0
            failed_count = 0
            
            for user_id in participant_ids:
                try:
                    user = self.user_repository.get_user_by_id(user_id)
                    if not user:
                        failed_count += 1
                        continue
                    
                    user_encoded_uuid = uuid_service.encode_uuid(user.uuid)
                    sent = await connection_manager.send_to_user(ws_message, user_encoded_uuid)
                    if sent:
                        sent_count += 1
                    else:
                        failed_count += 1
                except Exception as e:
                    logger.warning(f"Failed to send message to user {user_id}: {str(e)}")
                    failed_count += 1

            logger.info(
                f"Broadcasted message_deleted event for conversation {conversation_id}: "
                f"{sent_count} sent, {failed_count} failed"
            )

            return {
                "success": True,
                "data": {
                    "event_type": MESSAGE_DELETED,
                    "conversation_id": conversation_id,
                    "sent_count": sent_count,
                    "failed_count": failed_count,
                    "total_participants": len(participant_ids)
                }
            }
        except Exception as e:
            logger.error(f"Error broadcasting message_deleted event: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to broadcast message delete event: {str(e)}"
            }

    async def broadcast_message_created_async(
        self,
        conversation_id: int,
        message_data: Dict[str, Any],
        exclude_user_id: Optional[int] = None
    ) -> None:
        """
        Asynchronously broadcast message_created event without blocking main flow.
        
        Runs the broadcast operation in the background using asyncio.create_task.
        Errors are logged but do not affect the main operation.
        
        Args:
            conversation_id: ID of the conversation
            message_data: Message data to broadcast
            exclude_user_id: Optional user ID to exclude from broadcast
            
        Returns:
            None (async fire-and-forget operation)
        """
        try:
            asyncio.create_task(
                self.broadcast_message_created(conversation_id, message_data, exclude_user_id)
            )
        except Exception as e:
            logger.error(f"Error scheduling async message broadcast: {str(e)}")

