from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, Tuple, List
import logging
from datetime import datetime
from collections import defaultdict
from app.repositories.query_usage_repository import QueryUsageRepository
from app.repositories.message_repository import MessageRepository
from app.repositories.ai_model_repository import AiModelRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.subscription_setting_repository import SubscriptionSettingRepository
from app.schemas.query_usage import QueryUsageCreate, QueryUsageUpdate, QueryUsageResponse, QueryUsageListItemResponse, QueryUsageListItemListResponse
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_QUERY_USAGE_NOT_FOUND, 
    ERROR_QUERY_USAGE_CREATION_FAILED,
    ERROR_QUERY_USAGE_UPDATE_FAILED,
    ERROR_QUERY_USAGE_DELETION_FAILED,
    ERROR_AI_MODEL_NOT_FOUND,
    ERROR_INVALID_INPUT
)
from app.models.query_usage import (
    STATUS_PENDING, STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED,
    MODEL_SELECTION_AUTO, MODEL_SELECTION_MANUAL
)
from app.models.subscription import SubscriptionStatus
from app.services.uuid_service import uuid_service
import tiktoken

logger = logging.getLogger(__name__)

class QueryUsageService:
    """
    Service class for query usage management business logic.
    
    This service handles all query usage-related operations including creation,
    retrieval, updates, deletion, and token calculation for AI content generation.
    """
    
    def __init__(self, db: Session):
        """
        Initialize QueryUsageService with database session and repositories.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.usage_repo = QueryUsageRepository(db)
        self.model_repo = AiModelRepository(db)
        self.subscription_repo = SubscriptionRepository(db)
        self.subscription_setting_repo = SubscriptionSettingRepository(db)

    def calculate_credits_and_cost(self, 
                                   user_id: int, 
                                   ai_model_id: Optional[int], 
                                   input_token_count: int, 
                                   output_token_count: int) -> Tuple[float, float]:
        """
        Calculate credits and cost based on user subscription, plan settings, and AI model pricing.
        
        Args:
            user_id: User ID
            ai_model_id: AI model ID
            input_token_count: Number of input tokens
            output_token_count: Number of output tokens
            
        Returns:
            Tuple containing (total_query_cost, total_query_credits_used)
        """
        try:
            if not ai_model_id:
                return (0.0, 0.0)
            
            ai_model = self.model_repo.get_model_by_id(ai_model_id)
            if not ai_model:
                return (0.0, 0.0)
            
            active_subscription = self.subscription_repo.get_active_subscription_by_user_id(user_id)
            if not active_subscription:
                return (0.0, 0.0)
            
            subscription_plan = active_subscription.plan
            if not subscription_plan:
                return (0.0, 0.0)
            
            credits_per_month = subscription_plan.credits_per_month or 0
            
            subscription_setting = self.subscription_setting_repo.get_setting_by_plan_id(subscription_plan.id)
            if not subscription_setting:
                return (0.0, 0.0)
            
            credits_limit_cost = float(subscription_setting.credits_limit_cost) if subscription_setting.credits_limit_cost else 0.0
            
            if credits_limit_cost == 0:
                return (0.0, 0.0)
            
            unit_credits_limits = credits_per_month / credits_limit_cost
            
            input_cost_per_million = float(ai_model.input_cost_per_million) if ai_model.input_cost_per_million else 0.0
            output_cost_per_million = float(ai_model.output_cost_per_million) if ai_model.output_cost_per_million else 0.0
            
            input_cost_per_token = input_cost_per_million / 1000000.0
            output_cost_per_token = output_cost_per_million / 1000000.0
            
            query_input_token_cost = input_cost_per_token * input_token_count
            query_output_token_cost = output_cost_per_token * output_token_count
            
            total_query_cost = query_input_token_cost + query_output_token_cost
            total_query_credits_used = total_query_cost * unit_credits_limits
            
            return (round(total_query_cost, 6), round(total_query_credits_used, 0))
            
        except Exception as e:
            return (0.0, 0.0)

    def _count_tokens(self, text: str, model: str = "gpt-3.5-turbo") -> int:
        """
        Count tokens in text using tiktoken.
        
        Args:
            text: Text to count tokens for
            model: Model to use for tokenization
            
        Returns:
            int: Number of tokens
        """
        try:
            encoding = tiktoken.encoding_for_model(model)
            return len(encoding.encode(text))
        except Exception:
            # Fallback to approximate token count (roughly 4 characters per token)
            return len(text) // 4

    def _calculate_costs(self, input_tokens: int, output_tokens: int, ai_model) -> Dict[str, float]:
        """
        Calculate costs and credits based on token counts and model pricing.
        
        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            ai_model: AiModel instance with pricing information
            
        Returns:
            Dict containing cost, credits, extra_cost, extra_credits, total_cost, total_credits
        """
        if not ai_model:
            return {
                "cost": 0.0,
                "credits": 0.0,
                "extra_cost": 0.0,
                "extra_credits": 0.0,
                "total_cost": 0.0,
                "total_credits": 0.0
            }
        
        try:
            input_cost_per_million = float(ai_model.input_cost_per_million) if ai_model.input_cost_per_million else 0.0
            output_cost_per_million = float(ai_model.output_cost_per_million) if ai_model.output_cost_per_million else 0.0
            
            cost = (input_tokens / 1_000_000.0) * input_cost_per_million + (output_tokens / 1_000_000.0) * output_cost_per_million
            credits = cost
            extra_cost = 0.0
            extra_credits = 0.0
            total_cost = cost + extra_cost
            total_credits = credits + extra_credits
            
            return {
                "cost": round(cost, 6),
                "credits": round(credits, 6),
                "extra_cost": round(extra_cost, 6),
                "extra_credits": round(extra_credits, 6),
                "total_cost": round(total_cost, 6),
                "total_credits": round(total_credits, 6)
            }
        except (ValueError, TypeError) as e:
            return {
                "cost": 0.0,
                "credits": 0.0,
                "extra_cost": 0.0,
                "extra_credits": 0.0,
                "total_cost": 0.0,
                "total_credits": 0.0
            }

    def create_query_usage_record(self, 
                                user_id: int,
                                input_content: str,
                                output_content: str,
                                selected_model_uuid: Optional[str],
                                selected_model: str,
                                selected_provider: str,
                                query_category: str,
                                model_selection_type: int = MODEL_SELECTION_AUTO,
                                input_message_uuid: Optional[str] = None,
                                output_message_uuid: Optional[str] = None,
                                status: int = STATUS_PENDING,
                                additional_input_tokens: int = 0,
                                additional_output_tokens: int = 0) -> Dict[str, Any]:
        """
        Create a query usage record with token calculation and cost computation.
        
        Args:
            user_id: User ID
            input_content: Input query content
            output_content: Output AI response content
            selected_model_uuid: Encoded UUID of selected AI model
            selected_model: Selected AI model name (for backward compatibility)
            selected_provider: Selected AI provider
            query_category: Query category
            model_selection_type: Model selection type (auto/manual)
            input_message_uuid: Input message UUID
            output_message_uuid: Output message UUID
            status: Query usage status
            additional_input_tokens: Additional input tokens from categorization/other services
            additional_output_tokens: Additional output tokens from categorization/other services
            
        Returns:
            Dict containing success status and usage data or error information
        """
        try:
            ai_model = None
            ai_model_id = None
            if selected_model_uuid:
                try:
                    decoded_model_uuid = uuid_service.decode_uuid(selected_model_uuid)
                    ai_model = self.model_repo.get_model_by_uuid(decoded_model_uuid)
                    if ai_model:
                        ai_model_id = ai_model.id
                except ValueError:
                    pass
            
            model_name_for_tokenization = selected_model or (ai_model.api_model_name if ai_model else "gpt-3.5-turbo")
            
            # Count tokens from content
            base_input_tokens = self._count_tokens(input_content, model_name_for_tokenization)
            base_output_tokens = self._count_tokens(output_content, model_name_for_tokenization)
            
            # Store extra tokens separately
            extra_input_tokens = additional_input_tokens
            extra_output_tokens = additional_output_tokens
            
            # Calculate costs and credits for base tokens
            base_cost, base_credits = self.calculate_credits_and_cost(
                user_id, ai_model_id, base_input_tokens, base_output_tokens
            )
            
            # Calculate costs and credits for extra tokens (only if not zero)
            extra_cost = 0.0
            extra_credits = 0.0
            if extra_input_tokens > 0 or extra_output_tokens > 0:
                extra_cost, extra_credits = self.calculate_credits_and_cost(
                    user_id, ai_model_id, extra_input_tokens, extra_output_tokens
                )
            
            # Calculate total cost and credits
            total_cost = base_cost + extra_cost
            total_credits = base_credits + extra_credits
            
            message_repo = MessageRepository(self.db)
            input_message = message_repo.get_message_by_uuid(input_message_uuid) if input_message_uuid else None
            output_message = message_repo.get_message_by_uuid(output_message_uuid) if output_message_uuid else None
            
            active_subscription = self.subscription_repo.get_active_subscription_by_user_id(user_id)
            subscription_id = active_subscription.id if active_subscription else None
            
            # Create usage data
            usage_data = QueryUsageCreate(
                user_id=user_id,
                subscription_id=subscription_id,
                input_message_id=input_message.id if input_message else None,
                output_message_id=output_message.id if output_message else None,
                input_tokens_count=base_input_tokens,
                output_tokens_count=base_output_tokens,
                extra_input_tokens_count=extra_input_tokens,
                extra_output_tokens_count=extra_output_tokens,
                status=status,
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=model_selection_type,
                ai_model_id=ai_model_id,
                cost=base_cost,
                credits=base_credits,
                extra_cost=extra_cost,
                extra_credits=extra_credits,
                total_cost=total_cost,
                total_credits=total_credits
            )
            
            # Create record
            query_usage = self.usage_repo.create_query_usage(usage_data)
            return {
                "success": True,
                "data": QueryUsageResponse(**query_usage.to_dict()),
                "message": f"Query usage record created for user {user_id}",
                "token_info": {
                    "input_tokens": base_input_tokens + extra_input_tokens,
                    "output_tokens": base_output_tokens + extra_output_tokens,
                    "base_input_tokens": base_input_tokens,
                    "base_output_tokens": base_output_tokens,
                    "extra_input_tokens": extra_input_tokens,
                    "extra_output_tokens": extra_output_tokens,
                    "total_tokens": base_input_tokens + base_output_tokens + extra_input_tokens + extra_output_tokens
                },
                "cost_info": {
                    "cost": base_cost,
                    "credits": base_credits,
                    "extra_cost": extra_cost,
                    "extra_credits": extra_credits,
                    "total_cost": total_cost,
                    "total_credits": total_credits
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_USAGE_CREATION_FAILED,
                f"Failed to create query usage record: {str(e)}",
                error_id="QUERY_USAGE_001"
            )

    def get_query_usage_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a specific query usage record by UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and usage data or error information
        """
        try:
            query_usage = self.usage_repo.get_query_usage_by_uuid(encoded_uuid)
            if not query_usage:
                return create_error_response(ERROR_QUERY_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "data": QueryUsageResponse(**query_usage.to_dict()),
                "message": "Query usage retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve query usage: {str(e)}"
            )

    def get_query_usages_by_user(self, encoded_user_uuid: str, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """
        Get query usages for a specific user with pagination.
        
        Args:
            encoded_user_uuid: Encoded user UUID
            page: Page number (1-based)
            limit: Number of records per page
            
        Returns:
            Dict containing success status and paginated usage data or error information
        """
        try:
            skip = (page - 1) * limit
            
            # Get query usages
            query_usages = self.usage_repo.get_query_usages_by_user_encoded_uuid(
                encoded_user_uuid, skip, limit
            )
            
            # Get total count
            total = self.usage_repo.get_total_query_usages_by_user_encoded_uuid(encoded_user_uuid)
            
            # Calculate pagination info
            total_pages = (total + limit - 1) // limit if total > 0 else 0
            
            # Format response data
            usage_data = [QueryUsageResponse(**usage.to_dict()) for usage in query_usages]
            
            return {
                "success": True,
                "data": usage_data,
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": total_pages,
                "message": f"Retrieved {len(usage_data)} query usage records for user"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve query usages: {str(e)}"
            )

    def update_query_usage(self, usage_id: int, update_data: QueryUsageUpdate) -> Dict[str, Any]:
        """
        Update an existing query usage record.
        
        Args:
            usage_id: Query usage ID
            update_data: Update data
            
        Returns:
            Dict containing success status and updated usage data or error information
        """
        try:
            query_usage = self.usage_repo.update_query_usage(usage_id, update_data)
            if not query_usage:
                return create_error_response(ERROR_QUERY_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "data": QueryUsageResponse(**query_usage.to_dict()),
                "message": "Query usage updated successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_USAGE_UPDATE_FAILED,
                f"Failed to update query usage: {str(e)}"
            )

    def delete_query_usage(self, usage_id: int) -> Dict[str, Any]:
        """
        Delete a query usage record.
        
        Args:
            usage_id: Query usage ID
            
        Returns:
            Dict containing success status or error information
        """
        try:
            success = self.usage_repo.delete_query_usage(usage_id)
            if not success:
                return create_error_response(ERROR_QUERY_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "message": "Query usage deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_QUERY_USAGE_DELETION_FAILED,
                f"Failed to delete query usage: {str(e)}"
            )

    def get_query_usage_statistics(self, encoded_user_uuid: str) -> Dict[str, Any]:
        """
        Get query usage statistics for a user.
        
        Args:
            encoded_user_uuid: Encoded user UUID
            
        Returns:
            Dict containing usage statistics
        """
        try:
            # Get all query usages for the user
            query_usages = self.usage_repo.get_query_usages_by_user_encoded_uuid(
                encoded_user_uuid, skip=0, limit=1000
            )
            
            if not query_usages:
                return {
                    "success": True,
                    "data": {
                        "total_queries": 0,
                        "successful_queries": 0,
                        "failed_queries": 0,
                        "declined_queries": 0,
                        "total_input_tokens": 0,
                        "total_output_tokens": 0,
                        "total_cost": 0.0,
                        "total_credits": 0.0,
                        "average_tokens_per_query": 0.0
                    },
                    "message": "No query usage records found for user"
                }
            
            # Calculate statistics
            total_queries = len(query_usages)
            successful_queries = len([q for q in query_usages if q.status == STATUS_SUCCESS])
            failed_queries = len([q for q in query_usages if q.status == STATUS_FAILURE])
            declined_queries = len([q for q in query_usages if q.status == STATUS_DECLINED])
            
            total_input_tokens = sum(
                q.input_tokens_count + (q.extra_input_tokens_count or 0) for q in query_usages
            )
            total_output_tokens = sum(
                q.output_tokens_count + (q.extra_output_tokens_count or 0) for q in query_usages
            )
            total_cost = sum(float(q.total_cost) if q.total_cost else 0.0 for q in query_usages)
            total_credits = sum(float(q.total_credits) if q.total_credits else 0.0 for q in query_usages)
            
            average_tokens_per_query = (total_input_tokens + total_output_tokens) / total_queries if total_queries > 0 else 0
            
            return {
                "success": True,
                "data": {
                    "total_queries": total_queries,
                    "successful_queries": successful_queries,
                    "failed_queries": failed_queries,
                    "declined_queries": declined_queries,
                    "total_input_tokens": total_input_tokens,
                    "total_output_tokens": total_output_tokens,
                    "total_cost": round(total_cost, 6),
                    "total_credits": round(total_credits, 6),
                    "average_tokens_per_query": round(average_tokens_per_query, 2)
                },
                "message": f"Retrieved statistics for {total_queries} query usage records"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve query usage statistics: {str(e)}"
            )

    def update_query_usage_with_local_llm_tokens(
        self,
        input_message_id: int,
        local_llm_input_content: str,
        local_llm_output_content: str
    ) -> Dict[str, Any]:
        """
        Update query usage record with extra tokens from local LLM content.
        This function calculates tokens for local LLM input and output, adds them to existing
        extra tokens, calculates costs and credits, and updates the query usage record.
        
        Args:
            input_message_id: Input message ID to find the query usage record
            local_llm_input_content: Local LLM input content (prompt)
            local_llm_output_content: Local LLM output content (response)
            
        Returns:
            Dict containing success status and updated usage data or error information
        """
        try:
            # Find query usage by input_message_id
            query_usage = self.usage_repo.get_query_usage_by_message_ids(
                input_message_id=input_message_id
            )
            
            if not query_usage:
                logger.warning(f"Query usage not found for input_message_id: {input_message_id}")
                return create_error_response(
                    ERROR_QUERY_USAGE_NOT_FOUND,
                    f"Query usage not found for input_message_id: {input_message_id}",
                    error_id="QUERY_USAGE_UPDATE_LOCAL_LLM_001"
                )
            
            # Get GPT-3.5 Turbo model for cost calculation
            gpt_model = self.model_repo.get_model_by_api_name("gpt-3.5-turbo")
            if not gpt_model:
                logger.warning("GPT-3.5 Turbo model not found, skipping cost calculation")
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    "GPT-3.5 Turbo model not found for cost calculation",
                    error_id="QUERY_USAGE_UPDATE_LOCAL_LLM_002"
                )
            
            # Calculate tokens for local LLM input and output
            model_name_for_tokenization = gpt_model.api_model_name
            new_extra_input_tokens = self._count_tokens(local_llm_input_content, model_name_for_tokenization)
            new_extra_output_tokens = self._count_tokens(local_llm_output_content, model_name_for_tokenization)
            
            # Get existing extra tokens (if any)
            existing_extra_input_tokens = query_usage.extra_input_tokens_count or 0
            existing_extra_output_tokens = query_usage.extra_output_tokens_count or 0
            
            # Add new tokens to existing ones
            total_extra_input_tokens = existing_extra_input_tokens + new_extra_input_tokens
            total_extra_output_tokens = existing_extra_output_tokens + new_extra_output_tokens
            
            # Calculate costs and credits for the new extra tokens only
            new_extra_cost, new_extra_credits = self.calculate_credits_and_cost(
                user_id=query_usage.user_id,
                ai_model_id=gpt_model.id,
                input_token_count=new_extra_input_tokens,
                output_token_count=new_extra_output_tokens
            )
            
            # Get existing extra costs and credits (if any)
            existing_extra_cost = float(query_usage.extra_cost) if query_usage.extra_cost else 0.0
            existing_extra_credits = float(query_usage.extra_credits) if query_usage.extra_credits else 0.0
            
            # Add new costs and credits to existing ones
            total_extra_cost = existing_extra_cost + new_extra_cost
            total_extra_credits = existing_extra_credits + new_extra_credits
            
            # Get existing base cost and credits
            existing_cost = float(query_usage.cost) if query_usage.cost else 0.0
            existing_credits = float(query_usage.credits) if query_usage.credits else 0.0
            
            # Calculate new total cost and credits
            total_cost = existing_cost + total_extra_cost
            total_credits = existing_credits + total_extra_credits
            
            # Update query usage record
            from app.schemas.query_usage import QueryUsageUpdate
            update_data = QueryUsageUpdate(
                extra_input_tokens_count=total_extra_input_tokens,
                extra_output_tokens_count=total_extra_output_tokens,
                extra_cost=round(total_extra_cost, 6),
                extra_credits=round(total_extra_credits, 6),
                total_cost=round(total_cost, 6),
                total_credits=round(total_credits, 6)
            )
            
            updated_query_usage = self.usage_repo.update_query_usage(query_usage.id, update_data)
            
            if not updated_query_usage:
                return create_error_response(
                    ERROR_QUERY_USAGE_UPDATE_FAILED,
                    "Failed to update query usage with local LLM tokens",
                    error_id="QUERY_USAGE_UPDATE_LOCAL_LLM_003"
                )
                
            if not updated_query_usage.ai_model_id:
                updated_query_usage.ai_model_id = gpt_model.id
                self.usage_repo.update_query_usage(query_usage.id, update_data)
            
            return {
                "success": True,
                "data": QueryUsageResponse(**updated_query_usage.to_dict()),
                "message": "Query usage updated with local LLM tokens successfully",
                "token_info": {
                    "new_extra_input_tokens": new_extra_input_tokens,
                    "new_extra_output_tokens": new_extra_output_tokens,
                    "total_extra_input_tokens": total_extra_input_tokens,
                    "total_extra_output_tokens": total_extra_output_tokens,
                    "new_extra_cost": new_extra_cost,
                    "new_extra_credits": new_extra_credits,
                    "total_extra_cost": total_extra_cost,
                    "total_extra_credits": total_extra_credits,
                    "total_cost": total_cost,
                    "total_credits": total_credits
                }
            }
            
        except Exception as e:
            logger.error(f"Error updating query usage with local LLM tokens: {str(e)}")
            return create_error_response(
                ERROR_QUERY_USAGE_UPDATE_FAILED,
                f"Failed to update query usage with local LLM tokens: {str(e)}",
                error_id="QUERY_USAGE_UPDATE_LOCAL_LLM_004"
            )

    def get_query_usage_analytics(
        self, 
        encoded_user_uuid: str, 
        start_time: datetime, 
        end_time: datetime
    ) -> Dict[str, Any]:
        """
        Get query usage analytics for a user within a date range.
        
        Returns:
            - Total credits used
            - Total queries made
            - Daily credits consumption list
            - Model usage distribution list
        
        Args:
            encoded_user_uuid: Encoded user UUID
            start_time: Start datetime (inclusive)
            end_time: End datetime (inclusive)
            
        Returns:
            Dict containing success status and analytics data or error information
        """
        try:
            if start_time >= end_time:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Start time must be before end time",
                    error_id="QUERY_USAGE_ANALYTICS_001"
                )
            
            query_usages = self.usage_repo.get_query_usages_by_user_encoded_uuid_and_date_range(
                encoded_user_uuid, start_time, end_time
            )
            
            if not query_usages:
                return {
                    "success": True,
                    "data": {
                        "total_credits_used": 0.0,
                        "total_queries": 0,
                        "daily_credits_usage": [],
                        "model_usage": []
                    },
                    "message": "No query usage records found for the specified date range"
                }
            
            total_credits_used = 0.0
            total_queries = len(query_usages)
            daily_credits = defaultdict(float)
            model_usage_count = defaultdict(float)
            
            for usage in query_usages:
                credits = float(usage.total_credits) if usage.total_credits else 0.0
                total_credits_used += credits
                
                date_key = usage.created_at.date().isoformat()
                daily_credits[date_key] += credits
                
                model_name = "Midora AI"
                if usage.model_selection_type == MODEL_SELECTION_MANUAL and usage.ai_model_id:
                    ai_model = self.model_repo.get_model_by_id(usage.ai_model_id)
                    if ai_model:
                        model_name = ai_model.model_name
                
                model_usage_count[model_name] += credits
            
            daily_credits_list = [
                {
                    "date": date,
                    "credits_used": round(credits, 2)
                }
                for date, credits in sorted(daily_credits.items())
            ]
            
            total_model_credits = sum(model_usage_count.values())
            model_usage_list = [
                {
                    "model_name": model_name,
                    "percentage_used": round((credits / total_model_credits * 100) if total_model_credits > 0 else 0, 3)
                }
                for model_name, credits in sorted(
                    model_usage_count.items(), 
                    key=lambda x: x[1], 
                    reverse=True
                )
            ]
            
            return {
                "success": True,
                "data": {
                    "total_credits_used": round(total_credits_used, 2),
                    "total_queries": total_queries,
                    "daily_credits_usage": daily_credits_list,
                    "model_usage": model_usage_list
                },
                "message": f"Retrieved analytics for {total_queries} queries"
            }
            
        except Exception as e:
            logger.error(f"Error retrieving query usage analytics: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve query usage analytics: {str(e)}",
                error_id="QUERY_USAGE_ANALYTICS_002"
            )

    def get_query_usage_list(
        self,
        encoded_user_uuid: str,
        start_time: datetime,
        end_time: datetime
    ) -> Dict[str, Any]:
        """
        Get query usage list for a user within a date range.
        
        Returns list of query usage records with:
        - created_at
        - model_name (or 'Midora AI' for auto selection)
        - total_credits
        - total_cost
        - subscription_plan_name
        
        Args:
            encoded_user_uuid: Encoded user UUID
            start_time: Start datetime (inclusive)
            end_time: End datetime (inclusive)
            
        Returns:
            Dict containing success status and list of query usage records or error information
        """
        try:
            if start_time >= end_time:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Start time must be before end time",
                    error_id="QUERY_USAGE_LIST_001"
                )
            
            query_usages = self.usage_repo.get_query_usages_by_user_encoded_uuid_and_date_range_with_relationships(
                encoded_user_uuid, start_time, end_time
            )
            
            result_list = []
            for usage in query_usages:
                model_name = "Midora AI"
                if usage.model_selection_type == MODEL_SELECTION_MANUAL and usage.ai_model:
                    model_name = usage.ai_model.model_name
                
                subscription_plan_name = None
                if usage.subscription and usage.subscription.plan:
                    subscription_plan_name = usage.subscription.plan.name
                
                result_list.append(
                    QueryUsageListItemResponse(
                        created_at=usage.created_at,
                        model_name=model_name,
                        total_credits=float(usage.total_credits) if usage.total_credits else 0.0,
                        total_cost=float(usage.total_cost) if usage.total_cost else 0.0,
                        subscription_plan_name=subscription_plan_name
                    )
                )
            
            return {
                "success": True,
                "data": result_list,
                "message": f"Retrieved {len(result_list)} query usage records"
            }
            
        except Exception as e:
            logger.error(f"Error retrieving query usage list: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve query usage list: {str(e)}",
                error_id="QUERY_USAGE_LIST_002"
            )
