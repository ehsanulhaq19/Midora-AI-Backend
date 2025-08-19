# AI Routing Service API Documentation

## Overview

The AI Routing Service is a simplified orchestrator for AI content generation that routes user queries to appropriate AI providers based on query categorization. The service uses a query category service to determine the best AI provider for each query type and generates content using default models.

## Architecture

### Core Components

1. **Query Category Service**: Categorizes user queries into different types (code, creative, analytical, general, unethical)
2. **AI Provider Services**: Individual services for each AI provider (OpenAI, Gemini, Claude, DeepSeek)
3. **Routing Logic**: Simple routing based on query category to appropriate provider
4. **Default Models**: Uses predefined default models for each provider

### Query Categories

- **Code**: Programming, software development, technical implementation
- **Creative**: Creative writing, artistic content, storytelling, design
- **Analytical**: Data analysis, research, problem-solving, logical reasoning
- **General**: General questions, information requests, casual conversation
- **Unethical**: Harmful, inappropriate, or unethical content (blocked)

### Provider Mapping

| Category | Provider | Default Model |
|----------|----------|---------------|
| Code | Claude | Claude Sonnet 4 |
| Creative | Gemini | Gemini 2.5 Pro |
| Analytical | OpenAI | GPT-4o |
| General | OpenAI | GPT-4o |
| Unethical | None | System Response |

## API Endpoints

### POST /ai/generate

Generate AI content with simplified routing.

#### Request

```json
{
  "query": "Write a Python function to sort a list of numbers"
}
```

#### Response

**Success Response (200 OK)**
```json
{
  "success": true,
  "content": "Here's a Python function to sort a list of numbers...",
  "error": null,
  "model_used": "Claude Sonnet 4",
  "query_category": "code",
  "category_confidence": 0.95,
  "selected_provider": "Claude",
  "selected_model": "Claude Sonnet 4",
  "is_unethical": false
}
```

**Error Response (400 Bad Request)**
```json
{
  "success": false,
  "error": {
    "type": "EMPTY_QUERY_PROVIDED",
    "message": "Query cannot be empty",
    "status_code": 400,
    "error_id": "AI_ROUTING_003"
  }
}
```

**Unethical Query Response (200 OK)**
```json
{
  "success": true,
  "content": "I cannot assist with unethical or harmful requests. Please ensure your query follows ethical guidelines.",
  "error": null,
  "model_used": "system",
  "query_category": "unethical",
  "category_confidence": 0.9,
  "selected_provider": null,
  "selected_model": null,
  "is_unethical": true
}
```

#### Authentication

Requires Bearer token authentication.

#### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| query | string | Yes | The user's input query for content generation |

#### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| success | boolean | Whether the request was successful |
| content | string | Generated content (null if error) |
| error | object | Error details (null if successful) |
| model_used | string | Name of the AI model used |
| query_category | string | Categorized query type |
| category_confidence | float | Confidence score for categorization |
| selected_provider | string | AI provider used |
| selected_model | string | Specific model used |
| is_unethical | boolean | Whether query was flagged as unethical |

## Error Handling

### Error Types

- **EMPTY_QUERY_PROVIDED**: Query is empty or contains only whitespace
- **AI_PROVIDER_ERROR**: No provider found for the query category
- **AI_MODEL_NOT_AVAILABLE**: No default model found for provider
- **UNETHICAL_QUERY**: Query was flagged as unethical (handled gracefully)

### Error Response Format

```json
{
  "success": false,
  "error": {
    "type": "ERROR_TYPE",
    "message": "Human readable error message",
    "status_code": 400,
    "error_id": "UNIQUE_ERROR_ID"
  }
}
```

## Implementation Details

### Service Class: AIRoutingService

```python
class AIRoutingService:
    """
    Simplified service for AI content generation with basic routing
    """
    
    def __init__(self):
        """Initialize the AI routing service with required services"""
        self.query_category_service = QueryCategoryService()
        self.openai_service = OpenAIService()
        self.gemini_service = GeminiService()
        self.claude_service = ClaudeService()
        self.deepseek_service = DeepSeekService()
```

### Key Methods

#### generate_content()

Main method for AI content generation with simplified routing.

