"""
AI Status Message Service
Provides random status messages for streaming AI responses
"""

import random
from typing import Optional, Dict, Any
from app.constants.model_constants import AI_STATUS_MESSAGE_TYPES


class AIStatusMessageService:
    """
    Service for handling AI status messages during streaming responses.
    Provides random message selection from predefined categories.
    """

    @staticmethod
    def get_random_message(category: str) -> Optional[str]:
        """
        Get a random message from a specific category.
        
        Args:
            category: Message category (analyzing, model_selection, generating, progress)
            
        Returns:
            Random message from the category or None if category not found
        """
        if category not in AI_STATUS_MESSAGE_TYPES:
            return None
        
        messages = AI_STATUS_MESSAGE_TYPES[category]
        return random.choice(messages) if messages else None

    @staticmethod
    def get_analyzing_message() -> str:
        """
        Get a random message for query analysis step.
        
        Returns:
            Random analyzing message
        """
        return AIStatusMessageService.get_random_message("analyzing") or "analyzing_query"

    @staticmethod
    def get_model_selection_message() -> str:
        """
        Get a random message for model selection step.
        
        Returns:
            Random model selection message
        """
        return AIStatusMessageService.get_random_message("model_selection") or "picking_best_model"

    @staticmethod
    def get_generating_message() -> str:
        """
        Get a random message for content generation step.
        
        Returns:
            Random generating message
        """
        return AIStatusMessageService.get_random_message("generating") or "generating_reply"

    @staticmethod
    def get_progress_message() -> str:
        """
        Get a random message for progress indication.
        
        Returns:
            Random progress message
        """
        return AIStatusMessageService.get_random_message("progress") or "working_on_it"

    @staticmethod
    def create_stream_message(message_type: str, conversation_uuid: str, additional_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a formatted stream message for SSE response.
        
        Args:
            message_type: Type of status message
            conversation_uuid: UUID of the conversation
            additional_data: Optional additional data to include
            
        Returns:
            Formatted message dict for streaming
        """
        message = {
            "type": "meta_data",
            "message_type": message_type,
            "conversation_uuid": conversation_uuid
        }
        
        if additional_data:
            message.update(additional_data)
        
        return message

    @staticmethod
    def create_analyzing_stream_message(conversation_uuid: str) -> Dict[str, Any]:
        """
        Create a stream message for analyzing step.
        
        Args:
            conversation_uuid: UUID of the conversation
            
        Returns:
            Formatted analyzing stream message
        """
        message_type = AIStatusMessageService.get_analyzing_message()
        return AIStatusMessageService.create_stream_message(message_type, conversation_uuid)

    @staticmethod
    def create_model_selection_stream_message(conversation_uuid: str) -> Dict[str, Any]:
        """
        Create a stream message for model selection step.
        
        Args:
            conversation_uuid: UUID of the conversation
            
        Returns:
            Formatted model selection stream message
        """
        message_type = AIStatusMessageService.get_model_selection_message()
        return AIStatusMessageService.create_stream_message(message_type, conversation_uuid)

    @staticmethod
    def create_generating_stream_message(conversation_uuid: str) -> Dict[str, Any]:
        """
        Create a stream message for generating step.
        
        Args:
            conversation_uuid: UUID of the conversation
            
        Returns:
            Formatted generating stream message
        """
        message_type = AIStatusMessageService.get_generating_message()
        return AIStatusMessageService.create_stream_message(message_type, conversation_uuid)

    @staticmethod
    def create_progress_stream_message(conversation_uuid: str) -> Dict[str, Any]:
        """
        Create a stream message for progress indication.
        
        Args:
            conversation_uuid: UUID of the conversation
            
        Returns:
            Formatted progress stream message
        """
        message_type = AIStatusMessageService.get_progress_message()
        return AIStatusMessageService.create_stream_message(message_type, conversation_uuid)

