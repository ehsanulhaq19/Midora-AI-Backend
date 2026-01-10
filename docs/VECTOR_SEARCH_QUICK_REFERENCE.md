# Vector Database Search - Quick Reference Guide

## Quick Start

### Basic Search
```python
from app.services.vector_database_service import vector_db_service

# Simple search
results = await vector_db_service.search_conversation_context(
    conversation_uuid="conv-123",
    query="machine learning"
)

for result in results:
    print(f"{result['relevance_score']:.0%} - {result['document'][:80]}")
```

## Common Patterns

### Pattern 1: Find Most Relevant Messages
```python
results = await vector_db_service.search_conversation_context(
    conversation_uuid=conv_id,
    query=user_query,
    top_k=5,
    min_relevance_score=0.7  # Only 70%+ relevant
)
```

### Pattern 2: Get Diverse Perspectives
```python
results = await vector_db_service.search_conversation_context(
    conversation_uuid=conv_id,
    query=user_query,
    top_k=5,
    diversity_factor=0.5  # Reduce duplicate perspectives
)
```

### Pattern 3: Filter by Message Type
```python
results = await vector_db_service.search_conversation_context(
    conversation_uuid=conv_id,
    query=user_query,
    top_k=5,
    content_types=["ai_response"]  # Only AI responses
)
```

### Pattern 4: Project Code Search
```python
results = await vector_db_service.search_project_context(
    project_uuid=proj_id,
    query="authentication",
    top_k=5,
    file_types=["python"]
)
```

## Parameter Reference

### Conversation Search
```python
search_conversation_context(
    conversation_uuid: str,              # Required: conversation ID
    query: str,                          # Required: search text
    top_k: Optional[int] = None,         # Results limit (default: 5)
    min_relevance_score: float = 0.0,    # Relevance filter (0.0-1.0)
    content_types: Optional[List[str]] = None,  # Filter: ["user_message", "ai_response"]
    diversity_factor: float = 0.0        # Diversity (0.0-1.0)
)
```

### Project Search
```python
search_project_context(
    project_uuid: str,                   # Required: project ID
    query: str,                          # Required: search text
    top_k: Optional[int] = None,         # Results limit (default: 5)
    min_relevance_score: float = 0.0,    # Relevance filter (0.0-1.0)
    file_types: Optional[List[str]] = None,    # Filter: ["python", "javascript", ...]
    diversity_factor: float = 0.0        # Diversity (0.0-1.0)
)
```

## Relevance Score Guide

| Score | Meaning | Use Case |
|-------|---------|----------|
| 0.9-1.0 | Highly Relevant | Exact matches |
| 0.7-0.9 | Very Relevant | Primary results |
| 0.5-0.7 | Relevant | Secondary results |
| 0.3-0.5 | Somewhat Relevant | Tertiary results |
| 0.0-0.3 | Weakly Relevant | Filter out |

## Configuration Recommendations

### High Precision (Few, Relevant Results)
```python
min_relevance_score=0.7,
top_k=3,
diversity_factor=0.0
```

### Balanced Search
```python
min_relevance_score=0.5,
top_k=5,
diversity_factor=0.3
```

### Broad Search (Many Results)
```python
min_relevance_score=0.0,
top_k=10,
diversity_factor=0.5
```

### Diverse Perspectives
```python
min_relevance_score=0.3,
top_k=8,
diversity_factor=0.7
```

## Response Format

```python
[
    {
        "id": "message_uuid",
        "distance": 0.15,                    # Vector distance (lower = more similar)
        "document": "Message content",       # The actual text
        "relevance_score": 0.85,             # Score (0.0-1.0, higher = better)
        "metadata": {
            "content_type": "ai_response",   # "user_message" or "ai_response"
            "message_id": 123,
            "conversation_id": 456,
            "created_at": "2024-01-01T10:00:00Z"
        }
    },
    # ... more results
]
```

## Error Handling

### Empty Query
```python
if not query.strip():
    return []  # Returns empty list
```

### No Results
```python
results = await search_conversation_context(...)
if not results:
    logger.warning(f"No results for query: {query}")
    # Handle no results case
```

### Vector DB Error
```python
try:
    results = await search_conversation_context(...)
except Exception as e:
    logger.error(f"Search failed: {e}")
    return []
```

