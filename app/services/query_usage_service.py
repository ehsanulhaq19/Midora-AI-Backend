from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from app.repositories.query_usage_repository import QueryUsageRepository
from app.repositories.message_repository import MessageRepository
from app.schemas.query_usage import QueryUsageCreate, QueryUsageUpdate, QueryUsageResponse
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_QUERY_USAGE_NOT_FOUND, 
    ERROR_QUERY_USAGE_CREATION_FAILED,
    ERROR_QUERY_USAGE_UPDATE_FAILED,
    ERROR_QUERY_USAGE_DELETION_FAILED
)
from app.models.query_usage import (
    STATUS_PENDING, STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED,
    MODEL_SELECTION_AUTO, MODEL_SELECTION_MANUAL
)
import tiktoken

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

    def _calculate_sm_upm_counts(self, total_tokens: int) -> Dict[str, float]:
        """
        Calculate SM and UPM counts based on token count.
        
        Logic:
        - 1 Standard Message (SM): 500 tokens
        - 1 Ultra-Premium Message (UPM): 5,000 tokens
        
        If tokens < 5000: Only SM is calculated
        If tokens >= 5000: Both SM and UPM are calculated
        
        Args:
            total_tokens: Total number of tokens
            
        Returns:
            Dict containing sm_count and upm_count
        """
        if total_tokens < 5000:
            # Only calculate SM
            sm_count = total_tokens / 500.0
            upm_count = 0.0
        else:
            # Calculate both SM and UPM
            remainder_for_sm = total_tokens % 5000
            upm_count = (total_tokens - remainder_for_sm) / 5000.0
            sm_count = remainder_for_sm / 500.0
        
        return {
            "sm_count": round(sm_count, 2),
            "upm_count": round(upm_count, 2)
        }

    def create_query_usage_record(self, 
                                user_id: str,
                                input_content: str,
                                output_content: str,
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
        Create a query usage record with token calculation.
        
        Args:
            user_uuid: User ID
            input_content: Input query content
            output_content: Output AI response content
            selected_model: Selected AI model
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
            # Count tokens
            input_tokens = self._count_tokens(input_content, selected_model) + additional_input_tokens
            output_tokens = self._count_tokens(output_content, selected_model) + additional_output_tokens
            total_tokens = input_tokens + output_tokens
            
            # Calculate SM and UPM counts
            token_counts = self._calculate_sm_upm_counts(total_tokens)
            message_repo = MessageRepository(self.db)
            print("input_message_uuid, output_message_uuid = =  = = = ", input_message_uuid, output_message_uuid)
            input_message = message_repo.get_message_by_uuid(input_message_uuid)
            output_message = message_repo.get_message_by_uuid(output_message_uuid)
            
            print("input_message, output_message = =  = = = ", input_message, output_message)
            # Create usage data
            usage_data = QueryUsageCreate(
                user_id=user_id,
                input_message_id=input_message.id,
                output_message_id=output_message.id,
                input_tokens_count=input_tokens,
                output_tokens_count=output_tokens,
                status=status,
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=model_selection_type,
                sm_count=token_counts["sm_count"],
                upm_count=token_counts["upm_count"]
            )
            
            # Create record
            query_usage = self.usage_repo.create_query_usage(usage_data)
            return {
                "success": True,
                "data": QueryUsageResponse(**query_usage.to_dict()),
                "message": f"Query usage record created for user {user_id}",
                "token_info": {
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": total_tokens,
                    "sm_count": token_counts["sm_count"],
                    "upm_count": token_counts["upm_count"]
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
                        "total_sm_count": 0.0,
                        "total_upm_count": 0.0,
                        "average_tokens_per_query": 0.0
                    },
                    "message": "No query usage records found for user"
                }
            
            # Calculate statistics
            total_queries = len(query_usages)
            successful_queries = len([q for q in query_usages if q.status == STATUS_SUCCESS])
            failed_queries = len([q for q in query_usages if q.status == STATUS_FAILURE])
            declined_queries = len([q for q in query_usages if q.status == STATUS_DECLINED])
            
            total_input_tokens = sum(q.input_tokens_count for q in query_usages)
            total_output_tokens = sum(q.output_tokens_count for q in query_usages)
            total_sm_count = sum(q.sm_count for q in query_usages)
            total_upm_count = sum(q.upm_count for q in query_usages)
            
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
                    "total_sm_count": round(total_sm_count, 2),
                    "total_upm_count": round(total_upm_count, 2),
                    "average_tokens_per_query": round(average_tokens_per_query, 2)
                },
                "message": f"Retrieved statistics for {total_queries} query usage records"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve query usage statistics: {str(e)}"
            )
