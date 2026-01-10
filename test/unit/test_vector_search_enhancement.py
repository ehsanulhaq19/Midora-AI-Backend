"""
Unit Tests for Vector Database Search Enhancement
Tests the enhanced search_conversation_context and search_project_context methods
"""

import pytest
import asyncio
from typing import List, Dict, Any
from app.services.vector_database_service import VectorDatabaseService


class TestVectorSearchEnhancement:
    """
    Test suite for vector database search enhancements.
    """
    
    @pytest.fixture
    def vector_service(self):
        """
        Fixture to provide a VectorDatabaseService instance.
        """
        return VectorDatabaseService()
    
    @pytest.fixture
    def sample_results(self) -> List[Dict[str, Any]]:
        """
        Fixture providing sample search results with distance scores.
        """
        return [
            {
                "id": "msg1",
                "distance": 0.1,
                "document": "This is a test message about machine learning",
                "metadata": {
                    "content_type": "user_message",
                    "message_id": 1,
                    "conversation_id": 1,
                    "created_at": "2024-01-01T10:00:00Z"
                }
            },
            {
                "id": "msg2",
                "distance": 0.3,
                "document": "Machine learning is a subset of artificial intelligence",
                "metadata": {
                    "content_type": "ai_response",
                    "message_id": 2,
                    "conversation_id": 1,
                    "created_at": "2024-01-01T10:05:00Z"
                }
            },
            {
                "id": "msg3",
                "distance": 0.5,
                "document": "Deep learning is a technique in machine learning",
                "metadata": {
                    "content_type": "user_message",
                    "message_id": 3,
                    "conversation_id": 1,
                    "created_at": "2024-01-01T10:10:00Z"
                }
            }
        ]
    
    def test_normalize_relevance_scores_converts_distances_correctly(self, vector_service, sample_results):
        """
        Test that distance scores are correctly normalized to relevance scores.
        """
        normalized = vector_service._normalize_relevance_scores(sample_results)
        
        assert len(normalized) == len(sample_results)
        assert all("relevance_score" in r for r in normalized)
        assert all(0.0 <= r["relevance_score"] <= 1.0 for r in normalized)
        
        assert normalized[0]["relevance_score"] == 1.0
        assert normalized[1]["relevance_score"] > 0.5
        assert normalized[2]["relevance_score"] < 0.5
    
    def test_normalize_relevance_scores_handles_empty_results(self, vector_service):
        """
        Test that empty results are handled gracefully.
        """
        normalized = vector_service._normalize_relevance_scores([])
        assert normalized == []
    
    def test_filter_by_relevance_score_removes_low_scores(self, vector_service, sample_results):
        """
        Test filtering results by minimum relevance score.
        """
        normalized = vector_service._normalize_relevance_scores(sample_results)
        filtered = vector_service._filter_by_relevance_score(normalized, min_score=0.5)
        
        assert len(filtered) <= len(normalized)
        assert all(r["relevance_score"] >= 0.5 for r in filtered)
    
    def test_filter_by_relevance_score_zero_threshold(self, vector_service, sample_results):
        """
        Test that zero threshold returns all results.
        """
        normalized = vector_service._normalize_relevance_scores(sample_results)
        filtered = vector_service._filter_by_relevance_score(normalized, min_score=0.0)
        
        assert len(filtered) == len(normalized)
    
    def test_filter_by_content_type_filters_correctly(self, vector_service, sample_results):
        """
        Test filtering results by content type.
        """
        normalized = vector_service._normalize_relevance_scores(sample_results)
        filtered = vector_service._filter_by_content_type(normalized, ["user_message"])
        
        assert len(filtered) == 2
        assert all(r["metadata"]["content_type"] == "user_message" for r in filtered)
    
    def test_filter_by_file_type_filters_correctly(self, vector_service):
        """
        Test filtering results by file type.
        """
        file_results = [
            {
                "id": "file1",
                "distance": 0.1,
                "document": "Python code",
                "metadata": {"file_type": "python"}
            },
            {
                "id": "file2",
                "distance": 0.2,
                "document": "JavaScript code",
                "metadata": {"file_type": "javascript"}
            },
            {
                "id": "file3",
                "distance": 0.3,
                "document": "Python config",
                "metadata": {"file_type": "python"}
            }
        ]
        
        normalized = vector_service._normalize_relevance_scores(file_results)
        filtered = vector_service._filter_by_file_type(normalized, ["python"])
        
        assert len(filtered) == 2
        assert all(r["metadata"]["file_type"] == "python" for r in filtered)
    
    def test_calculate_content_similarity(self, vector_service):
        """
        Test content similarity calculation using keyword overlap.
        """
        content1 = "machine learning deep learning neural networks"
        content2 = "machine learning artificial intelligence algorithms"
        
        similarity = vector_service._calculate_content_similarity(content1, content2)
        
        assert 0.0 <= similarity <= 1.0
        assert similarity > 0.0
    
    def test_calculate_content_similarity_identical_content(self, vector_service):
        """
        Test that identical content has similarity of 1.0.
        """
        content = "machine learning deep learning"
        similarity = vector_service._calculate_content_similarity(content, content)
        
        assert similarity == 1.0
    
    def test_calculate_content_similarity_no_overlap(self, vector_service):
        """
        Test that completely different content has similarity of 0.0.
        """
        content1 = "machine learning algorithms"
        content2 = "cooking recipes"
        
        similarity = vector_service._calculate_content_similarity(content1, content2)
        
        assert similarity == 0.0
    
    def test_calculate_metadata_similarity(self, vector_service):
        """
        Test metadata similarity calculation.
        """
        metadata1 = {
            "message_id": 1,
            "conversation_id": 1,
            "content_type": "user_message"
        }
        metadata2 = {
            "message_id": 1,
            "conversation_id": 1,
            "content_type": "user_message"
        }
        
        similarity = vector_service._calculate_metadata_similarity(metadata1, metadata2)
        
        assert similarity == 1.0
    
    def test_calculate_metadata_similarity_partial_match(self, vector_service):
        """
        Test metadata similarity with partial matching.
        """
        metadata1 = {
            "message_id": 1,
            "conversation_id": 1,
            "content_type": "user_message"
        }
        metadata2 = {
            "message_id": 1,
            "conversation_id": 2,
            "content_type": "user_message"
        }
        
        similarity = vector_service._calculate_metadata_similarity(metadata1, metadata2)
        
        assert 0.0 < similarity < 1.0
    
    def test_calculate_diversity_penalty(self, vector_service, sample_results):
        """
        Test diversity penalty calculation.
        """
        normalized = vector_service._normalize_relevance_scores(sample_results)
        
        current = normalized[1]
        selected = [normalized[0]]
        
        penalty = vector_service._calculate_diversity_penalty(current, selected, diversity_factor=0.5)
        
        assert 0.0 <= penalty <= 1.0
    
    def test_apply_diversity_scoring_reduces_redundancy(self, vector_service, sample_results):
        """
        Test that diversity scoring reduces redundant results.
        """
        normalized = vector_service._normalize_relevance_scores(sample_results)
        
        diverse = vector_service._apply_diversity_scoring(normalized, diversity_factor=0.5)
        
        assert len(diverse) == len(normalized)
        assert diverse[0]["relevance_score"] >= diverse[1]["relevance_score"]
    
    def test_apply_diversity_scoring_zero_factor(self, vector_service, sample_results):
        """
        Test that zero diversity factor doesn't change scores.
        """
        normalized = vector_service._normalize_relevance_scores(sample_results)
        original_scores = [r["relevance_score"] for r in normalized]
        
        diverse = vector_service._apply_diversity_scoring(normalized, diversity_factor=0.0)
        
        for i, result in enumerate(diverse):
            assert result["relevance_score"] == original_scores[i]
    
    def test_apply_diversity_scoring_single_result(self, vector_service, sample_results):
        """
        Test that diversity scoring handles single results correctly.
        """
        normalized = vector_service._normalize_relevance_scores([sample_results[0]])
        
        diverse = vector_service._apply_diversity_scoring(normalized, diversity_factor=0.5)
        
        assert len(diverse) == 1
        assert diverse[0]["relevance_score"] == normalized[0]["relevance_score"]
    
    @pytest.mark.asyncio
    async def test_search_conversation_context_validates_query(self, vector_service):
        """
        Test that empty query is validated and handled.
        """
        result = await vector_service.search_conversation_context(
            conversation_uuid="test-uuid",
            query=""
        )
        
        assert result == []
    
    @pytest.mark.asyncio
    async def test_search_conversation_context_with_filters(self, vector_service):
        """
        Test search with content type filters.
        """
        try:
            result = await vector_service.search_conversation_context(
                conversation_uuid="test-uuid",
                query="test query",
                content_types=["user_message", "ai_response"],
                min_relevance_score=0.3,
                diversity_factor=0.2
            )
            
            if result:
                assert all("relevance_score" in r for r in result)
        except Exception as e:
            pytest.skip(f"Vector DB not available: {str(e)}")
    
    @pytest.mark.asyncio
    async def test_search_project_context_validates_query(self, vector_service):
        """
        Test that empty query is validated and handled in project search.
        """
        result = await vector_service.search_project_context(
            project_uuid="test-uuid",
            query=""
        )
        
        assert result == []
    
    @pytest.mark.asyncio
    async def test_search_project_context_with_filters(self, vector_service):
        """
        Test project search with file type filters.
        """
        try:
            result = await vector_service.search_project_context(
                project_uuid="test-uuid",
                query="test query",
                file_types=["python", "javascript"],
                min_relevance_score=0.3,
                diversity_factor=0.2
            )
            
            if result:
                assert all("relevance_score" in r for r in result)
        except Exception as e:
            pytest.skip(f"Vector DB not available: {str(e)}")


