"""
Test Response Consolidation
Tests to validate that the consolidated response utilities work correctly
"""

import pytest
from app.utils.response_utils import (
    create_success_response,
    create_error_response,
    create_legacy_error_response,
    create_paginated_success_response,
    create_message_response,
    raise_http_exception
)
from app.utils.response_handler import create_legacy_error_response as legacy_create_error_response
from app.utils.response_handler import (
    create_success_response as handler_create_success_response,
    create_error_response as handler_create_error_response,
    raise_http_exception as handler_raise_http_exception
)
from fastapi import HTTPException


def test_consolidated_success_response():
    """Test that consolidated success response works correctly"""
    data = {"id": 1, "name": "test"}
    response = create_success_response(data)
    
    assert response["success"] is True
    assert response["data"] == data


def test_consolidated_error_response():
    """Test that consolidated error response works correctly"""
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


def test_legacy_error_response():
    """Test that legacy error response format works correctly"""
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


def test_error_handler_backward_compatibility():
    """Test that error_handler.py maintains backward compatibility"""
    response = legacy_create_error_response(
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


def test_response_handler_backward_compatibility():
    """Test that response_handler.py maintains backward compatibility"""
    # Test success response
    data = {"id": 1, "name": "test"}
    response = handler_create_success_response(data)
    
    assert response["success"] is True
    assert response["data"] == data
    
    # Test error response
    response = handler_create_error_response(
        error_type="ERROR_TEST",
        custom_message="Test error"
    )
    
    assert response["success"] is False
    assert response["error_type"] == "ERROR_TEST"
    assert response["error_message"] == "Test error"


def test_paginated_response():
    """Test that paginated response works correctly"""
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
    """Test that message response works correctly"""
    response = create_message_response("Test message")
    
    assert response["success"] is True
    assert response["data"]["message"] == "Test message"


def test_raise_http_exception():
    """Test that raise_http_exception works correctly"""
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


def test_response_handler_raise_http_exception():
    """Test that response_handler raise_http_exception works correctly"""
    with pytest.raises(HTTPException) as exc_info:
        handler_raise_http_exception(
            error_type="ERROR_TEST",
            custom_message="Test error"
        )
    
    exception = exc_info.value
    assert exception.status_code == 500  # Default status code
    assert exception.detail["success"] is False
    assert exception.detail["error_type"] == "ERROR_TEST"
    assert exception.detail["error_message"] == "Test error"


def test_error_response_format_consistency():
    """Test that both error response formats are consistent in their core data"""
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


if __name__ == "__main__":
    pytest.main([__file__])
