# LLM Service Implementation Summary

## Overview

This document outlines the implementation of a unified LLM service that converts all AI services (Claude, OpenAI, DeepSeek, and Gemini) to use the `llm` package instead of their individual SDKs. The implementation includes context window management and dynamic token limit calculation.

## Key Changes

### 1. New LLM Service (`app/services/llm_service.py`)

The new `LLMService` class provides a unified interface for all AI providers:

- **Unified API**: Single interface for all AI providers using the `llm` package
- **Context Window Management**: Automatic calculation of optimal token limits based on context
- **Provider Abstraction**: Abstracts provider-specific details while maintaining compatibility
- **Error Handling**: Consistent error handling across all providers

### 2. Token Constants (`app/constants/token_constants.py`)

New constants file for managing token limits and context window settings:

```python
# Default token limits for different AI providers
DEFAULT_MAX_TOKENS = {
    "OpenAI": 4000,
    "Gemini": 4000,
    "Claude": 4000,
    "DeepSeek": 4000
}

# Maximum token limits for different AI providers
MAX_TOKEN_LIMITS = {
    "OpenAI": {
        "GPT-4o": 128000,
        "GPT-4o Mini": 128000,
        "GPT-4 Turbo": 128000
    },
    # ... other providers
}

# Context window management
CONTEXT_WINDOW_BUFFER = 1000  # Buffer tokens to leave for safety
CONTEXT_WINDOW_RATIO = 0.8    # Use 80% of available context window
```

### 3. Updated AI Services

All AI services have been updated to use the LLM service:

#### Claude Service (`app/services/claude_service.py`)
- Removed direct `anthropic` SDK usage
- Now uses `LLMService` for all API calls
- Added context window support

#### OpenAI Service (`app/services/openai_service.py`)
- Removed direct `openai` SDK usage
- Now uses `LLMService` for all API calls
- Added context window support

#### DeepSeek Service (`app/services/deepseek_service.py`)
- Removed direct `openai` SDK usage with custom base URL
- Now uses `LLMService` for all API calls
- Added context window support

#### Gemini Service (`app/services/gemini_service.py`)
- Removed direct `google.generativeai` SDK usage
- Now uses `LLMService` for all API calls
- Added context window support

## Context Window Flow

### Implementation Details

1. **Context Message Processing**: The LLM service processes context messages to calculate optimal token limits
2. **Token Calculation**: Uses a rough estimation (4 characters per token) to calculate used tokens
3. **Optimal Token Calculation**: Automatically calculates optimal max tokens based on available context window
4. **Buffer Management**: Maintains safety buffers to prevent token limit exceeded errors

### Usage Example

```python
# With context messages
context_messages = [
    {"role": "user", "content": "Previous question"},
    {"role": "assistant", "content": "Previous answer"}
]

result = await claude_service.generate_content(
    user_query="New question",
    context_messages=context_messages,
    max_tokens=None  # Auto-calculated based on context
)
```

## API Changes

### New Parameters

All AI service `generate_content` methods now support:

- `context_messages: List[Dict[str, str]] = None`: List of conversation context messages
- `max_tokens: int = None`: Auto-calculated if None, otherwise uses provided value

### Backward Compatibility

- All existing method signatures remain compatible
- Default values ensure existing code continues to work
- Context messages are optional and can be omitted

## Dependencies

### Updated Requirements

Added to `requirements.txt`:
```
llm==0.13.0
```

### Removed Dependencies

The following direct SDK dependencies are no longer needed in individual services:
- `anthropic` (handled by LLM service)
- `openai` (handled by LLM service)
- `google-generativeai` (handled by LLM service)

## Benefits

### 1. Unified Interface
- Single service for all AI providers
- Consistent API across all services
- Easier maintenance and updates

### 2. Context Window Management
- Automatic token limit calculation
- Prevents context window overflow
- Optimizes token usage

### 3. Better Error Handling
- Consistent error responses
- Provider-agnostic error handling
- Improved debugging capabilities

### 4. Cost Optimization
- Dynamic token calculation reduces unnecessary token usage
- Better resource utilization
- Automatic fallback handling

## Testing

### Unit Tests

The implementation includes comprehensive unit tests for:
- LLM service functionality
- Context window calculations
- Provider-specific formatting
- Error handling scenarios

### Integration Tests

Tests cover:
- End-to-end AI service integration
- Context message processing
- Token limit calculations
- Fallback scenarios

## Migration Guide

### For Existing Code

1. **No Changes Required**: Existing code continues to work without modifications
2. **Optional Context**: Add context messages for conversation support
3. **Auto Token Calculation**: Set `max_tokens=None` for automatic calculation

### For New Features

1. **Use Context Messages**: Leverage the new context window functionality
2. **Dynamic Token Limits**: Let the service calculate optimal token limits
3. **Provider Flexibility**: Use the unified interface for multi-provider support

## Future Enhancements

### Planned Improvements

1. **Advanced Token Counting**: Implement more accurate token counting algorithms
2. **Provider-Specific Optimizations**: Add provider-specific optimizations
3. **Caching**: Implement response caching for improved performance
4. **Streaming Support**: Add streaming response support
5. **Rate Limiting**: Implement intelligent rate limiting across providers

## Conclusion

The LLM service implementation provides a robust, unified interface for all AI providers while maintaining backward compatibility and adding powerful new features like context window management. The implementation follows SOLID principles and provides a solid foundation for future enhancements.
