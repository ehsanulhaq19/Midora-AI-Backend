import logging
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any, AsyncGenerator
from app.services.ai_models_database_service import AiModelsDatabaseService
from app.services.openai_service import OpenAIService
from app.services.gemini_service import GeminiService
from app.services.claude_service import ClaudeService
from app.services.deepseek_service import DeepSeekService
from app.services.uuid_service import UUIDService
from app.services.query_categorization_service import QueryCategorizationService
from app.constants.error_types import (
    ERROR_INTERNAL_SERVER_ERROR, 
    ERROR_AI_MODEL_NOT_FOUND,
    ERROR_UNETHICAL_CONTENT
)
from app.utils.response_handler import create_error_response

logger = logging.getLogger(__name__)

class AIRoutingService:
    """
    AI Routing Service for routing queries to appropriate AI providers.
    Uses database service to get model and provider information.
    """

    def __init__(self, db_session: Session):
        """
        Initialize AI Routing Service with database session.
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db_session = db_session
        self.ai_models_service = AiModelsDatabaseService(db_session)
        self.uuid_service = UUIDService()
        self.query_categorization_service = QueryCategorizationService(db_session)

    def _get_provider_for_category(self, category: str) -> Optional[str]:
        """
        Get the appropriate provider for a given category
        
        Args:
            category: Query category
            
        Returns:
            Provider name or None for unethical queries
        """
        category_mapping = self.ai_models_service.get_category_provider_mapping()
        return category_mapping.get(category)
    
    def _get_max_tokens_for_provider(self, provider: str, model_name: str = None) -> int:
        """
        Get the maximum tokens for a provider and model from database
        
        Args:
            provider: AI provider name
            model_name: Model name (optional)
            
        Returns:
            Maximum tokens for the provider/model combination
        """
        if model_name:
            return self.ai_models_service.get_max_tokens_for_model(model_name, provider)
        return self.ai_models_service.get_default_max_tokens_for_provider(provider)

    def _get_default_model_name(self, provider: str) -> Optional[str]:
        """
        Get the default model name for a provider
        
        Args:
            provider: Provider name
            
        Returns:
            Default model name or None if not found
        """
        default_model = self.ai_models_service.get_default_model_for_provider(provider)
        return default_model.model_name if default_model else None

    def _get_provider_system_prompt(self, provider_name: str) -> Optional[str]:
        """
        Get the system prompt from the AI service provider
        
        Args:
            provider_name: Provider name
            
        Returns:
            System prompt from provider or None
        """
        provider = self.ai_models_service.get_provider_by_name(provider_name)
        return provider.system_prompt if provider else None

    async def _generate_with_provider(self, provider: str, query: str, max_tokens: int = None, model_name: str = None, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate content with the specified provider
        
        Args:
            provider: AI provider name
            query: User query
            max_tokens: Maximum tokens for response
            model_name: Specific model to use
            
        Returns:
            Response from the AI provider
        """
        try:
            # Get default model if not specified
            if not model_name:
                model_name = self._get_default_model_name(provider)
                if not model_name:
                    logger.error(f"No default model found for provider: {provider}")
                    return create_error_response(
                        ERROR_INTERNAL_SERVER_ERROR,
                        f"No default model configured for provider: {provider}"
                    )
            
            # Get max tokens if not specified
            if not max_tokens:
                max_tokens = self._get_max_tokens_for_provider(provider, model_name)
            
            # Route to appropriate service
            if provider == "OpenAI":
                service = OpenAIService(self.db_session)
                return service.generate_content(query, max_tokens=max_tokens, model_name=model_name, system_prompt=system_prompt)
            elif provider == "Gemini":
                service = GeminiService(self.db_session)
                return service.generate_content(query, max_tokens=max_tokens, model_name=model_name, system_prompt=system_prompt)
            elif provider == "Claude":
                service = ClaudeService(self.db_session)
                return service.generate_content(query, max_tokens=max_tokens, model_name=model_name, system_prompt=system_prompt)
            elif provider == "DeepSeek":
                service = DeepSeekService(self.db_session)
                return service.generate_content(query, max_tokens=max_tokens, model_name=model_name, system_prompt=system_prompt)
            else:
                logger.error(f"Unknown provider: {provider}")
                return create_error_response(
                    ERROR_INTERNAL_SERVER_ERROR,
                    f"Unknown AI provider: {provider}"
                )
                
        except Exception as e:
            logger.error(f"Error generating content with provider {provider}: {str(e)}")
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to generate content: {str(e)}"
            )

    async def try_generate_with_model(self, model_info: Dict[str, Any], user_query: str, max_output_tokens: int = None, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Try to generate content with a specific model.
        
        Args:
            model_info: Dict containing model and provider information
            user_query: User query
            max_output_tokens: Maximum tokens for response
            
        Returns:
            Dict with success status and stream generator or error
        """
        try:
            provider_name = model_info.get("provider_name")
            model_name = model_info.get("model_name")
            
            if not provider_name or not model_name:
                return {
                    "success": False,
                    "error": "Missing provider or model information"
                }
            
            stream_generator = self._generate_stream_with_provider(
                provider=provider_name,
                query=user_query,
                max_tokens=max_output_tokens,
                model_name=model_name,
                system_prompt=system_prompt
            )
            
            from app.services.uuid_service import uuid_service
            model_uuid = None
            if "model_uuid" in model_info:
                model_uuid = model_info.get("model_uuid")
            elif "model_id" in model_info:
                model = self.ai_models_service.model_repo.get_model_by_id(model_info.get("model_id"))
                if model and model.uuid:
                    model_uuid = uuid_service.encode_uuid(model.uuid)
            
            return {
                "success": True,
                "stream": stream_generator,
                "provider_name": provider_name,
                "model_name": model_info.get("model_name"),
                "model_uuid": model_uuid
            }
            
        except Exception as e:
            logger.error(f"Error trying to generate with model: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    def _get_model_by_uuid(self, model_uuid: str) -> Dict[str, Any]:
        """
        Get AI model by encoded UUID
        
        Args:
            model_uuid: Encoded UUID of the AI model
            
        Returns:
            Dict containing model information or error
        """
        try:
            # Decode the UUID
            decoded_uuid = self.uuid_service.decode_uuid(model_uuid)
            
            # Get model from database
            model = self.ai_models_service.model_repo.get_model_by_uuid(decoded_uuid)
            
            if not model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    f"AI model with UUID {model_uuid} not found"
                )
            
            # Get service provider information
            provider = self.ai_models_service.get_provider_by_name(model.provider)
            
            if not provider:
                return create_error_response(
                    ERROR_INTERNAL_SERVER_ERROR,
                    f"Service provider {model.provider} not found"
                )
            
            return {
                "success": True,
                "model": model,
                "provider": provider
            }
            
        except ValueError as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Invalid model UUID format: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Error getting model by UUID: {str(e)}")
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to retrieve model: {str(e)}"
            )

    async def generate_content(self, user_query: str, ai_model_uuid: str = None, max_output_tokens: int = None) -> Dict[str, Any]:
        """
        Generate content with two flows:
        1. If ai_model_uuid is provided, use that specific model
        2. If not provided, categorize query and select appropriate model
        
        Args:
            user_query: User query
            ai_model_uuid: Optional encoded UUID of specific AI model to use
            max_output_tokens: Maximum tokens for response (optional)
            
        Returns:
            Generated content or error response
        """
        try:
            # Always categorize query first for ethical filtering
            categorization_result = await self._categorize_query_with_deepseek(user_query)
            category = categorization_result.get("category", "general")
            is_unethical = categorization_result.get("is_unethical", False)
            
            # Check for unethical content
            if is_unethical:
                return {
                    "error": "I cannot assist with this request as it may involve harmful, illegal, or unethical content.",
                    "is_unethical": True
                }
            
            # Flow 1: Use specific model if UUID is provided
            if ai_model_uuid:
                model_result = self._get_model_by_uuid(ai_model_uuid)
                if not model_result.get("success"):
                    return model_result
                
                model = model_result["model"]
                provider = model_result["provider"]
                
                # Generate content with specific model
                result = await self._generate_with_provider(
                    provider=provider.name,
                    query=user_query,
                    max_tokens=max_output_tokens,
                    model_name=model.model_name
                )
                
                if result.get("error"):
                    return result
                
                # Add metadata
                result.update({
                    "query_category": category,
                    "selected_provider": provider.name,
                    "selected_model": model.model_name,
                    "model_used": model.model_name
                })
                
                return result
            
            # Flow 2: Auto-select model based on category
            provider = self._get_provider_for_category(category)
            if not provider:
                logger.error(f"No provider configured for category: {category}")
                return create_error_response(
                    ERROR_INTERNAL_SERVER_ERROR,
                    f"No AI provider configured for category: {category}"
                )
            
            # Get default model for the provider
            default_model = self._get_default_model_name(provider)
            if not default_model:
                logger.error(f"No default model found for provider: {provider}")
                return create_error_response(
                    ERROR_INTERNAL_SERVER_ERROR,
                    f"No default model configured for provider: {provider}"
                )
            
            # Generate content with auto-selected model
            result = await self._generate_with_provider(
                provider=provider,
                query=user_query,
                max_tokens=max_output_tokens,
                model_name=default_model
            )
            
            if result.get("error"):
                return result
            
            # Add metadata
            result.update({
                "query_category": category,
                "selected_provider": provider,
                "selected_model": default_model,
                "model_used": default_model
            })
            
            return result
            
        except Exception as e:
            logger.error(f"Error in generate_content: {str(e)}")
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to generate content: {str(e)}"
            )

    async def generate_content_stream(self, user_query: str, ai_model_uuid: str = None, max_output_tokens: int = None, system_prompt: Optional[str] = None, categorization_result: Optional[Dict[str, Any]] = None, user_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate streaming content with model selection.
        
        Flow:
        1. If ai_model_uuid is provided, use that specific model (manual mode, auto_mode=False)
        2. If not provided, check for model_name in categorization_result (auto mode, auto_mode=True)
           a. If model_name is provided, use that model
           b. If not provided, return low_rank_direct_answer with ai_message
        
        Args:
            user_query: User query
            ai_model_uuid: Optional encoded UUID of specific AI model to use
            max_output_tokens: Maximum tokens for response (optional)
            system_prompt: Optional system prompt
            categorization_result: Optional categorization result containing model_name
            user_data: Optional user data for context
            
        Returns:
            Dict containing stream generator and metadata or direct response
        """
        try:
            from app.services.uuid_service import uuid_service
            
            if ai_model_uuid:
                model_result = self._get_model_by_uuid(ai_model_uuid)
                if not model_result.get("success"):
                    return model_result
                
                model = model_result["model"]
                provider = model_result["provider"]
                
                category = categorization_result.get("query_category", "general") if categorization_result else "general"
                
                stream_generator = self._generate_stream_with_provider(
                    provider=provider.name,
                    query=user_query,
                    max_tokens=max_output_tokens,
                    model_name=model.model_name,
                    system_prompt=system_prompt,
                    user_data=user_data,
                    auto_mode=False
                )
                
                return {
                    "success": True,
                    "stream": stream_generator,
                    "query_category": category,
                    "selected_provider": provider.name,
                    "selected_model": model.model_name,
                    "selected_model_uuid": uuid_service.encode_uuid(model.uuid) if model.uuid else None,
                    "model_used": model.model_name,
                    "rank": categorization_result.get("rank", 0) if categorization_result else 0
                }
            
            if not categorization_result:
                openai_info = self.query_categorization_service.get_default_openai_model()
                return {
                    "success": True,
                    "type": "low_rank_direct_answer",
                    "content": "I apologize, but I'm unable to process your request. Please try again.",
                    "query_category": "general",
                    "selected_provider": openai_info.get("provider_name", "OpenAI"),
                    "selected_model": openai_info.get("model_name", "GPT-3.5 Turbo"),
                    "rank": 0
                }
            
            model_name = categorization_result.get("model_name")
            query_category = categorization_result.get("query_category", "general")
            rank = categorization_result.get("rank", 0)
            ai_message = categorization_result.get("ai_message", "")
            output_file_format = categorization_result.get("output_file_format")
            
            if model_name:
                from app.repositories.ai_model_repository import AiModelRepository
                model_repo = AiModelRepository(self.db_session)
                model = model_repo.get_model_by_name(model_name)
                if model and model.is_active:
                    provider_name = model.provider
                    stream_generator = self._generate_stream_with_provider(
                        provider=provider_name,
                        query=user_query,
                        max_tokens=max_output_tokens,
                        model_name=model.model_name,
                        system_prompt=system_prompt,
                        user_data=user_data,
                        auto_mode=True
                    )
                    
                    return {
                        "success": True,
                        "stream": stream_generator,
                        "query_category": query_category,
                        "selected_provider": provider_name,
                        "selected_model": model.model_name,
                        "selected_model_uuid": uuid_service.encode_uuid(model.uuid) if model.uuid else None,
                        "model_used": model.model_name,
                        "rank": rank,
                        "output_file_format": output_file_format
                    }
            
            openai_info = self.query_categorization_service.get_default_openai_model()
            return {
                "success": True,
                "type": "low_rank_direct_answer",
                "content": ai_message,
                "query_category": query_category,
                "selected_provider": openai_info.get("provider_name", "OpenAI"),
                "selected_model": openai_info.get("model_name", "GPT-3.5 Turbo"),
                "model_used": openai_info.get("model_name", "GPT-3.5 Turbo"),
                "rank": rank,
                "input_tokens": categorization_result.get("input_tokens", 0),
                "output_tokens": categorization_result.get("output_tokens", 0),
                "output_file_format": output_file_format
            }
            
        except Exception as e:
            logger.error(f"Error in generate_content_stream: {str(e)}")
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to generate streaming content: {str(e)}"
            )

    async def _generate_stream_with_provider(self, provider: str, query: str, max_tokens: int = None, model_name: str = None, system_prompt: Optional[str] = None, user_data: Optional[Dict[str, Any]] = None, auto_mode: bool = False) -> AsyncGenerator[str, None]:
        """
        Generate streaming content with the specified provider
        
        Args:
            provider: AI provider name
            query: User query
            max_tokens: Maximum tokens for response
            model_name: Specific model to use
            system_prompt: Optional system prompt
            user_data: Optional user data for context
            auto_mode: Whether running in auto mode (for prompt formatting)
            
        Yields:
            Streaming content chunks
        """
        try:
            if not max_tokens:
                max_tokens = self._get_max_tokens_for_provider(provider, model_name)
            
            provider_system_prompt = self._get_provider_system_prompt(provider)
            combined_system_prompt = system_prompt
            if provider_system_prompt:
                combined_system_prompt = f"{provider_system_prompt.strip()}\n\n{system_prompt}" if system_prompt else provider_system_prompt
            
            if provider == "OpenAI":
                service = OpenAIService(self.db_session)
                result = await service.generate_content_stream(query, max_tokens=max_tokens, model_name=model_name, system_prompt=combined_system_prompt, user_data=user_data, auto_mode=auto_mode)
                if result.get("error"):
                    error_msg = result["error"] if isinstance(result["error"], str) else str(result["error"])
                    yield error_msg
                else:
                    stream = result.get("stream")
                    if stream:
                        async for chunk in stream:
                            yield chunk
            elif provider == "Gemini":
                service = GeminiService(self.db_session)
                result = await service.generate_content_stream(query, max_tokens=max_tokens, model_name=model_name, system_prompt=combined_system_prompt, user_data=user_data, auto_mode=auto_mode)
                if result.get("error"):
                    error_msg = result["error"] if isinstance(result["error"], str) else str(result["error"])
                    yield error_msg
                else:
                    stream = result.get("stream")
                    if stream:
                        async for chunk in stream:
                            yield chunk
            elif provider == "Claude":
                service = ClaudeService(self.db_session)
                result = await service.generate_content_stream(query, max_tokens=max_tokens, model_name=model_name, system_prompt=combined_system_prompt, user_data=user_data, auto_mode=auto_mode)
                if result.get("error"):
                    error_msg = result["error"] if isinstance(result["error"], str) else str(result["error"])
                    yield error_msg
                else:
                    stream = result.get("stream")
                    if stream:
                        async for chunk in stream:
                            yield chunk
            elif provider == "DeepSeek":
                service = DeepSeekService(self.db_session)
                result = await service.generate_content_stream(query, max_tokens=max_tokens, model_name=model_name, system_prompt=combined_system_prompt, user_data=user_data, auto_mode=auto_mode)
                if result.get("error"):
                    error_msg = result["error"] if isinstance(result["error"], str) else str(result["error"])
                    yield error_msg
                else:
                    stream = result.get("stream")
                    if stream:
                        async for chunk in stream:
                            yield chunk
            else:
                logger.error(f"Unknown provider: {provider}")
                error_response = create_error_response(
                    ERROR_INTERNAL_SERVER_ERROR,
                    f"Unknown AI provider: {provider}"
                )
                yield str(error_response)
                
        except Exception as e:
            logger.error(f"Error generating streaming content with provider {provider}: {str(e)}")
            error_response = create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to generate streaming content: {str(e)}"
            )
            yield str(error_response)