"""
Unified Response Handler Utilities
Provides all utility functions for creating consistent API responses and error handling
"""

from typing import Any, Optional, Dict, List, Union
from fastapi import HTTPException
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
import json
from datetime import datetime


# ============================================================================
# CORE RESPONSE FUNCTIONS
# ============================================================================

def create_success_response(data: Any) -> Dict[str, Any]:
    """
    Create a standardized success response.
    
    Args:
        data: The data to include in the response
        
    Returns:
        Dict containing standardized success response
    """
    return {
        "success": True,
        "data": data
    }


def create_error_response(
    error_type: str,
    custom_message: Optional[str] = None,
    additional_data: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a standardized error response.
    
    Args:
        error_type: Error type constant from error_types.py
        custom_message: Optional custom message to override default
        additional_data: Optional additional data to include in response
        error_id: Optional error ID for tracking
        
    Returns:
        Dict containing standardized error response
    """
    message = custom_message or ERROR_MESSAGES.get(error_type, "An error occurred")
    final_error_id = error_id or str(uuid.uuid4())
    
    response = {
        "success": False,
        "error_type": error_type,
        "error_message": message,
        "error_id": final_error_id
    }
    
    if additional_data:
        response["details"] = additional_data
    
    return response


def create_paginated_success_response(
    items: List[Any],
    total: int,
    page: int,
    per_page: int
) -> Dict[str, Any]:
    """
    Create a standardized paginated success response.
    
    Args:
        items: List of items for the current page
        total: Total number of items
        page: Current page number
        per_page: Number of items per page
        
    Returns:
        Dict containing standardized paginated success response
    """
    total_pages = (total + per_page - 1) // per_page  # Ceiling division
    
    paginated_data = {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages
    }
    
    return {
        "success": True,
        "data": paginated_data
    }


def create_message_response(message: str) -> Dict[str, Any]:
    """
    Create a standardized message response for operations that don't return data.
    
    Args:
        message: The message to include in the response
        
    Returns:
        Dict containing standardized message response
    """
    return {
        "success": True,
        "data": {
            "message": message
        }
    }


# ============================================================================
# HTTP EXCEPTION HANDLING
# ============================================================================

def raise_http_exception(
    error_type: str,
    custom_message: Optional[str] = None,
    additional_data: Optional[Dict[str, Any]] = None,
    error_id: Optional[str] = None
) -> None:
    """
    Raise an HTTPException with standardized error response.
    
    Args:
        error_type: Error type constant from error_types.py
        custom_message: Optional custom message to override default
        additional_data: Optional additional data to include in response
        error_id: Optional error ID for tracking
        
    Raises:
        HTTPException: With standardized error response
    """
    status_code = ERROR_STATUS_CODES.get(error_type, 500)
    error_response = create_error_response(
        error_type=error_type,
        custom_message=custom_message,
        additional_data=additional_data,
        error_id=error_id
    )
    
    raise HTTPException(
        status_code=status_code,
        detail=error_response
    )


# ============================================================================
# SERVICE RESPONSE HANDLING
# ============================================================================

def handle_service_response(service_result: Union[Dict[str, Any], Any]) -> Any:
    """
    Handle service response and either return data or raise HTTPException.
    
    Args:
        service_result: Result from service layer (can be dict or Pydantic model)
        
    Returns:
        The data from successful service response
        
    Raises:
        HTTPException: If service result indicates failure
    """
    # Check if this is an error response (new format)
    if isinstance(service_result, dict) and "success" in service_result and not service_result["success"]:
        error_type = service_result.get("error_type", "ERROR_INTERNAL_SERVER_ERROR")
        custom_message = service_result.get("error_message")
        additional_data = service_result.get("details")
        error_id = service_result.get("error_id")
        
        raise_http_exception(
            error_type=error_type,
            custom_message=custom_message,
            additional_data=additional_data,
            error_id=error_id
        )
    
    # If it's a dictionary, return the data or the whole result
    if isinstance(service_result, dict):
        return service_result.get("data", service_result)
    
    # If it's a Pydantic model or other object, return it directly
    return service_result


# ============================================================================
# WRAPPER FUNCTIONS
# ============================================================================

def wrap_success_response(data: Any) -> Dict[str, Any]:
    """
    Wrap data in standardized success response format.
    
    Args:
        data: The data to wrap
        
    Returns:
        Dict containing standardized success response
    """
    return create_success_response(data)


# ============================================================================
# JSON SERIALIZATION UTILITIES
# ============================================================================

def make_json_serializable(obj: Any) -> Any:
    """
    Convert objects to JSON-serializable format, handling datetime objects.
    
    Args:
        obj: Object to convert to JSON-serializable format
        
    Returns:
        JSON-serializable version of the object
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: make_json_serializable(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [make_json_serializable(item) for item in obj]
    elif hasattr(obj, 'isoformat'):  # Handle other datetime-like objects
        return obj.isoformat()
    else:
        return obj


def wrap_paginated_response(
    items: List[Any],
    total: int,
    page: int,
    per_page: int
) -> Dict[str, Any]:
    """
    Wrap paginated data in standardized success response format.
    
    Args:
        items: List of items for the current page
        total: Total number of items
        page: Current page number
        per_page: Number of items per page
        
    Returns:
        Dict containing standardized paginated success response
    """
    return create_paginated_success_response(items, total, page, per_page)




# ============================================================================
# SPECIALIZED ERROR HANDLING FUNCTIONS
# ============================================================================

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


# ============================================================================
# EXPORT ALL FUNCTIONS
# ============================================================================

__all__ = [
    # Core response functions
    'create_success_response',
    'create_error_response',
    'create_paginated_success_response',
    'create_message_response',
    
    # HTTP exception handling
    'raise_http_exception',
    
    # Service response handling
    'handle_service_response',
    
    # Wrapper functions
    'wrap_success_response',
    'wrap_paginated_response',
    
    # Specialized error handling
    'handle_authentication_error',
    'handle_validation_error',
    'handle_not_found_error',
    'handle_business_logic_error',
    'handle_system_error',
    'handle_verification_error',
    'handle_quota_error',
    'handle_ai_service_error',
    'handle_email_service_error',
    'handle_database_error',
    'handle_file_error',
    'handle_subscription_error',
    'handle_permission_error'
]