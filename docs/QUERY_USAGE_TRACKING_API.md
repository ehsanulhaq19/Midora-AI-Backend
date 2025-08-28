# Query Usage Tracking API Documentation

## Overview

The Query Usage Tracking system provides comprehensive monitoring and analytics for AI content generation requests. It tracks token usage, calculates Standard Messages (SM) and Ultra-Premium Messages (UPM), and maintains detailed records of AI interactions for billing and usage analysis.

## Features

- **Token Counting**: Accurate token calculation for input and output content
- **SM/UPM Calculation**: Automatic calculation of Standard and Ultra-Premium message counts
- **Status Tracking**: Track request status (Pending, Success, Failure, Declined)
- **User Analytics**: Detailed usage statistics and paginated history
- **Integration**: Seamless integration with AI content generation

## Database Schema

### QueryUsage Model

```sql
CREATE TABLE query_usage (
    id SERIAL PRIMARY KEY,
    uuid VARCHAR(36) UNIQUE NOT NULL,
    user_id VARCHAR(36) NOT NULL REFERENCES users(uuid),
    input_message_id VARCHAR(36) REFERENCES messages(uuid),
    output_message_id VARCHAR(36) REFERENCES messages(uuid),
    input_tokens_count SMALLINT NOT NULL DEFAULT 0,
    output_tokens_count SMALLINT NOT NULL DEFAULT 0,
    status SMALLINT NOT NULL DEFAULT 0,
    selected_model VARCHAR,
    selected_provider VARCHAR,
    query_category VARCHAR,
    model_selection_type SMALLINT NOT NULL DEFAULT 0,
    sm_count FLOAT NOT NULL DEFAULT 0.0,
    upm_count FLOAT NOT NULL DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE
);
```

### Status Constants

- `0`: Pending
- `1`: Success
- `2`: Failure
- `3`: Declined

### Model Selection Type Constants

- `0`: Auto model selection
- `1`: Manual model selection

## Token Calculation Logic

### Standard Message (SM) and Ultra-Premium Message (UPM) Calculation

- **1 Standard Message (SM)**: 500 tokens
- **1 Ultra-Premium Message (UPM)**: 5,000 tokens

### Calculation Rules

1. **If total tokens < 5,000**:
   - SM count = total_tokens / 500
   - UPM count = 0

2. **If total tokens ≥ 5,000**:
   - Remainder for SM = total_tokens % 5000
   - UPM count = (total_tokens - remainder_for_sm) / 5000
   - SM count = remainder_for_sm / 500

### Examples

- **1,700 tokens**: SM = 3.4, UPM = 0
- **400 tokens**: SM = 0.8, UPM = 0
- **17,050 tokens**: SM = 4.1, UPM = 3

## API Endpoints

### 1. Get User Query Usage Records

**Endpoint**: `GET /v1/query-usage/user/{user_uuid}`

**Description**: Retrieve paginated query usage records for a specific user.

**Authentication**: Required (User or Admin)

**Authorization**: Users can only access their own records, admins can access any user's records.

**Parameters**:
- `user_uuid` (path): Encoded user UUID
- `page` (query): Page number (1-based, default: 1)
- `limit` (query): Records per page (1-100, default: 20)

**Response**:
```json
{
  "success": true,
  "data": [
    {
      "uuid": "encoded-uuid",
      "user_id": "user-uuid",
      "input_message_id": "message-uuid",
      "output_message_id": "message-uuid",
      "input_tokens_count": 150,
      "output_tokens_count": 300,
      "status": "success",
      "selected_model": "gpt-3.5-turbo",
      "selected_provider": "OpenAI",
      "query_category": "general",
      "model_selection_type": "auto",
      "sm_count": 0.9,
      "upm_count": 0.0,
      "created_at": "2024-01-01T12:00:00Z",
      "updated_at": "2024-01-01T12:00:00Z"
    }
  ],
  "total": 50,
  "page": 1,
  "limit": 20,
  "total_pages": 3,
  "message": "Retrieved 20 query usage records for user"
}
```

### 2. Get User Query Usage Statistics

**Endpoint**: `GET /v1/query-usage/user/{user_uuid}/statistics`

**Description**: Retrieve comprehensive usage statistics for a specific user.

**Authentication**: Required (User or Admin)

**Authorization**: Users can only access their own statistics, admins can access any user's statistics.

**Parameters**:
- `user_uuid` (path): Encoded user UUID

**Response**:
```json
{
  "success": true,
  "data": {
    "total_queries": 150,
    "successful_queries": 140,
    "failed_queries": 8,
    "declined_queries": 2,
    "total_input_tokens": 15000,
    "total_output_tokens": 45000,
    "total_sm_count": 120.5,
    "total_upm_count": 12.0,
    "average_tokens_per_query": 400.0
  },
  "message": "Retrieved statistics for 150 query usage records"
}
```

## Integration with AI Content Generation

The query usage tracking is automatically integrated into the AI content generation endpoint (`POST /ai/generate`). The system:

1. **Tracks Input**: Records user query and input token count
2. **Tracks Output**: Records AI response and output token count
3. **Calculates Usage**: Determines SM/UPM counts based on total tokens
4. **Records Metadata**: Stores model, provider, category, and status information
5. **Links Messages**: Associates with input and output message UUIDs

### Status Determination