## Common Mistakes to Avoid

❌ **Don't:** Set min_relevance_score too high
```python
# Bad: Will return no results
min_relevance_score=0.99
```

✅ **Do:** Use reasonable thresholds
```python
# Good: Returns quality results
min_relevance_score=0.5
```

---

❌ **Don't:** Use diversity_factor when precision is critical
```python
# Bad: May exclude highly relevant duplicates
diversity_factor=0.9
```

✅ **Do:** Use diversity_factor for varied results
```python
# Good: Returns different perspectives
diversity_factor=0.3
```

---

❌ **Don't:** Ignore empty results
```python
# Bad: May crash on empty list
first_result = results[0]
```

✅ **Do:** Check for empty results
```python
# Good: Safe handling
if results:
    first_result = results[0]
```

## Performance Tips

### Tip 1: Limit Results Appropriately
```python
# For UI display
top_k=5

# For processing
top_k=10
```

### Tip 2: Use Filters Early
```python
# Good: Filters applied during search
content_types=["ai_response"]

# Not good: Filter after search in application code
```

### Tip 3: Consider Diversity for Large Result Sets
```python
# Good: Prevents similar results
top_k=10,
diversity_factor=0.3
```

## Integration Examples

### With ConversationEmbeddingService
```python
from app.services.conversation_embedding_service import ConversationEmbeddingService

service = ConversationEmbeddingService(db)
results = await service.search_conversation_context(
    conversation_uuid=conv_uuid,
    query=query,
    min_relevance_score=0.6
)
```

### With SearchContextRepository
```python
from app.repositories.search_context_repository import SearchContextRepository

repo = SearchContextRepository(db)
embeddings = repo.get_conversation_embeddings_by_query(
    conversation_id=conv_id,
    content_types=["user_message"]
)
```

### In API Response
```python
from app.utils.response_handler import create_success_response

results = await vector_db_service.search_conversation_context(...)
return create_success_response({
    "results": results,
    "count": len(results),
    "query": query
})
```

## Debugging

### Check Result Relevance
```python
results = await search_conversation_context(...)
avg_relevance = sum(r["relevance_score"] for r in results) / len(results)
print(f"Average relevance: {avg_relevance:.2%}")
```

### Verify Filter Effectiveness
```python
# Before filter
all_results = await search_conversation_context(
    conversation_uuid=conv_id,
    query=query,
    min_relevance_score=0.0
)

# After filter
filtered_results = await search_conversation_context(
    conversation_uuid=conv_id,
    query=query,
    min_relevance_score=0.6
)

print(f"Filtered {len(all_results)} to {len(filtered_results)} results")
```

### Check Content Types
```python
for result in results:
    content_type = result["metadata"]["content_type"]
    print(f"{content_type}: {result['relevance_score']:.0%}")
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| No results | Lower min_relevance_score, check query quality |
| Low relevance scores | Check embedding model, review query semantics |
| Duplicate results | Increase diversity_factor |
| Too many results | Reduce top_k, increase min_relevance_score |
| Slow search | Reduce top_k, add content_types filter |

## API Endpoint Integration

Once REST API endpoint is created:

```bash
# Example endpoint
GET /api/v1/conversations/{conversation_uuid}/search

# Query parameters
?query=machine+learning
&top_k=5
&min_relevance_score=0.5
&content_types=ai_response
&diversity_factor=0.3
```

## Testing

```bash
# Run all search tests
pytest test/unit/test_vector_search_enhancement.py -v

# Run specific test
pytest test/unit/test_vector_search_enhancement.py::TestVectorSearchEnhancement::test_normalize_relevance_scores_converts_distances_correctly -v
```

## References

- Full Documentation: `docs/ENHANCED_VECTOR_SEARCH.md`
- Implementation Summary: `SEARCH_ENHANCEMENT_SUMMARY.md`
- Source Code: `app/services/vector_database_service.py`
- Repository: `app/repositories/search_context_repository.py`
- Tests: `test/unit/test_vector_search_enhancement.py`
- Error Constants: `app/constants/error_types.py`
- Error Messages: `app/constants/error_messages.py`

---

**Last Updated:** 2024-01-10
**Version:** 1.0

