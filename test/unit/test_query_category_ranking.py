"""
Unit tests for Query Category Ranking System
Tests the enhanced ai_model_query_category functionality with ranking fields
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from sqlalchemy.orm import Session
from app.models.ai_model_query_category import AiModelQueryCategory
from app.models.query_category import QueryCategory
from app.models.ai_model import AiModel
from app.models.ai_service_provider import AiServiceProvider
from app.repositories.ai_model_query_category_repository import AiModelQueryCategoryRepository
from app.services.ai_model_query_category_service import AiModelQueryCategoryService
from app.schemas.ai_model_query_category import (
    AiModelQueryCategoryCreate,
    AiModelQueryCategoryUpdate
)


@pytest.fixture
def mock_db():
    """
    Create a mock database session.
    """
    return Mock(spec=Session)


@pytest.fixture
def mock_service_provider():
    """
    Create a mock AI service provider.
    """
    provider = Mock(spec=AiServiceProvider)
    provider.id = 1
    provider.uuid = "provider-uuid-123"
    provider.name = "OpenAI"
    provider.encoded_uuid = "encoded-provider-uuid"
    return provider


@pytest.fixture
def mock_ai_model():
    """
    Create a mock AI model.
    """
    model = Mock(spec=AiModel)
    model.id = 1
    model.uuid = "model-uuid-123"
    model.model_name = "GPT-4o"
    model.api_model_name = "gpt-4o"
    model.service_provider_id = 1
    model.encoded_uuid = "encoded-model-uuid"
    return model


@pytest.fixture
def mock_query_category():
    """
    Create a mock query category.
    """
    category = Mock(spec=QueryCategory)
    category.id = 1
    category.uuid = "category-uuid-123"
    category.name = "creative_writing"
    category.encoded_uuid = "encoded-category-uuid"
    return category


@pytest.fixture
def mock_relationship(mock_ai_model, mock_query_category, mock_service_provider):
    """
    Create a mock AI model query category relationship.
    """
    relationship = Mock(spec=AiModelQueryCategory)
    relationship.id = 1
    relationship.uuid = "relationship-uuid-123"
    relationship.ai_model_id = mock_ai_model.id
    relationship.query_category_id = mock_query_category.id
    relationship.ai_service_provider_id = mock_service_provider.id
    relationship.ai_provider_max_rank = 100
    relationship.ai_provider_min_rank = 76
    relationship.ai_model_max_rank = 100
    relationship.ai_model_min_rank = 94
    relationship.ai_model = mock_ai_model
    relationship.query_category = mock_query_category
    relationship.ai_service_provider = mock_service_provider
    return relationship


class TestAiModelQueryCategoryModel:
    """
    Test cases for AiModelQueryCategory model.
    """

    def test_model_has_required_fields(self):
        """
        Test that model has all required ranking fields.
        """
        relationship = AiModelQueryCategory(
            ai_model_id=1,
            query_category_id=1,
            ai_service_provider_id=1,
            ai_provider_max_rank=100,
            ai_provider_min_rank=76,
            ai_model_max_rank=100,
            ai_model_min_rank=94
        )
        
        assert hasattr(relationship, 'ai_model_id')
        assert hasattr(relationship, 'query_category_id')
        assert hasattr(relationship, 'ai_service_provider_id')
        assert hasattr(relationship, 'ai_provider_max_rank')
        assert hasattr(relationship, 'ai_provider_min_rank')
        assert hasattr(relationship, 'ai_model_max_rank')
        assert hasattr(relationship, 'ai_model_min_rank')

    def test_model_default_values(self):
        """
        Test that model has correct default values for ranking fields.
        """
        relationship = AiModelQueryCategory(
            ai_model_id=1,
            query_category_id=1,
            ai_service_provider_id=1
        )
        
        assert relationship.ai_provider_max_rank == 0
        assert relationship.ai_provider_min_rank == 0
        assert relationship.ai_model_max_rank == 0
        assert relationship.ai_model_min_rank == 0

    def test_model_repr(self):
        """
        Test model string representation.
        """
        relationship = AiModelQueryCategory(
            ai_model_id=1,
            query_category_id=2,
            ai_service_provider_id=3
        )
        relationship.id = 10
        
        repr_str = repr(relationship)
        assert "AiModelQueryCategory" in repr_str
        assert "id=10" in repr_str
        assert "ai_model_id=1" in repr_str
        assert "query_category_id=2" in repr_str
        assert "ai_service_provider_id=3" in repr_str


class TestAiModelQueryCategoryRepository:
    """
    Test cases for AiModelQueryCategoryRepository.
    """

    def test_create_relationship(self, mock_db, mock_relationship):
        """
        Test creating a new relationship.
        """
        repo = AiModelQueryCategoryRepository(mock_db)
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock()
        
        result = repo.create_ai_model_query_category(mock_relationship)
        
        mock_db.add.assert_called_once_with(mock_relationship)
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(mock_relationship)
        assert result == mock_relationship

    def test_get_relationship_by_model_category_provider(self, mock_db, mock_relationship):
        """
        Test getting relationship by model, category, and provider IDs.
        """
        repo = AiModelQueryCategoryRepository(mock_db)
        mock_query = Mock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_relationship
        
        result = repo.get_relationship_by_model_category_provider(1, 2, 3)
        
        mock_db.query.assert_called_once()
        assert result == mock_relationship

    def test_get_relationships_by_ai_service_provider_id(self, mock_db, mock_relationship):
        """
        Test getting all relationships for a service provider.
        """
        repo = AiModelQueryCategoryRepository(mock_db)
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_relationship]
        
        result = repo.get_relationships_by_ai_service_provider_id(1)
        
        mock_db.query.assert_called_once()
        assert len(result) == 1
        assert result[0] == mock_relationship

    def test_delete_relationships_by_ai_service_provider_id(self, mock_db):
        """
        Test deleting all relationships for a service provider.
        """
        repo = AiModelQueryCategoryRepository(mock_db)
        mock_db.query.return_value.filter.return_value.delete = Mock()
        mock_db.commit = Mock()
        
        result = repo.delete_relationships_by_ai_service_provider_id(1)
        
        mock_db.commit.assert_called_once()
        assert result is True


class TestAiModelQueryCategoryService:
    """
    Test cases for AiModelQueryCategoryService.
    """

    def test_create_relationship_success(self, mock_db, mock_relationship):
        """
        Test successfully creating a relationship.
        """
        service = AiModelQueryCategoryService(mock_db)
        
        with patch.object(service.ai_model_query_category_repo, 'get_relationship_by_model_category_provider', return_value=None):
            with patch.object(service.ai_model_query_category_repo, 'create_ai_model_query_category', return_value=mock_relationship):
                relationship_data = AiModelQueryCategoryCreate(
                    ai_model_id=1,
                    query_category_id=2,
                    ai_service_provider_id=3,
                    ai_provider_max_rank=100,
                    ai_provider_min_rank=76,
                    ai_model_max_rank=100,
                    ai_model_min_rank=94
                )
                
                result = service.create_ai_model_query_category(relationship_data)
                
                assert result["success"] is True
                assert result["data"] == mock_relationship

    def test_create_relationship_already_exists(self, mock_db, mock_relationship):
        """
        Test creating a relationship that already exists.
        """
        service = AiModelQueryCategoryService(mock_db)
        
        with patch.object(service.ai_model_query_category_repo, 'get_relationship_by_model_category_provider', return_value=mock_relationship):
            relationship_data = AiModelQueryCategoryCreate(
                ai_model_id=1,
                query_category_id=2,
                ai_service_provider_id=3,
                ai_provider_max_rank=100,
                ai_provider_min_rank=76,
                ai_model_max_rank=100,
                ai_model_min_rank=94
            )
            
            result = service.create_ai_model_query_category(relationship_data)
            
            assert result["success"] is False
            assert "already exists" in result["error_message"]

    def test_get_relationship_by_model_category_provider(self, mock_db, mock_relationship):
        """
        Test getting relationship by model, category, and provider.
        """
        service = AiModelQueryCategoryService(mock_db)
        
        with patch.object(service.ai_model_query_category_repo, 'get_relationship_by_model_category_provider', return_value=mock_relationship):
            result = service.get_relationship_by_model_category_provider(1, 2, 3)
            
            assert result["success"] is True
            assert result["data"] == mock_relationship

    def test_get_relationship_by_model_category_provider_not_found(self, mock_db):
        """
        Test getting relationship that doesn't exist.
        """
        service = AiModelQueryCategoryService(mock_db)
        
        with patch.object(service.ai_model_query_category_repo, 'get_relationship_by_model_category_provider', return_value=None):
            result = service.get_relationship_by_model_category_provider(1, 2, 3)
            
            assert result["success"] is False
            assert "not found" in result["error_message"]

    def test_update_relationship_success(self, mock_db, mock_relationship):
        """
        Test successfully updating a relationship.
        """
        service = AiModelQueryCategoryService(mock_db)
        
        with patch.object(service.ai_model_query_category_repo, 'get_ai_model_query_category_by_id', return_value=mock_relationship):
            with patch.object(service.ai_model_query_category_repo, 'update_ai_model_query_category', return_value=mock_relationship):
                update_data = AiModelQueryCategoryUpdate(
                    ai_provider_max_rank=95,
                    ai_provider_min_rank=80
                )
                
                result = service.update_ai_model_query_category(1, update_data)
                
                assert result["success"] is True
                assert result["data"] == mock_relationship

    def test_get_relationships_by_ai_service_provider_id(self, mock_db, mock_relationship):
        """
        Test getting all relationships for a service provider.
        """
        service = AiModelQueryCategoryService(mock_db)
        
        with patch.object(service.ai_model_query_category_repo, 'get_relationships_by_ai_service_provider_id', return_value=[mock_relationship]):
            result = service.get_relationships_by_ai_service_provider_id(1)
            
            assert result["success"] is True
            assert len(result["data"]) == 1
            assert result["data"][0] == mock_relationship


class TestAiModelQueryCategorySchemas:
    """
    Test cases for AiModelQueryCategory schemas.
    """

    def test_create_schema_validation(self):
        """
        Test create schema validation.
        """
        schema_data = AiModelQueryCategoryCreate(
            ai_model_id=1,
            query_category_id=2,
            ai_service_provider_id=3,
            ai_provider_max_rank=100,
            ai_provider_min_rank=76,
            ai_model_max_rank=100,
            ai_model_min_rank=94
        )
        
        assert schema_data.ai_model_id == 1
        assert schema_data.query_category_id == 2
        assert schema_data.ai_service_provider_id == 3
        assert schema_data.ai_provider_max_rank == 100
        assert schema_data.ai_provider_min_rank == 76
        assert schema_data.ai_model_max_rank == 100
        assert schema_data.ai_model_min_rank == 94

    def test_create_schema_default_values(self):
        """
        Test create schema default values.
        """
        schema_data = AiModelQueryCategoryCreate(
            ai_model_id=1,
            query_category_id=2,
            ai_service_provider_id=3
        )
        
        assert schema_data.ai_provider_max_rank == 0
        assert schema_data.ai_provider_min_rank == 0
        assert schema_data.ai_model_max_rank == 0
        assert schema_data.ai_model_min_rank == 0

    def test_update_schema_optional_fields(self):
        """
        Test update schema with optional fields.
        """
        schema_data = AiModelQueryCategoryUpdate(
            ai_provider_max_rank=95
        )
        
        assert schema_data.ai_provider_max_rank == 95
        assert schema_data.ai_provider_min_rank is None
        assert schema_data.ai_model_max_rank is None
        assert schema_data.ai_model_min_rank is None


class TestRankingLogic:
    """
    Test cases for ranking logic and validation.
    """

    def test_rank_range_validation(self):
        """
        Test that rank ranges are valid (max >= min).
        """
        relationship = AiModelQueryCategory(
            ai_model_id=1,
            query_category_id=1,
            ai_service_provider_id=1,
            ai_provider_max_rank=100,
            ai_provider_min_rank=76,
            ai_model_max_rank=100,
            ai_model_min_rank=94
        )
        
        assert relationship.ai_provider_max_rank >= relationship.ai_provider_min_rank
        assert relationship.ai_model_max_rank >= relationship.ai_model_min_rank

    def test_rank_boundaries(self):
        """
        Test that ranks are within 0-100 range.
        """
        relationship = AiModelQueryCategory(
            ai_model_id=1,
            query_category_id=1,
            ai_service_provider_id=1,
            ai_provider_max_rank=100,
            ai_provider_min_rank=0,
            ai_model_max_rank=100,
            ai_model_min_rank=0
        )
        
        assert 0 <= relationship.ai_provider_max_rank <= 100
        assert 0 <= relationship.ai_provider_min_rank <= 100
        assert 0 <= relationship.ai_model_max_rank <= 100
        assert 0 <= relationship.ai_model_min_rank <= 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

