"""
Test Unified Response Handler
Tests to validate that the unified response_handler.py works correctly
"""

import pytest
from fastapi import HTTPException
from app.utils.response_handler import (
    # Core response functions
    create_success_response,
    create_error_response,
    create_paginated_success_response,
    create_message_response,
    
    # HTTP exception handling
    raise_http_exception,
    
    # Service response handling
    handle_service_response,
    
    # Wrapper functions
    wrap_success_response,
    wrap_paginated_response,
    
    # Legacy compatibility
    create_legacy_error_response,
    
    # Specialized error handling
    handle_authentication_error,
    handle_validation_error,
    handle_not_found_error,
    handle_business_logic_error,
    handle_system_error,
    handle_verification_error,
    handle_quota_error,
    handle_ai_service_error,
    handle_email_service_error,
    handle_database_error,
    handle_file_error,
    handle_subscription_error,
    handle_permission_error
)


def test_core_response_functions():
    """Test core response functions work correctly"""
    # Test success response
    data = {"id": 1, "name": "test"}
    response = create_success_response(data)
    
    assert response["success"] is True
    assert response["data"] == data
    
    # Test error response (new format)
    response = create_error_response(
        error_type="ERROR_TEST",
        custom_message="Test error",
        additional_data={"field": "value"},
        error_id="TEST_001"
    )
    
    assert response["success"] is False
    assert response["error_type"] == "ERROR_TEST"
    assert response["error_message"] == "Test error"
    assert response["error_id"] == "TEST_001"
    assert response["details"]["field"] == "value"
    
    # Test error response (legacy format)
    response = create_error_response(
        error_type="ERROR_TEST",
        custom_message="Test error",
        additional_data={"field": "value"},
        error_id="TEST_001",
        use_legacy_format=True
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_TEST"
    assert response["error"]["message"] == "Test error"
    assert response["error"]["error_id"] == "TEST_001"
    assert response["error"]["details"]["field"] == "value"


def test_paginated_response():
    """Test paginated response works correctly"""
    items = [{"id": 1}, {"id": 2}]
    response = create_paginated_success_response(
        items=items,
        total=100,
        page=1,
        per_page=20
    )
    
    assert response["success"] is True
    assert response["data"]["items"] == items
    assert response["data"]["total"] == 100
    assert response["data"]["page"] == 1
    assert response["data"]["per_page"] == 20
    assert response["data"]["total_pages"] == 5


def test_message_response():
    """Test message response works correctly"""
    response = create_message_response("Test message")
    
    assert response["success"] is True
    assert response["data"]["message"] == "Test message"


def test_raise_http_exception():
    """Test raise_http_exception works correctly"""
    with pytest.raises(HTTPException) as exc_info:
        raise_http_exception(
            error_type="ERROR_TEST",
            custom_message="Test error"
        )
    
    exception = exc_info.value
    assert exception.status_code == 500  # Default status code
    assert exception.detail["success"] is False
    assert exception.detail["error_type"] == "ERROR_TEST"
    assert exception.detail["error_message"] == "Test error"


def test_handle_service_response():
    """Test handle_service_response works correctly"""
    # Test successful service response
    service_result = {
        "success": True,
        "data": {"id": 1, "name": "test"}
    }
    
    result = handle_service_response(service_result)
    assert result == {"id": 1, "name": "test"}
    
    # Test failed service response
    service_result = {
        "success": False,
        "error": {
            "type": "ERROR_TEST",
            "message": "Test error",
            "details": {"field": "value"},
            "error_id": "TEST_001"
        }
    }
    
    with pytest.raises(HTTPException) as exc_info:
        handle_service_response(service_result)
    
    exception = exc_info.value
    assert exception.detail["error_type"] == "ERROR_TEST"


def test_wrapper_functions():
    """Test wrapper functions work correctly"""
    # Test wrap_success_response
    data = {"id": 1, "name": "test"}
    response = wrap_success_response(data)
    
    assert response["success"] is True
    assert response["data"] == data
    
    # Test wrap_paginated_response
    items = [{"id": 1}, {"id": 2}]
    response = wrap_paginated_response(
        items=items,
        total=100,
        page=1,
        per_page=20
    )
    
    assert response["success"] is True
    assert response["data"]["items"] == items


def test_legacy_compatibility():
    """Test legacy compatibility functions work correctly"""
    response = create_legacy_error_response(
        error_type="ERROR_TEST",
        custom_message="Test error",
        additional_data={"field": "value"},
        error_id="TEST_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_TEST"
    assert response["error"]["message"] == "Test error"
    assert response["error"]["error_id"] == "TEST_001"
    assert response["error"]["details"]["field"] == "value"


def test_specialized_error_handling():
    """Test specialized error handling functions work correctly"""
    # Test authentication error
    response = handle_authentication_error(
        custom_message="Auth failed",
        error_id="AUTH_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_UNAUTHENTICATED"
    assert response["error"]["message"] == "Auth failed"
    assert response["error"]["error_id"] == "AUTH_001"
    
    # Test validation error
    response = handle_validation_error(
        field_errors={"email": "Invalid email"},
        error_id="VALID_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_INVALID_INPUT"
    assert response["error"]["details"]["field_errors"]["email"] == "Invalid email"
    
    # Test not found error
    response = handle_not_found_error(
        resource_type="user",
        error_id="NOT_FOUND_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_USER_NOT_FOUND"
    assert response["error"]["details"]["resource_type"] == "user"
    
    # Test business logic error
    response = handle_business_logic_error(
        error_type="ERROR_QUOTA_EXCEEDED",
        business_context={"quota": 100, "used": 100},
        error_id="BIZ_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_QUOTA_EXCEEDED"
    assert response["error"]["details"]["business_context"]["quota"] == 100
    
    # Test system error
    response = handle_system_error(
        custom_message="System error",
        error_id="SYS_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_INTERNAL_SERVER_ERROR"
    assert response["error"]["message"] == "System error"
    
    # Test verification error
    response = handle_verification_error(
        verification_context={"email": "test@example.com"},
        error_id="VERIFY_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_NOT_VERIFIED_USER"
    assert response["error"]["details"]["verification_context"]["email"] == "test@example.com"
    
    # Test quota error
    response = handle_quota_error(
        error_type="ERROR_DAILY_QUOTA_EXCEEDED",
        quota_info={"limit": 100, "used": 100},
        error_id="QUOTA_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_DAILY_QUOTA_EXCEEDED"
    assert response["error"]["details"]["quota_info"]["limit"] == 100
    
    # Test AI service error
    response = handle_ai_service_error(
        error_type="ERROR_AI_PROVIDER_ERROR",
        provider_info={"provider": "openai", "model": "gpt-4"},
        error_id="AI_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_AI_PROVIDER_ERROR"
    assert response["error"]["details"]["provider_info"]["provider"] == "openai"
    
    # Test email service error
    response = handle_email_service_error(
        error_type="ERROR_EMAIL_SEND_FAILED",
        email_context={"to": "test@example.com", "subject": "Test"},
        error_id="EMAIL_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_EMAIL_SEND_FAILED"
    assert response["error"]["details"]["email_context"]["to"] == "test@example.com"
    
    # Test database error
    response = handle_database_error(
        error_type="ERROR_DATABASE_QUERY_FAILED",
        operation_context={"table": "users", "operation": "SELECT"},
        error_id="DB_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_DATABASE_QUERY_FAILED"
    assert response["error"]["details"]["operation_context"]["table"] == "users"
    
    # Test file error
    response = handle_file_error(
        error_type="ERROR_FILE_NOT_FOUND",
        file_info={"path": "/tmp/test.txt", "size": 1024},
        error_id="FILE_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_FILE_NOT_FOUND"
    assert response["error"]["details"]["file_info"]["path"] == "/tmp/test.txt"
    
    # Test subscription error
    response = handle_subscription_error(
        error_type="ERROR_SUBSCRIPTION_EXPIRED",
        subscription_info={"plan": "premium", "expires_at": "2024-01-01"},
        error_id="SUB_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_SUBSCRIPTION_EXPIRED"
    assert response["error"]["details"]["subscription_info"]["plan"] == "premium"
    
    # Test permission error
    response = handle_permission_error(
        permission_context={"resource": "admin_panel", "action": "read"},
        error_id="PERM_001"
    )
    
    assert response["success"] is False
    assert response["error"]["type"] == "ERROR_UNAUTHORIZED"
    assert response["error"]["details"]["permission_context"]["resource"] == "admin_panel"


def test_response_format_consistency():
    """Test that both response formats are consistent in their core data"""
    # New format
    new_response = create_error_response(
        error_type="ERROR_TEST",
        custom_message="Test error",
        error_id="TEST_001"
    )
    
    # Legacy format
    legacy_response = create_legacy_error_response(
        error_type="ERROR_TEST",
        custom_message="Test error",
        error_id="TEST_001"
    )
    
    # Both should have the same core information
    assert new_response["success"] == legacy_response["success"]
    assert new_response["error_type"] == legacy_response["error"]["type"]
    assert new_response["error_message"] == legacy_response["error"]["message"]
    assert new_response["error_id"] == legacy_response["error"]["error_id"]


def test_all_functions_exported():
    """Test that all functions are properly exported"""
    from app.utils.response_handler import __all__
    
    expected_functions = [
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
        
        # Legacy compatibility
        'create_legacy_error_response',
        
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
    
    for func_name in expected_functions:
        assert func_name in __all__, f"Function {func_name} not exported"


if __name__ == "__main__":
    pytest.main([__file__])
