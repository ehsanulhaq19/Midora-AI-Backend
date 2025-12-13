"""
Unit tests for query usage service.

This module tests the query usage service functionality including token counting,
SM/UPM calculation, and database operations.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from app.services.query_usage_service import QueryUsageService
from app.models.query_usage import (
    STATUS_PENDING, STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED,
    MODEL_SELECTION_AUTO, MODEL_SELECTION_MANUAL
)
from app.schemas.query_usage import QueryUsageCreate, QueryUsageUpdate
from app.constants.error_types import (
    ERROR_QUERY_USAGE_NOT_FOUND,
    ERROR_QUERY_USAGE_CREATION_FAILED
)


class TestQueryUsageService:
    """Test cases for QueryUsageService."""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        return Mock(spec=Session)

    @pytest.fixture
    def service(self, mock_db):
        """Create a QueryUsageService instance with mock database."""
        return QueryUsageService(mock_db)

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        return Mock()

    def test_init(self, mock_db):
        """Test QueryUsageService initialization."""
        service = QueryUsageService(mock_db)
        assert service.db == mock_db
        assert service.usage_repo is not None

    def test_count_tokens_success(self, service):
        """Test successful token counting with tiktoken."""
        with patch('app.services.query_usage_service.tiktoken') as mock_tiktoken:
            mock_encoding = Mock()
            mock_encoding.encode.return_value = [1, 2, 3, 4, 5]
            mock_tiktoken.encoding_for_model.return_value = mock_encoding
            
            result = service._count_tokens("Hello world", "gpt-3.5-turbo")
            
            assert result == 5
            mock_tiktoken.encoding_for_model.assert_called_once_with("gpt-3.5-turbo")
            mock_encoding.encode.assert_called_once_with("Hello world")

    def test_count_tokens_fallback(self, service):
        """Test token counting fallback when tiktoken fails."""
        with patch('app.services.query_usage_service.tiktoken') as mock_tiktoken:
            mock_tiktoken.encoding_for_model.side_effect = Exception("Model not found")
            
            result = service._count_tokens("Hello world", "unknown-model")
            
            # Should fallback to approximate count (4 chars per token)
            assert result == 2  # "Hello world" has 11 chars, 11 // 4 = 2

    def test_calculate_costs_with_model(self, service):
        """Test cost calculation with AI model."""
        from unittest.mock import Mock
        ai_model = Mock()
        ai_model.input_cost_per_million = "0.5"
        ai_model.output_cost_per_million = "1.5"
        
        result = service._calculate_costs(1000, 2000, ai_model)
        
        expected_cost = (1000 / 1_000_000.0) * 0.5 + (2000 / 1_000_000.0) * 1.5
        assert result["cost"] == round(expected_cost, 6)
        assert result["credits"] == round(expected_cost, 6)
        assert result["total_cost"] == round(expected_cost, 6)
        assert result["total_credits"] == round(expected_cost, 6)

    def test_calculate_costs_without_model(self, service):
        """Test cost calculation without AI model."""
        result = service._calculate_costs(1000, 2000, None)
        
        assert result["cost"] == 0.0
        assert result["credits"] == 0.0
        assert result["total_cost"] == 0.0
        assert result["total_credits"] == 0.0

    def test_calculate_costs_zero_tokens(self, service):
        """Test cost calculation with zero tokens."""
        from unittest.mock import Mock
        ai_model = Mock()
        ai_model.input_cost_per_million = "0.5"
        ai_model.output_cost_per_million = "1.5"
        
        result = service._calculate_costs(0, 0, ai_model)
        
        assert result["cost"] == 0.0
        assert result["credits"] == 0.0

    def test_create_query_usage_record_success(self, service, mock_repository):
        """Test successful query usage record creation."""
        service.usage_repo = mock_repository
        
        # Mock token counting
        with patch.object(service, '_count_tokens') as mock_count_tokens:
            mock_count_tokens.side_effect = [150, 300]  # input, output tokens
            
            # Mock repository response
            mock_usage = Mock()
            mock_usage.to_dict.return_value = {
                "uuid": "test-uuid",
                "encoded_uuid": "encoded-uuid",
                "user_id": "user-uuid",
                "input_tokens_count": 150,
                "output_tokens_count": 300,
                "extra_input_tokens_count": 0,
                "extra_output_tokens_count": 0,
                "status": "success",
                "cost": 0.0005,
                "credits": 0.0005,
                "total_cost": 0.0005,
                "total_credits": 0.0005
            }
            mock_repository.create_query_usage.return_value = mock_usage
            
            with patch.object(service, '_calculate_costs') as mock_calculate_costs:
                mock_calculate_costs.return_value = {
                    "cost": 0.0005,
                    "credits": 0.0005,
                    "extra_cost": 0.0,
                    "extra_credits": 0.0,
                    "total_cost": 0.0005,
                    "total_credits": 0.0005
                }
                
                result = service.create_query_usage_record(
                    user_id=1,
                    input_content="Hello",
                    output_content="Hi there!",
                    selected_model_uuid=None,
                    selected_model="gpt-3.5-turbo",
                    selected_provider="OpenAI",
                    query_category="general",
                    status=STATUS_SUCCESS
                )
                
                assert result["success"] is True
                assert "token_info" in result
                assert result["token_info"]["input_tokens"] == 150
                assert result["token_info"]["output_tokens"] == 300
                assert result["token_info"]["total_tokens"] == 450
                assert "cost_info" in result

    def test_create_query_usage_record_failure(self, service, mock_repository):
        """Test query usage record creation failure."""
        service.usage_repo = mock_repository
        mock_repository.create_query_usage.side_effect = Exception("Database error")
        
        with patch.object(service, '_count_tokens') as mock_count_tokens:
            mock_count_tokens.side_effect = [150, 300]
            
            with patch.object(service, '_calculate_costs') as mock_calculate_costs:
                mock_calculate_costs.return_value = {
                    "cost": 0.0, "credits": 0.0, "extra_cost": 0.0,
                    "extra_credits": 0.0, "total_cost": 0.0, "total_credits": 0.0
                }
                
                result = service.create_query_usage_record(
                    user_id=1,
                    input_content="Hello",
                    output_content="Hi there!",
                    selected_model_uuid=None,
                    selected_model="gpt-3.5-turbo",
                    selected_provider="OpenAI",
                    query_category="general",
                    status=STATUS_SUCCESS
                )
                
                assert result["success"] is False
                assert result["error"]["type"] == ERROR_QUERY_USAGE_CREATION_FAILED

    def test_get_query_usage_by_uuid_success(self, service, mock_repository):
        """Test successful query usage retrieval by UUID."""
        service.usage_repo = mock_repository
        
        mock_usage = Mock()
        mock_usage.to_dict.return_value = {
            "uuid": "test-uuid",
            "encoded_uuid": "encoded-uuid",
            "user_id": "user-uuid",
            "status": "success"
        }
        mock_repository.get_query_usage_by_uuid.return_value = mock_usage
        
        result = service.get_query_usage_by_uuid("encoded-uuid")
        
        assert result["success"] is True
        assert result["data"]["uuid"] == "encoded-uuid"

    def test_get_query_usage_by_uuid_not_found(self, service, mock_repository):
        """Test query usage retrieval when not found."""
        service.usage_repo = mock_repository
        mock_repository.get_query_usage_by_uuid.return_value = None
        
        result = service.get_query_usage_by_uuid("encoded-uuid")
        
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_QUERY_USAGE_NOT_FOUND

    def test_get_query_usages_by_user_success(self, service, mock_repository):
        """Test successful user query usages retrieval."""
        service.usage_repo = mock_repository
        
        # Mock usage records
        mock_usage1 = Mock()
        mock_usage1.to_dict.return_value = {
            "uuid": "uuid1",
            "encoded_uuid": "encoded1",
            "user_id": "user-uuid",
            "status": "success"
        }
        mock_usage2 = Mock()
        mock_usage2.to_dict.return_value = {
            "uuid": "uuid2",
            "encoded_uuid": "encoded2",
            "user_id": "user-uuid",
            "status": "success"
        }
        
        mock_repository.get_query_usages_by_user_encoded_uuid.return_value = [mock_usage1, mock_usage2]
        mock_repository.get_total_query_usages_by_user_encoded_uuid.return_value = 50
        
        result = service.get_query_usages_by_user("user-uuid", page=1, limit=20)
        
        assert result["success"] is True
        assert len(result["data"]) == 2
        assert result["total"] == 50
        assert result["page"] == 1
        assert result["limit"] == 20
        assert result["total_pages"] == 3  # (50 + 20 - 1) // 20 = 3

    def test_get_query_usages_by_user_empty(self, service, mock_repository):
        """Test user query usages retrieval when no records exist."""
        service.usage_repo = mock_repository
        mock_repository.get_query_usages_by_user_encoded_uuid.return_value = []
        mock_repository.get_total_query_usages_by_user_encoded_uuid.return_value = 0
        
        result = service.get_query_usages_by_user("user-uuid", page=1, limit=20)
        
        assert result["success"] is True
        assert len(result["data"]) == 0
        assert result["total"] == 0
        assert result["total_pages"] == 0

    def test_get_query_usage_statistics_success(self, service, mock_repository):
        """Test successful query usage statistics retrieval."""
        service.usage_repo = mock_repository
        
        # Mock usage records with different statuses
        mock_usage1 = Mock()
        mock_usage1.status = STATUS_SUCCESS
        mock_usage1.input_tokens_count = 100
        mock_usage1.output_tokens_count = 200
        mock_usage1.extra_input_tokens_count = 0
        mock_usage1.extra_output_tokens_count = 0
        mock_usage1.total_cost = 0.0006
        mock_usage1.total_credits = 0.0006
        
        mock_usage2 = Mock()
        mock_usage2.status = STATUS_SUCCESS
        mock_usage2.input_tokens_count = 150
        mock_usage2.output_tokens_count = 300
        mock_usage2.extra_input_tokens_count = 0
        mock_usage2.extra_output_tokens_count = 0
        mock_usage2.total_cost = 0.0009
        mock_usage2.total_credits = 0.0009
        
        mock_usage3 = Mock()
        mock_usage3.status = STATUS_FAILURE
        mock_usage3.input_tokens_count = 50
        mock_usage3.output_tokens_count = 0
        mock_usage3.extra_input_tokens_count = 0
        mock_usage3.extra_output_tokens_count = 0
        mock_usage3.total_cost = 0.0001
        mock_usage3.total_credits = 0.0001
        
        mock_repository.get_query_usages_by_user_encoded_uuid.return_value = [
            mock_usage1, mock_usage2, mock_usage3
        ]
        
        result = service.get_query_usage_statistics("user-uuid")
        
        assert result["success"] is True
        assert result["data"]["total_queries"] == 3
        assert result["data"]["successful_queries"] == 2
        assert result["data"]["failed_queries"] == 1
        assert result["data"]["declined_queries"] == 0
        assert result["data"]["total_input_tokens"] == 300
        assert result["data"]["total_output_tokens"] == 500
        assert result["data"]["total_cost"] == 0.0016
        assert result["data"]["total_credits"] == 0.0016
        assert result["data"]["average_tokens_per_query"] == 266.67

    def test_get_query_usage_statistics_empty(self, service, mock_repository):
        """Test query usage statistics when no records exist."""
        service.usage_repo = mock_repository
        mock_repository.get_query_usages_by_user_encoded_uuid.return_value = []
        
        result = service.get_query_usage_statistics("user-uuid")
        
        assert result["success"] is True
        assert result["data"]["total_queries"] == 0
        assert result["data"]["successful_queries"] == 0
        assert result["data"]["failed_queries"] == 0
        assert result["data"]["declined_queries"] == 0
        assert result["data"]["total_input_tokens"] == 0
        assert result["data"]["total_output_tokens"] == 0
        assert result["data"]["total_sm_count"] == 0.0
        assert result["data"]["total_upm_count"] == 0.0
        assert result["data"]["average_tokens_per_query"] == 0.0

    def test_update_query_usage_success(self, service, mock_repository):
        """Test successful query usage update."""
        service.usage_repo = mock_repository
        
        mock_usage = Mock()
        mock_usage.to_dict.return_value = {
            "uuid": "test-uuid",
            "encoded_uuid": "encoded-uuid",
            "status": "success"
        }
        mock_repository.update_query_usage.return_value = mock_usage
        
        update_data = QueryUsageUpdate(status=STATUS_SUCCESS)
        result = service.update_query_usage(1, update_data)
        
        assert result["success"] is True
        assert result["data"]["status"] == "success"

    def test_update_query_usage_not_found(self, service, mock_repository):
        """Test query usage update when record not found."""
        service.usage_repo = mock_repository
        mock_repository.update_query_usage.return_value = None
        
        update_data = QueryUsageUpdate(status=STATUS_SUCCESS)
        result = service.update_query_usage(1, update_data)
        
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_QUERY_USAGE_NOT_FOUND

    def test_delete_query_usage_success(self, service, mock_repository):
        """Test successful query usage deletion."""
        service.usage_repo = mock_repository
        mock_repository.delete_query_usage.return_value = True
        
        result = service.delete_query_usage(1)
        
        assert result["success"] is True
        assert "Query usage deleted successfully" in result["message"]

    def test_delete_query_usage_not_found(self, service, mock_repository):
        """Test query usage deletion when record not found."""
        service.usage_repo = mock_repository
        mock_repository.delete_query_usage.return_value = False
        
        result = service.delete_query_usage(1)
        
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_QUERY_USAGE_NOT_FOUND


class TestQueryUsageServiceIntegration:
    """Integration tests for QueryUsageService with real database operations."""

    @pytest.fixture
    def db_session(self):
        """Create a real database session for integration tests."""
        # This would be set up with a test database
        pass

    def test_full_query_usage_flow(self, db_session):
        """Test the complete flow from creation to retrieval."""
        # This test would use a real database to test the full flow
        pass