```python
async def generate_content(self, 
                         user_query: str,
                         max_output_tokens: int = 4000) -> Dict[str, Any]:
    """
    Main method for AI content generation with simplified routing
    
    Args:
        user_query: User's input query
        max_output_tokens: Maximum output tokens
        
    Returns:
        Generated content response with metadata
    """
```

#### _categorize_query()

Categorizes user query using query category service.

```python
async def _categorize_query(self, user_query: str) -> Dict[str, Any]:
    """
    Categorize user query using query category service
    
    Args:
        user_query: User's input query
        
    Returns:
        Categorization result
    """
```

#### _generate_with_provider()

Generates content using the specified provider with default model.

```python
async def _generate_with_provider(self, 
                                provider: str, 
                                user_query: str, 
                                max_tokens: int) -> Dict[str, Any]:
    """
    Generate content using the specified provider with default model
    
    Args:
        provider: AI provider name
        user_query: User's input query
        max_tokens: Maximum tokens for response
        
    Returns:
        Generated content response
    """
```

## Configuration

### Environment Variables

The service requires API keys for each AI provider:

- `OPENAI_API_KEY`: OpenAI API key
- `GEMINI_API_KEY`: Google Gemini API key
- `CLAUDE_API_KEY`: Anthropic Claude API key
- `DEEPSEEK_API_KEY`: DeepSeek API key

### Model Constants

Default models are configured in `app/constants/model_constants.py`:

```python
DEFAULT_MODELS = {
    "OpenAI": "GPT-4o",
    "Gemini": "Gemini 2.5 Pro",
    "Claude": "Claude Sonnet 4",
    "DeepSeek": "DeepSeek-Chat (V3-0324)"
}
```

## Usage Examples

### Basic Content Generation

```python
from app.services.ai_routing_service import AIRoutingService

# Initialize service
ai_service = AIRoutingService()

# Generate content
result = await ai_service.generate_content(
    user_query="Write a Python function to calculate fibonacci numbers",
    max_output_tokens=2000
)

print(result["content"])
print(f"Category: {result['query_category']}")
print(f"Provider: {result['selected_provider']}")
```

### Error Handling

```python
try:
    result = await ai_service.generate_content("")
    if result.get("error"):
        print(f"Error: {result['error']['message']}")
    else:
        print(result["content"])
except Exception as e:
    print(f"Exception: {str(e)}")
```

## Testing

### Unit Tests

The service includes comprehensive unit tests covering:

- Query categorization
- Provider routing
- Error handling
- Unethical query detection
- Content generation

### Test Cases

1. **Valid Queries**: Test each category with appropriate queries
2. **Empty Queries**: Verify proper error handling
3. **Unethical Queries**: Ensure proper blocking
4. **Provider Failures**: Test fallback behavior
5. **Authentication**: Verify token validation

## Security Considerations

1. **Input Validation**: All queries are validated for emptiness
2. **Unethical Content**: Queries are screened for inappropriate content
3. **Authentication**: All endpoints require valid authentication
4. **Rate Limiting**: Consider implementing rate limiting for production
5. **API Key Security**: Ensure API keys are properly secured

## Performance Considerations

1. **Async Operations**: All AI calls are asynchronous for better performance
2. **Default Models**: Uses predefined models to avoid model selection overhead
3. **Error Handling**: Graceful error handling prevents service disruption
4. **Caching**: Consider implementing response caching for repeated queries

## Future Enhancements

1. **Cost Optimization**: Reintroduce cost calculation and optimization
2. **Model Selection**: Implement intelligent model selection based on query complexity
3. **Fallback Mechanisms**: Add provider fallback for service outages
4. **Usage Tracking**: Implement usage monitoring and analytics
5. **Custom Models**: Support for custom model configurations per user

## Dependencies

- FastAPI: Web framework
- Pydantic: Data validation
- SQLAlchemy: Database ORM
- OpenAI: OpenAI API client
- Google Generative AI: Gemini API client
- Anthropic: Claude API client
- Tiktoken: Token counting

## Related Documentation

- [Authentication API](./auth_routes.md)
- [Query Category Service](./query_category_service.md)
- [Error Handling](./error_handler.md)
- [Model Constants](./model_constants.md) 