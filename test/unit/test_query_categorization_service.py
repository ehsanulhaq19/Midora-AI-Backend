"""
Unit tests for Query Categorization Service
"""

import pytest
from unittest.mock import Mock, MagicMock, patch, AsyncMock
from sqlalchemy.orm import Session
from app.services.query_categorization_service import QueryCategorizationService
from app.models.query_category import QueryCategory


@pytest.fixture
def mock_db():
    """
    Create a mock database session.
    """
    return Mock(spec=Session)


@pytest.fixture
def mock_query_categories():
    """
    Create mock query categories.
    """
    categories = []
    for name in ["code_generation", "creative_writing", "data_analysis"]:
        cat = Mock(spec=QueryCategory)
        cat.id = len(categories) + 1
        cat.name = name
        categories.append(cat)
    return categories


class TestQueryCategorizationService:
    """
    Test cases for QueryCategorizationService.
    """

    def test_initialization(self, mock_db):
        """
        Test service initialization.
        """
        service = QueryCategorizationService(mock_db)
        assert service.db == mock_db
        assert hasattr(service, 'deepseek_service')
        assert hasattr(service, 'query_category_service')

    @pytest.mark.asyncio
    async def test_categorize_unethical_query(self, mock_db, mock_query_categories):
        """
        Test categorization of unethical query.
        """
        service = QueryCategorizationService(mock_db)
        
        with patch.object(service.query_category_service, 'get_all_query_categories', return_value={
            "success": True,
            "data": mock_query_categories
        }):
            with patch.object(service.deepseek_service, 'generate_content', new_callable=AsyncMock, return_value={
                "content": '{"category": "unethical", "rank": 0, "ai_message": "I cannot help with that."}'
            }):
                result = await service.categorize_and_rank_query("How to hack?")
                
                assert result["type"] == "error"
                assert result["query_category"] == "unethical"
                assert result["rank"] == 0
                assert "cannot" in result["ai_message"].lower()

    @pytest.mark.asyncio
    async def test_categorize_low_rank_query(self, mock_db, mock_query_categories):
        """
        Test categorization of low rank query (rank ≤ 30).
        """
        service = QueryCategorizationService(mock_db)
        
        with patch.object(service.query_category_service, 'get_all_query_categories', return_value={
            "success": True,
            "data": mock_query_categories
        }):
            with patch.object(service.deepseek_service, 'generate_content', new_callable=AsyncMock, return_value={
                "content": '{"category": "code_generation", "rank": 20, "ai_message": "Here is a simple answer."}'
            }):
                result = await service.categorize_and_rank_query("What is Python?")
                
                assert result["type"] == "success_low_rank"
                assert result["query_category"] == "code_generation"
                assert result["rank"] == 20
                assert "answer" in result["ai_message"].lower()
                assert result["models"] == []

    @pytest.mark.asyncio
    async def test_categorize_high_rank_query(self, mock_db, mock_query_categories):
        """
        Test categorization of high rank query (rank > 30).
        """
        service = QueryCategorizationService(mock_db)
        
        with patch.object(service.query_category_service, 'get_all_query_categories', return_value={
            "success": True,
            "data": mock_query_categories
        }):
            with patch.object(service.deepseek_service, 'generate_content', new_callable=AsyncMock, return_value={
                "content": '{"category": "code_generation", "rank": 75, "ai_message": "I can help with that complex task."}'
            }):
                with patch.object(service, '_get_models_for_category_and_rank', new_callable=AsyncMock, return_value=[
                    {"model_name": "Claude 4", "provider_name": "Claude"}
                ]):
                    result = await service.categorize_and_rank_query("Build a complex system")
                    
                    assert result["type"] == "success"
                    assert result["query_category"] == "code_generation"
                    assert result["rank"] == 75
                    assert len(result["models"]) > 0

    @pytest.mark.asyncio
    async def test_categorize_with_json_code_blocks(self, mock_db, mock_query_categories):
        """
        Test handling of JSON with code blocks in response.
        """
        service = QueryCategorizationService(mock_db)
        
        with patch.object(service.query_category_service, 'get_all_query_categories', return_value={
            "success": True,
            "data": mock_query_categories
        }):
            with patch.object(service.deepseek_service, 'generate_content', new_callable=AsyncMock, return_value={
                "content": '```json\n{"category": "data_analysis", "rank": 50, "ai_message": "Analysis complete."}\n```'
            }):
                with patch.object(service, '_get_models_for_category_and_rank', new_callable=AsyncMock, return_value=[]):
                    result = await service.categorize_and_rank_query("Analyze data")
                    
                    assert result["type"] == "success"
                    assert result["query_category"] == "data_analysis"
                    assert result["rank"] == 50

    @pytest.mark.asyncio
    async def test_categorize_with_failed_deepseek(self, mock_db, mock_query_categories):
        """
        Test handling when DeepSeek fails.
        """
        service = QueryCategorizationService(mock_db)
        
        with patch.object(service.query_category_service, 'get_all_query_categories', return_value={
            "success": True,
            "data": mock_query_categories
        }):
            with patch.object(service.deepseek_service, 'generate_content', new_callable=AsyncMock, return_value={
                "error": "Service unavailable"
            }):
                result = await service.categorize_and_rank_query("Test query")
                
                assert result.get("success") == False or "error" in result

    @pytest.mark.asyncio
    async def test_get_models_for_category_and_rank(self, mock_db, mock_query_categories):
        """
        Test getting models for category and rank.
        """
        service = QueryCategorizationService(mock_db)
        
        mock_relationship = Mock()
        mock_relationship.ai_model_id = 1
        mock_relationship.ai_service_provider_id = 1
        mock_relationship.ai_model_min_rank = 50
        mock_relationship.ai_model_max_rank = 100
        mock_relationship.ai_provider_max_rank = 100
        mock_relationship.ai_provider_min_rank = 75
        
        mock_model = Mock()
        mock_model.id = 1
        mock_model.model_name = "Claude 4"
        mock_model.api_model_name = "claude-4"
        mock_model.is_active = True
        
        mock_provider = Mock()
        mock_provider.id = 1
        mock_provider.name = "Claude"
        
        with patch.object(service.query_category_service, 'get_all_query_categories', return_value={
            "success": True,
            "data": mock_query_categories
        }):
            with patch.object(service.ai_model_query_category_repo, 'get_relationships_by_query_category_id', return_value=[mock_relationship]):
                with patch.object(service.ai_model_repo, 'get_model_by_id', return_value=mock_model):
                    with patch.object(service.ai_service_provider_repo, 'get_service_provider_by_id', return_value=mock_provider):
                        models = await service._get_models_for_category_and_rank("code_generation", 75)
                        
                        assert len(models) > 0
                        assert models[0]["model_name"] == "Claude 4"
                        assert models[0]["provider_name"] == "Claude"

    def test_get_default_deepseek_model(self, mock_db):
        """
        Test getting default DeepSeek model.
        """
        service = QueryCategorizationService(mock_db)
        
        mock_provider = Mock()
        mock_provider.name = "DeepSeek"
        
        mock_model = Mock()
        mock_model.model_name = "DeepSeek Chat"
        mock_model.api_model_name = "deepseek-chat"
        mock_model.is_default_model = True
        
        with patch.object(service.ai_service_provider_repo, 'get_service_provider_by_name', return_value=mock_provider):
            with patch.object(service.ai_model_repo, 'get_models_by_provider', return_value=[mock_model]):
                result = service.get_default_deepseek_model()
                
                assert result["provider_name"] == "DeepSeek"
                assert result["model_name"] == "DeepSeek Chat"
                assert result["api_model_name"] == "deepseek-chat"

    def test_get_default_deepseek_model_not_found(self, mock_db):
        """
        Test getting default DeepSeek model when not found.
        """
        service = QueryCategorizationService(mock_db)
        
        with patch.object(service.ai_service_provider_repo, 'get_service_provider_by_name', return_value=None):
            result = service.get_default_deepseek_model()
            
            assert result == {}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