- **Success**: AI content generated successfully
- **Failure**: AI service error or content generation failed
- **Declined**: Unethical content detected

## Error Handling

### Common Error Responses

```json
{
  "success": false,
  "error": {
    "type": "ERROR_TYPE",
    "message": "Error description",
    "status_code": 400,
    "error_id": "ERROR_ID"
  }
}
```

### Error Types

- `QUERY_USAGE_NOT_FOUND`: Requested query usage record not found
- `QUERY_USAGE_CREATION_FAILED`: Failed to create query usage record
- `QUERY_USAGE_UPDATE_FAILED`: Failed to update query usage record
- `QUERY_USAGE_DELETION_FAILED`: Failed to delete query usage record
- `UNAUTHORIZED`: Authentication required
- `DATA_ACCESS_DENIED`: User cannot access requested data

## Usage Examples

### Python Client Example

```python
import requests

# Get user query usage records
def get_user_query_usages(user_uuid, token, page=1, limit=20):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"/v1/query-usage/user/{user_uuid}",
        headers=headers,
        params={"page": page, "limit": limit}
    )
    return response.json()

# Get user statistics
def get_user_statistics(user_uuid, token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"/v1/query-usage/user/{user_uuid}/statistics",
        headers=headers
    )
    return response.json()
```

### JavaScript Client Example

```javascript
// Get user query usage records
async function getUserQueryUsages(userUuid, token, page = 1, limit = 20) {
    const response = await fetch(
        `/v1/query-usage/user/${userUuid}?page=${page}&limit=${limit}`,
        {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        }
    );
    return await response.json();
}

// Get user statistics
async function getUserStatistics(userUuid, token) {
    const response = await fetch(
        `/v1/query-usage/user/${userUuid}/statistics`,
        {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        }
    );
    return await response.json();
}
```

## Business Logic

### Token Counting

The system uses the `tiktoken` library for accurate token counting:

```python
def _count_tokens(self, text: str, model: str = "gpt-3.5-turbo") -> int:
    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except Exception:
        # Fallback to approximate count (4 chars per token)
        return len(text) // 4
```

### SM/UPM Calculation

```python
def _calculate_sm_upm_counts(self, total_tokens: int) -> Dict[str, float]:
    if total_tokens < 5000:
        sm_count = total_tokens / 500.0
        upm_count = 0.0
    else:
        remainder_for_sm = total_tokens % 5000
        upm_count = (total_tokens - remainder_for_sm) / 5000.0
        sm_count = remainder_for_sm / 500.0
    
    return {
        "sm_count": round(sm_count, 2),
        "upm_count": round(upm_count, 2)
    }
```

## Security Considerations

### Authentication and Authorization

- All endpoints require valid JWT authentication
- Users can only access their own query usage data
- Admins have access to all user data
- UUID encoding provides additional security layer

### Data Privacy

- Original UUIDs are never exposed in API responses
- Encoded UUIDs are used for all external identifiers
- Sensitive token information is stored securely

## Performance Considerations

### Database Optimization

- Indexed fields: `uuid`, `user_id`, `created_at`, `status`
- Pagination support for large datasets
- Efficient queries with proper filtering

### Token Counting

- Uses optimized `tiktoken` library for fast token counting
- Fallback mechanism for unsupported models
- Cached encoding objects for repeated operations

## Monitoring and Analytics

### Key Metrics

- **Total Queries**: Overall usage volume
- **Success Rate**: Percentage of successful generations
- **Token Efficiency**: Average tokens per query
- **SM/UPM Distribution**: Usage pattern analysis
- **Provider Usage**: Model and provider preferences

### Usage Patterns

- **Peak Usage Times**: Identify high-traffic periods
- **User Behavior**: Individual usage patterns
- **Model Performance**: Success rates by model/provider
- **Cost Analysis**: SM/UPM consumption trends

## Testing

### Unit Tests

```python
def test_token_calculation():
    service = QueryUsageService(db)
    tokens = service._count_tokens("Hello world")
    assert tokens > 0

def test_sm_upm_calculation():
    service = QueryUsageService(db)
    result = service._calculate_sm_upm_counts(1700)
    assert result["sm_count"] == 3.4
    assert result["upm_count"] == 0.0
```

### Integration Tests

```python
def test_query_usage_creation():
    # Test complete flow from AI generation to usage tracking
    pass

def test_user_statistics():
    # Test statistics calculation and retrieval
    pass
```

## Future Enhancements

### Planned Features

1. **Real-time Analytics**: Live usage dashboards
2. **Cost Projections**: Usage forecasting and billing estimates
3. **Usage Alerts**: Threshold-based notifications
4. **Advanced Filtering**: Date ranges, status filters, model filters
5. **Export Functionality**: CSV/JSON export capabilities
6. **Bulk Operations**: Batch processing for large datasets

### Scalability Improvements

1. **Caching**: Redis-based caching for frequently accessed data
2. **Background Processing**: Async token counting for high-volume scenarios
3. **Database Partitioning**: Time-based partitioning for large datasets
4. **API Rate Limiting**: Usage-based rate limiting

## Conclusion

The Query Usage Tracking system provides comprehensive monitoring and analytics for AI content generation, enabling accurate billing, usage analysis, and performance optimization. The system is designed with security, scalability, and ease of use in mind, providing valuable insights into AI service utilization.