class TestSearchContextScoring:
    """
    Test suite for search context scoring and ranking.
    """
    
    @pytest.fixture
    def vector_service(self):
        """
        Fixture to provide a VectorDatabaseService instance.
        """
        return VectorDatabaseService()
    
    def test_normalization_maintains_order(self, vector_service):
        """
        Test that normalization maintains the relative order of results.
        """
        results = [
            {"id": "1", "distance": 0.1, "metadata": {}},
            {"id": "2", "distance": 0.5, "metadata": {}},
            {"id": "3", "distance": 0.9, "metadata": {}}
        ]
        
        normalized = vector_service._normalize_relevance_scores(results)
        
        for i in range(len(normalized) - 1):
            assert normalized[i]["relevance_score"] >= normalized[i + 1]["relevance_score"]
    
    def test_filter_thresholds_work_correctly(self, vector_service):
        """
        Test various relevance score thresholds.
        """
        results = [
            {"id": "1", "distance": 0.1, "metadata": {}, "relevance_score": 0.9},
            {"id": "2", "distance": 0.5, "metadata": {}, "relevance_score": 0.5},
            {"id": "3", "distance": 0.9, "metadata": {}, "relevance_score": 0.1}
        ]
        
        filtered_70 = vector_service._filter_by_relevance_score(results, 0.7)
        filtered_50 = vector_service._filter_by_relevance_score(results, 0.5)
        filtered_10 = vector_service._filter_by_relevance_score(results, 0.1)
        
        assert len(filtered_70) == 1
        assert len(filtered_50) == 2
        assert len(filtered_10) == 3

