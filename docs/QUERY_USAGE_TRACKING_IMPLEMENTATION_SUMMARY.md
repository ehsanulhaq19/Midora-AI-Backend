# Query Usage Tracking Implementation Summary

## Overview

This document summarizes the implementation of the Query Usage Tracking system for AI content generation. The system provides comprehensive monitoring and analytics for token usage, enabling accurate billing and usage analysis.

## Implementation Components

### 1. Database Model (`app/models/query_usage.py`)

**Key Features:**
- Inherits from `BaseModel` for UUID and timestamp management
- Tracks input/output tokens, SM/UPM counts, and metadata
- Status tracking (Pending, Success, Failure, Declined)
- Model selection type (Auto/Manual)
- Foreign key relationships with User and Message models

**Fields:**
- `user_id`: Links to user UUID
- `input_message_id` / `output_message_id`: Links to message UUIDs
- `input_tokens_count` / `output_tokens_count`: Token counts
- `status`: Request status (0-3)
- `selected_model` / `selected_provider`: AI model information
- `query_category`: Query categorization
- `model_selection_type`: Auto/Manual selection
- `sm_count` / `upm_count`: Standard/Ultra-Premium message counts

### 2. Repository Layer (`app/repositories/query_usage_repository.py`)

**Key Features:**
- CRUD operations for query usage records
- Pagination support for user queries
- UUID encoding/decoding handling
- Statistics calculation methods

**Methods:**
- `create_query_usage()`: Create new usage record
- `get_query_usages_by_user_encoded_uuid()`: Get paginated user records
- `get_total_query_usages_by_user_encoded_uuid()`: Get user record count
- `get_query_usage_statistics()`: Calculate usage statistics

### 3. Service Layer (`app/services/query_usage_service.py`)

**Key Features:**
- Token counting using `tiktoken` library
- SM/UPM calculation logic
- Business logic for usage tracking
- Error handling and validation

**Core Methods:**
- `_count_tokens()`: Accurate token counting with fallback
- `_calculate_sm_upm_counts()`: SM/UPM calculation algorithm
- `create_query_usage_record()`: Complete usage record creation
- `get_query_usage_statistics()`: Comprehensive statistics

### 4. API Routes (`app/routes/v1/query_usage_routes.py`)

**Endpoints:**
- `GET /v1/query-usage/user/{user_uuid}`: Get paginated user records
- `GET /v1/query-usage/user/{user_uuid}/statistics`: Get user statistics

**Features:**
- Authentication and authorization
- User access control (users can only access their own data)
- Admin access to all user data
- Pagination support
- Error handling

### 5. Schemas (`app/schemas/query_usage.py`)

**Schema Classes:**
- `QueryUsageCreate`: Creation data validation
- `QueryUsageUpdate`: Update data validation
- `QueryUsageResponse`: API response formatting
- `QueryUsageListResponse`: Paginated response structure

## Token Calculation Logic

### SM/UPM Calculation Algorithm

**Definitions:**
- 1 Standard Message (SM) = 500 tokens
- 1 Ultra-Premium Message (UPM) = 5,000 tokens

**Calculation Rules:**

1. **If total tokens < 5,000:**
   ```
   SM count = total_tokens / 500
   UPM count = 0
   ```

2. **If total tokens ≥ 5,000:**
   ```
   remainder_for_sm = total_tokens % 5000
   UPM count = (total_tokens - remainder_for_sm) / 5000
   SM count = remainder_for_sm / 500
   ```

**Examples:**
- 1,700 tokens: SM = 3.4, UPM = 0
- 400 tokens: SM = 0.8, UPM = 0
- 17,050 tokens: SM = 4.1, UPM = 3

## Integration with AI Content Generation

### Automatic Tracking

The query usage tracking is automatically integrated into the AI content generation endpoint (`POST /ai/generate`):

1. **Input Tracking**: Records user query and calculates input tokens
2. **AI Generation**: Processes request through AI routing service
3. **Output Tracking**: Records AI response and calculates output tokens
4. **Usage Calculation**: Determines SM/UPM counts based on total tokens
5. **Status Determination**: Sets status based on generation result
6. **Record Creation**: Saves complete usage record to database

### Status Logic

- **Success (1)**: AI content generated successfully
- **Failure (2)**: AI service error or generation failed
- **Declined (3)**: Unethical content detected

## API Endpoints

### 1. Get User Query Usage Records

**Endpoint**: `GET /v1/query-usage/user/{user_uuid}`

**Parameters:**
- `user_uuid` (path): Encoded user UUID
- `page` (query): Page number (1-based, default: 1)
- `limit` (query): Records per page (1-100, default: 20)

**Response:**
```json
{
  "success": true,
  "data": [...],
  "total": 50,
  "page": 1,
  "limit": 20,
  "total_pages": 3,
  "message": "Retrieved 20 query usage records for user"
}
```

### 2. Get User Query Usage Statistics

**Endpoint**: `GET /v1/query-usage/user/{user_uuid}/statistics`

**Response:**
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
  }
}
```

## Security and Authorization

### Authentication
- All endpoints require valid JWT authentication
- Bearer token in Authorization header

### Authorization
- **Users**: Can only access their own query usage data
- **Admins**: Can access any user's query usage data
- **Data Isolation**: UUID-based access control

### Data Privacy
- Original UUIDs never exposed in API responses
- Encoded UUIDs used for all external identifiers
- Secure token information storage

## Error Handling

### Error Types
- `QUERY_USAGE_NOT_FOUND`: Record not found
- `QUERY_USAGE_CREATION_FAILED`: Creation failed
- `QUERY_USAGE_UPDATE_FAILED`: Update failed
- `QUERY_USAGE_DELETION_FAILED`: Deletion failed
- `UNAUTHORIZED`: Authentication required
- `DATA_ACCESS_DENIED`: Access denied

### Error Response Format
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

## Testing

### Unit Tests (`test/unit/test_query_usage_service.py`)
- Token counting functionality
- SM/UPM calculation logic
- Service method testing
- Error handling scenarios

### Feature Tests (`test/feature/test_query_usage_api.py`)
- API endpoint testing
- Authentication and authorization
- Pagination functionality
- Error response validation

## Performance Considerations

### Database Optimization
- Indexed fields: `uuid`, `user_id`, `created_at`, `status`
- Efficient pagination queries
- Optimized statistics calculations

### Token Counting
- Uses `tiktoken` library for accurate counting
- Fallback mechanism for unsupported models
- Cached encoding objects for performance

## Dependencies

### Required Packages
- `tiktoken`: Token counting library
- `sqlalchemy`: Database ORM
- `pydantic`: Data validation
- `fastapi`: Web framework

### Database Schema
- Requires `query_usage` table
- Foreign key relationships with `users` and `messages` tables
- UUID-based primary keys

## Usage Examples

### Python Client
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

### JavaScript Client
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
```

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

The Query Usage Tracking system provides comprehensive monitoring and analytics for AI content generation, enabling accurate billing, usage analysis, and performance optimization. The implementation follows best practices for security, scalability, and maintainability while providing valuable insights into AI service utilization.

### Key Benefits
- **Accurate Token Counting**: Precise token calculation using industry-standard libraries
- **Flexible Billing**: SM/UPM system for different pricing tiers
- **Comprehensive Analytics**: Detailed usage statistics and patterns
- **Security**: Robust authentication and authorization
- **Scalability**: Efficient database design and pagination
- **Maintainability**: Clean architecture with separation of concerns

The system is ready for production use and provides a solid foundation for AI service billing and analytics.
