"""
Test Response Format Standardization
Tests to validate that all API responses follow the standardized format
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.response import SuccessResponse, ErrorResponse

client = TestClient(app)

def test_marketing_email_response_format():
    """Test that marketing email endpoint returns standardized response format"""
    response = client.post(
        "/marketing-emails/",
        json={
            "email": "test@example.com",
            "source": "test",
            "notes": "Test email"
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        assert "success" in data
        assert "data" in data
        assert data["success"] is True
        assert isinstance(data["data"], dict)
    else:
        # Test error response format
        data = response.json()
        assert "success" in data
        assert "error_type" in data
        assert "error_message" in data
        assert data["success"] is False

def test_auth_register_response_format():
    """Test that auth register endpoint returns standardized response format"""
    response = client.post(
        "/auth/register",
        json={
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User",
            "password": "testpassword123"
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        assert "success" in data
        assert "data" in data
        assert data["success"] is True
        assert isinstance(data["data"], dict)
    else:
        # Test error response format
        data = response.json()
        assert "success" in data
        assert "error_type" in data
        assert "error_message" in data
        assert data["success"] is False

def test_auth_login_response_format():
    """Test that auth login endpoint returns standardized response format"""
    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        assert "success" in data
        assert "data" in data
        assert data["success"] is True
        assert isinstance(data["data"], dict)
    else:
        # Test error response format
        data = response.json()
        assert "success" in data
        assert "error_type" in data
        assert "error_message" in data
        assert data["success"] is False

def test_otp_verify_response_format():
    """Test that OTP verify endpoint returns standardized response format"""
    response = client.post(
        "/otp/registration/verify",
        json={
            "email": "test@example.com",
            "otp_code": "123456"
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        assert "success" in data
        assert "data" in data
        assert data["success"] is True
        assert isinstance(data["data"], dict)
    else:
        # Test error response format
        data = response.json()
        assert "success" in data
        assert "error_type" in data
        assert "error_message" in data
        assert data["success"] is False

def test_error_response_format():
    """Test that error responses follow the standardized format"""
    # Test with invalid endpoint to trigger 404
    response = client.get("/invalid-endpoint")
    
    # Should return error response format
    data = response.json()
    assert "success" in data
    assert "error_type" in data
    assert "error_message" in data
    assert data["success"] is False

def test_response_schema_validation():
    """Test that response schemas are properly defined"""
    from app.schemas.response import (
        SuccessResponse, 
        ErrorResponse, 
        PaginatedSuccessResponse,
        MessageResponse,
        SimpleSuccessResponse
    )
    
    # Test SuccessResponse schema
    success_data = {"id": 1, "name": "test"}
    success_response = SuccessResponse(data=success_data)
    assert success_response.success is True
    assert success_response.data == success_data
    
    # Test ErrorResponse schema
    error_response = ErrorResponse(
        error_type="ERROR_TEST",
        error_message="Test error"
    )
    assert error_response.success is False
    assert error_response.error_type == "ERROR_TEST"
    assert error_response.error_message == "Test error"

def test_paginated_response_format():
    """Test that paginated responses follow the standardized format"""
    from app.schemas.response import PaginatedData, PaginatedSuccessResponse
    
    # Test PaginatedData schema
    paginated_data = PaginatedData(
        items=[{"id": 1}, {"id": 2}],
        total=100,
        page=1,
        per_page=20,
        total_pages=5
    )
    
    assert paginated_data.total == 100
    assert paginated_data.page == 1
    assert paginated_data.per_page == 20
    assert paginated_data.total_pages == 5
    assert len(paginated_data.items) == 2

def test_message_response_format():
    """Test that message responses follow the standardized format"""
    from app.schemas.response import MessageResponse, SimpleSuccessResponse
    
    # Test MessageResponse schema
    message_data = MessageResponse(message="Test message")
    assert message_data.message == "Test message"
    
    # Test SimpleSuccessResponse schema
    simple_response = SimpleSuccessResponse(data=message_data)
    assert simple_response.success is True
    assert simple_response.data.message == "Test message"

if __name__ == "__main__":
    pytest.main([__file__])
