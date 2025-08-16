"""
Error Handler Utilities
Provides utility functions for consistent error handling using error types constants
"""

from typing import Optional, Dict, Any
from app.constants.error_types import (
    ERROR_STATUS_CODES, 
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_UNAUTHENTICATED,
    ERROR_UNAUTHORIZED,
    ERROR_USER_NOT_FOUND,
    ERROR_INVALID_INPUT,
    ERROR_NOT_VERIFIED_USER
)
from app.constants.error_messages import ERROR_MESSAGES
import uuid


def create_error_response(
    error_type: str,
    custom_message: Optional[str] = None,
    additional_data: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None,
    request_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create a standardized error response using error types
    
    Args:
        error_type: Error type constant from error_types.py
        custom_message: Optional custom message to override default
        additional_data: Optional additional data to include in response
        error_id: Optional error ID for tracking
        request_data: Optional request context data for logging
        
    Returns:
        Dict containing standardized error response
    """
    status_code = ERROR_STATUS_CODES.get(error_type, 500)
    message = custom_message or ERROR_MESSAGES.get(error_type, "An error occurred")
    final_error_id = error_id or str(uuid.uuid4())
    
    response = {
        "success": False,
        "error": {
            "type": error_type,
            "message": message,
            "status_code": status_code,
            "error_id": final_error_id
        }
    }
    
    if additional_data:
        response["error"]["details"] = additional_data
    
    return response


def handle_authentication_error(
    error_type: str = ERROR_UNAUTHENTICATED,
    custom_message: Optional[str] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle authentication-related errors
    
    Args:
        error_type: Authentication error type (default: UNAUTHENTICATED)
        custom_message: Optional custom message
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    return create_error_response(error_type, custom_message, error_id=error_id)


def handle_validation_error(
    error_type: str = ERROR_INVALID_INPUT,
    custom_message: Optional[str] = None,
    field_errors: Optional[Dict[str, str]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle validation-related errors
    
    Args:
        error_type: Validation error type (default: INVALID_INPUT)
        custom_message: Optional custom message
        field_errors: Optional field-specific validation errors
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"field_errors": field_errors} if field_errors else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_not_found_error(
    error_type: str = ERROR_USER_NOT_FOUND,
    custom_message: Optional[str] = None,
    resource_type: Optional[str] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle not found errors
    
    Args:
        error_type: Not found error type (default: USER_NOT_FOUND)
        custom_message: Optional custom message
        resource_type: Type of resource that was not found
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"resource_type": resource_type} if resource_type else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_business_logic_error(
    error_type: str,
    custom_message: Optional[str] = None,
    business_context: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle business logic errors
    
    Args:
        error_type: Business logic error type
        custom_message: Optional custom message
        business_context: Optional business context information
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"business_context": business_context} if business_context else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_system_error(
    error_type: str = ERROR_INTERNAL_SERVER_ERROR,
    custom_message: Optional[str] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle system/infrastructure errors
    
    Args:
        error_type: System error type (default: INTERNAL_SERVER_ERROR)
        custom_message: Optional custom message
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    return create_error_response(error_type, custom_message, error_id=error_id)


def handle_verification_error(
    error_type: str = ERROR_NOT_VERIFIED_USER,
    custom_message: Optional[str] = None,
    verification_context: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle user verification errors
    
    Args:
        error_type: Verification error type (default: NOT_VERIFIED_USER)
        custom_message: Optional custom message
        verification_context: Optional verification context
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"verification_context": verification_context} if verification_context else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_quota_error(
    error_type: str,
    custom_message: Optional[str] = None,
    quota_info: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle quota/limit exceeded errors
    
    Args:
        error_type: Quota error type
        custom_message: Optional custom message
        quota_info: Optional quota information
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"quota_info": quota_info} if quota_info else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_ai_service_error(
    error_type: str,
    custom_message: Optional[str] = None,
    provider_info: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle AI service errors
    
    Args:
        error_type: AI service error type
        custom_message: Optional custom message
        provider_info: Optional AI provider information
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"provider_info": provider_info} if provider_info else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_email_service_error(
    error_type: str,
    custom_message: Optional[str] = None,
    email_context: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle email service errors
    
    Args:
        error_type: Email service error type
        custom_message: Optional custom message
        email_context: Optional email context information
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"email_context": email_context} if email_context else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_database_error(
    error_type: str,
    custom_message: Optional[str] = None,
    operation_context: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle database errors
    
    Args:
        error_type: Database error type
        custom_message: Optional custom message
        operation_context: Optional database operation context
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"operation_context": operation_context} if operation_context else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_file_error(
    error_type: str,
    custom_message: Optional[str] = None,
    file_info: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle file-related errors
    
    Args:
        error_type: File error type
        custom_message: Optional custom message
        file_info: Optional file information
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"file_info": file_info} if file_info else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_subscription_error(
    error_type: str,
    custom_message: Optional[str] = None,
    subscription_info: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle subscription/billing errors
    
    Args:
        error_type: Subscription error type
        custom_message: Optional custom message
        subscription_info: Optional subscription information
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"subscription_info": subscription_info} if subscription_info else None
    return create_error_response(error_type, custom_message, additional_data, error_id)


def handle_permission_error(
    error_type: str = ERROR_UNAUTHORIZED,
    custom_message: Optional[str] = None,
    permission_context: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Handle permission/authorization errors
    
    Args:
        error_type: Permission error type (default: UNAUTHORIZED)
        custom_message: Optional custom message
        permission_context: Optional permission context
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    additional_data = {"permission_context": permission_context} if permission_context else None
    return create_error_response(error_type, custom_message, additional_data, error_id) 