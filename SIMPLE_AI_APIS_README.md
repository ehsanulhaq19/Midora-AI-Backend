# Simple AI APIs

This document describes the 4 simple AI service APIs that provide direct access to different AI providers with minimal complexity.

## Overview

The Simple AI APIs are designed to be straightforward endpoints that accept a user query (with a maximum length of 4096 characters) and return AI-generated responses from the respective services.

## Available Endpoints

### 1. OpenAI API
- **Endpoint**: `POST /api/v1/simple-ai/openai`
- **Provider**: OpenAI
- **Description**: Direct access to OpenAI's language models

### 2. Gemini API
- **Endpoint**: `POST /api/v1/simple-ai/gemini`
- **Provider**: Google Gemini
- **Description**: Direct access to Google's Gemini models

### 3. DeepSeek API
- **Endpoint**: `POST /api/v1/simple-ai/deepseek`
- **Provider**: DeepSeek
- **Description**: Direct access to DeepSeek's language models

### 4. Claude API
- **Endpoint**: `POST /api/v1/simple-ai/claude`
- **Provider**: Anthropic Claude
- **Description**: Direct access to Anthropic's Claude models

## Request Format

All endpoints accept the same request format:

```json
{
  "query": "Your question or prompt here"
}
```

### Request Parameters

- **query** (string, required): The user's input query
  - Maximum length: 4096 characters
  - Cannot be empty
  - Will be automatically trimmed of leading/trailing whitespace

## Response Format

All endpoints return the same response format:

```json
{
  "content": "AI-generated response content",
  "error": null,
  "model_used": "gpt-4",
  "input_tokens": 15,
  "output_tokens": 45,
  "total_tokens": 60,
  "success": true
}
```

### Response Fields

- **content** (string, nullable): The AI-generated response content
- **error** (string, nullable): Error message if the request failed
- **model_used** (string): Name of the AI model that was used
- **input_tokens** (integer, nullable): Number of tokens in the input
- **output_tokens** (integer, nullable): Number of tokens in the output
- **total_tokens** (integer, nullable): Total tokens used
- **success** (boolean): Whether the request was successful

## Usage Examples

### cURL Examples

#### OpenAI
```bash
curl -X POST "http://localhost:8000/api/v1/simple-ai/openai" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the capital of France?"}'
```

#### Gemini
```bash
curl -X POST "http://localhost:8000/api/v1/simple-ai/gemini" \
  -H "Content-Type: application/json" \
  -d '{"query": "Explain quantum computing in simple terms"}'
```

#### DeepSeek
```bash
curl -X POST "http://localhost:8000/api/v1/simple-ai/deepseek" \
  -H "Content-Type: application/json" \
  -d '{"query": "Write a short poem about technology"}'
```

#### Claude
```bash
curl -X POST "http://localhost:8000/api/v1/simple-ai/claude" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the benefits of renewable energy?"}'
```

### Python Examples

```python
import httpx
import asyncio

async def test_openai():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/v1/simple-ai/openai",
            json={"query": "What is machine learning?"}
        )
        return response.json()

# Run the example
result = asyncio.run(test_openai())
print(result)
```

### JavaScript Examples

```javascript
// Using fetch
async function testGemini() {
    const response = await fetch('http://localhost:8000/api/v1/simple-ai/gemini', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            query: 'Explain artificial intelligence'
        })
    });
    
    const result = await response.json();
    console.log(result);
}

testGemini();
```

## Error Handling

### Validation Errors

- **Empty Query**: Returns 422 Unprocessable Entity
- **Query Too Long**: Returns 422 Unprocessable Entity (if > 4096 characters)

### Service Errors

- **API Key Missing**: Returns error in response body
- **Service Unavailable**: Returns 500 Internal Server Error
- **Rate Limiting**: Returns error in response body

### Example Error Response

```json
{
  "content": null,
  "error": "OpenAI API key not configured",
  "model_used": "gpt-4",
  "input_tokens": null,
  "output_tokens": null,
  "total_tokens": null,
  "success": false
}
```

## Configuration

### Environment Variables

Make sure the following environment variables are set:

```bash
# OpenAI
OPENAI_API_KEY=your_openai_api_key

# Google Gemini
GOOGLE_API_KEY=your_google_api_key

# DeepSeek
DEEPSEEK_API_KEY=your_deepseek_api_key

# Anthropic Claude
ANTHROPIC_API_KEY=your_anthropic_api_key
```

### Model Configuration

Default models are configured in `app/constants/model_constants.py`:

```python
DEFAULT_MODELS = {
    "OpenAI": "gpt-4",
    "Gemini": "gemini-pro",
    "DeepSeek": "deepseek-chat",
    "Claude": "claude-3-sonnet-20240229"
}
```

## Testing

Run the test script to verify all APIs are working:

```bash
python test_simple_ai_apis.py
```

This will test all 4 endpoints with sample queries and validation scenarios.

## Rate Limits and Costs

- Each API call counts towards the respective provider's rate limits
- Token usage is tracked and returned in the response
- Consider implementing rate limiting at the application level for production use

## Security Considerations

- These endpoints do not require authentication (unlike the main AI routing service)
- Consider adding authentication middleware for production use
- Monitor API usage to prevent abuse
- Implement proper logging for audit trails

## Integration Notes

- These APIs are separate from the main AI routing service
- They provide direct access without smart routing or cost optimization
- Use these for simple, direct AI interactions
- For complex use cases, consider using the main `/api/v1/ai/generate` endpoint 