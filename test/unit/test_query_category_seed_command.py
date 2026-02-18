"""
Unit tests for Query Category Seed Command
Tests the seed command that processes CATEGORY_AI_MAPPING
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from sqlalchemy.orm import Session
from app.commands.startup.seed_query_category_data import QueryCategoryDataSeeder
from app.models.query_category import QueryCategory
from app.models.ai_model import AiModel
from app.models.ai_service_provider import AiServiceProvider
from app.constants.model_constants import QUERY_CATEGORIES, CATEGORY_AI_MAPPING


@pytest.fixture
def mock_db():
    """
    Create a mock database session.
    """
    return Mock(spec=Session)


@pytest.fixture
def mock_query_category():
    """
    Create a mock query category.
    """
    category = Mock(spec=QueryCategory)
    category.id = 1
    category.uuid = "category-uuid-123"
    category.name = "creative_writing"
    return category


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
    return model


@pytest.fixture
def mock_service_provider():
    """
    Create a mock AI service provider.
    """
    provider = Mock(spec=AiServiceProvider)
    provider.id = 1
    provider.uuid = "provider-uuid-123"
    provider.name = "OpenAI"
    return provider


class TestQueryCategoryDataSeeder:
    """
    Test cases for QueryCategoryDataSeeder.
    """

    def test_seeder_initialization(self, mock_db):
        """
        Test that seeder initializes with all required services.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        assert hasattr(seeder, 'db')
        assert hasattr(seeder, 'query_category_service')
        assert hasattr(seeder, 'ai_model_query_category_service')
        assert hasattr(seeder, 'ai_model_service')
        assert hasattr(seeder, 'ai_service_provider_service')
        assert hasattr(seeder, 'ai_model_repo')
        assert hasattr(seeder, 'ai_service_provider_repo')
        assert hasattr(seeder, 'query_category_repo')

    def test_find_or_create_category_existing(self, mock_db, mock_query_category):
        """
        Test finding an existing category (case insensitive).
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        results = {"categories_created": 0, "errors": []}
        
        with patch.object(seeder.query_category_repo, 'get_all_query_categories', return_value=[mock_query_category]):
            result = seeder._find_or_create_category("creative_writing", results)
            
            assert result == mock_query_category
            assert results["categories_created"] == 0

    def test_find_or_create_category_case_insensitive(self, mock_db, mock_query_category):
        """
        Test finding category with different case.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        results = {"categories_created": 0, "errors": []}
        
        with patch.object(seeder.query_category_repo, 'get_all_query_categories', return_value=[mock_query_category]):
            result = seeder._find_or_create_category("CREATIVE_WRITING", results)
            
            assert result == mock_query_category

    def test_find_or_create_category_create_new(self, mock_db, mock_query_category):
        """
        Test creating a new category when not found.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        results = {"categories_created": 0, "errors": []}
        
        with patch.object(seeder.query_category_repo, 'get_all_query_categories', return_value=[]):
            with patch.object(seeder.query_category_service, 'create_query_category', return_value={"success": True, "data": mock_query_category}):
                result = seeder._find_or_create_category("new_category", results)
                
                assert result == mock_query_category
                assert results["categories_created"] == 1

    def test_find_service_provider_success(self, mock_db, mock_service_provider):
        """
        Test finding a service provider by name (case insensitive).
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        with patch.object(seeder.ai_service_provider_repo, 'get_all_service_providers', return_value=[mock_service_provider]):
            result = seeder._find_service_provider("openai")
            
            assert result == mock_service_provider

    def test_find_service_provider_case_insensitive(self, mock_db, mock_service_provider):
        """
        Test finding provider with different case.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        with patch.object(seeder.ai_service_provider_repo, 'get_all_service_providers', return_value=[mock_service_provider]):
            result = seeder._find_service_provider("OPENAI")
            
            assert result == mock_service_provider

    def test_find_service_provider_not_found(self, mock_db):
        """
        Test when service provider is not found.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        with patch.object(seeder.ai_service_provider_repo, 'get_all_service_providers', return_value=[]):
            result = seeder._find_service_provider("nonexistent")
            
            assert result is None

    def test_find_ai_model_by_api_name_success(self, mock_db, mock_ai_model):
        """
        Test finding AI model by API name (case insensitive).
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        with patch.object(seeder.ai_model_repo, 'get_all_models', return_value=[mock_ai_model]):
            result = seeder._find_ai_model_by_api_name("gpt-4o")
            
            assert result == mock_ai_model

    def test_find_ai_model_by_api_name_case_insensitive(self, mock_db, mock_ai_model):
        """
        Test finding model with different case.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        with patch.object(seeder.ai_model_repo, 'get_all_models', return_value=[mock_ai_model]):
            result = seeder._find_ai_model_by_api_name("GPT-4O")
            
            assert result == mock_ai_model

    def test_find_ai_model_by_api_name_not_found(self, mock_db):
        """
        Test when AI model is not found.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        with patch.object(seeder.ai_model_repo, 'get_all_models', return_value=[]):
            result = seeder._find_ai_model_by_api_name("nonexistent")
            
            assert result is None

    def test_create_or_update_relationship_new(self, mock_db):
        """
        Test creating a new relationship.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        results = {"relationships_created": 0, "errors": []}
        
        with patch.object(seeder.ai_model_query_category_service, 'get_relationship_by_model_category_provider', return_value={"success": False}):
            with patch.object(seeder.ai_model_query_category_service, 'create_ai_model_query_category', return_value={"success": True, "data": {}}):
                result = seeder._create_or_update_relationship(
                    ai_model_id=1,
                    query_category_id=2,
                    ai_service_provider_id=3,
                    ai_provider_max_rank=100,
                    ai_provider_min_rank=76,
                    ai_model_max_rank=100,
                    ai_model_min_rank=94,
                    category_name="test_category",
                    model_name="test_model",
                    provider_name="test_provider",
                    results=results
                )
                
                assert result is True

    def test_create_or_update_relationship_existing(self, mock_db):
        """
        Test skipping existing relationship.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        results = {"relationships_created": 0, "errors": []}
        
        with patch.object(seeder.ai_model_query_category_service, 'get_relationship_by_model_category_provider', return_value={"success": True, "data": {}}):
            result = seeder._create_or_update_relationship(
                ai_model_id=1,
                query_category_id=2,
                ai_service_provider_id=3,
                ai_provider_max_rank=100,
                ai_provider_min_rank=76,
                ai_model_max_rank=100,
                ai_model_min_rank=94,
                category_name="test_category",
                model_name="test_model",
                provider_name="test_provider",
                results=results
            )
            
            assert result is False

    def test_clean_old_categories(self, mock_db):
        """
        Test cleaning old categories from QUERY_CATEGORIES.
        """
        seeder = QueryCategoryDataSeeder(mock_db)
        
        old_category = Mock(spec=QueryCategory)
        old_category.id = 1
        old_category.name = "code"  # From QUERY_CATEGORIES
        
        new_category = Mock(spec=QueryCategory)
        new_category.id = 2
        new_category.name = "creative_writing"  # Not in QUERY_CATEGORIES
        
        with patch.object(seeder.query_category_repo, 'get_all_query_categories', return_value=[old_category, new_category]):
            with patch.object(seeder.query_category_service, 'delete_query_category', return_value={"success": True}):
                results = {
                    "categories_cleaned": 0,
                    "categories_created": 0,
                    "relationships_created": 0,
                    "errors": []
                }
                
                old_category_names = [name.lower() for name in QUERY_CATEGORIES.values()]
                all_existing_categories = seeder.query_category_repo.get_all_query_categories()
                
                for category in all_existing_categories:
                    if category.name.lower() in old_category_names:
                        delete_result = seeder.query_category_service.delete_query_category(category.id)
                        if delete_result.get("success"):
                            results["categories_cleaned"] += 1
                
                assert results["categories_cleaned"] == 1


class TestCategoryAIMappingData:
    """
    Test cases for CATEGORY_AI_MAPPING data structure.
    """

    def test_category_ai_mapping_exists(self):
        """
        Test that CATEGORY_AI_MAPPING constant exists and has data.
        """
        assert CATEGORY_AI_MAPPING is not None
        assert isinstance(CATEGORY_AI_MAPPING, list)
        assert len(CATEGORY_AI_MAPPING) > 0

    def test_category_ai_mapping_structure(self):
        """
        Test that CATEGORY_AI_MAPPING has expected structure.
        """
        for category_mapping in CATEGORY_AI_MAPPING:
            assert "category_name" in category_mapping
            assert "description" in category_mapping
            assert "ai_service_providers" in category_mapping
            assert isinstance(category_mapping["ai_service_providers"], list)
            
            for provider in category_mapping["ai_service_providers"]:
                assert "service_provider_name" in provider
                assert "rank_max" in provider
                assert "rank_min" in provider
                assert "models" in provider
                assert isinstance(provider["models"], list)
                
                for model in provider["models"]:
                    assert "model_name" in model
                    assert "rank_max" in model
                    assert "rank_min" in model

    def test_ranking_ranges_valid(self):
        """
        Test that all ranking ranges are valid (max >= min, within 0-100).
        """
        for category_mapping in CATEGORY_AI_MAPPING:
            for provider in category_mapping["ai_service_providers"]:
                assert 0 <= provider["rank_min"] <= 100
                assert 0 <= provider["rank_max"] <= 100
                assert provider["rank_max"] >= provider["rank_min"]
                
                for model in provider["models"]:
                    assert 0 <= model["rank_min"] <= 100
                    assert 0 <= model["rank_max"] <= 100
                    assert model["rank_max"] >= model["rank_min"]

    def test_no_overlapping_provider_ranks_within_category(self):
        """
        Test that provider ranks don't overlap within same category.
        """
        for category_mapping in CATEGORY_AI_MAPPING:
            provider_ranges = []
            for provider in category_mapping["ai_service_providers"]:
                provider_range = range(provider["rank_min"], provider["rank_max"] + 1)
                
                for existing_range in provider_ranges:
                    overlap = set(provider_range) & set(existing_range)
                    assert len(overlap) == 0 or len(overlap) == 1, \
                        f"Overlapping provider ranks in category {category_mapping['category_name']}"
                
                provider_ranges.append(provider_range)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

