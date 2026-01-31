"""
AUTO_MODE PARAMETER PASSING - ARCHITECTURE AND IMPLEMENTATION GUIDE

This document describes the implementation of the auto_mode parameter passing
feature that ensures prompt formatting changes are applied based on the model
selection mode (manual vs. automatic).
"""

# Table of Contents
# 1. Overview
# 2. Architecture
# 3. Implementation Details
# 4. Parameter Flow
# 5. Code Examples
# 6. Testing
# 7. Future Enhancements


## 1. OVERVIEW

### Purpose
The auto_mode parameter is used to differentiate between two model selection modes:
- **Manual Mode (auto_mode=False)**: User explicitly selects a specific AI model
- **Auto Mode (auto_mode=True)**: System automatically selects the best model based on query categorization

### Primary Use Case
When auto_mode=True, the response prompt includes additional guidelines via AUTO_MODE_PROMPT_TEMPLATE
that instruct the AI model not to expose the model name in responses.

### Key Template
```
Guidelines:
- Do not expose ai model name in the response
```

This guideline prevents users from seeing which specific model was selected automatically,
providing a seamless user experience regardless of backend model switching.


## 2. ARCHITECTURE

### Component Overview
The implementation follows a layered architecture:

```
┌─────────────────────────────────────────┐
│  API Layer (ai_content.py)              │
│  Determines: is_auto_mode = !ai_model_uuid
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  AIContentStreamingService              │
│  Passes: auto_mode to AIRoutingService  │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  AIRoutingService                       │
│  Determines and passes: auto_mode       │
│  - Manual mode: auto_mode=False         │
│  - Auto mode: auto_mode=True            │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  AI Provider Services                   │
│  (Claude, OpenAI, Gemini, DeepSeek)    │
│  Uses: auto_mode parameter              │
└─────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────┐
│  Prompt Formatting (prompts.py)         │
│  Function: get_markdown_response_format_prompt()
│  Applies: AUTO_MODE_PROMPT_TEMPLATE    │
│           when auto_mode=True          │
└─────────────────────────────────────────┘
```

### Service Modifications

#### 1. Claude Service (claude_service.py)
- **Method**: `generate_content_stream()`
- **New Parameter**: `auto_mode: bool = False`
- **Usage**: `get_markdown_response_format_prompt(user_data, auto_mode=auto_mode)`

#### 2. OpenAI Service (openai_service.py)
- **Method**: `generate_content_stream()`
- **New Parameter**: `auto_mode: bool = False`
- **Usage**: `get_markdown_response_format_prompt(user_data, auto_mode=auto_mode)`

#### 3. Gemini Service (gemini_service.py)
- **Method**: `generate_content_stream()`
- **New Parameter**: `auto_mode: bool = False`
- **Usage**: `get_markdown_response_format_prompt(user_data, auto_mode=auto_mode)`

#### 4. DeepSeek Service (deepseek_service.py)
- **Method**: `generate_content_stream()`
- **New Parameter**: `auto_mode: bool = False`
- **Usage**: `get_markdown_response_format_prompt(user_data, auto_mode=auto_mode)`

#### 5. AI Routing Service (ai_routing_service.py)
- **Method 1**: `_generate_stream_with_provider()`
  - **New Parameter**: `auto_mode: bool = False`
  - **Usage**: Passes to all provider services
  
- **Method 2**: `generate_content_stream()`
  - **Logic**:
    - If `ai_model_uuid` is provided → `auto_mode=False` (manual mode)
    - If `ai_model_uuid` is None and model found in categorization → `auto_mode=True` (auto mode)
  - **Calls**: `_generate_stream_with_provider(..., auto_mode=auto_mode)`


## 3. IMPLEMENTATION DETAILS

### Provider-Specific Implementation

All AI provider services follow the same implementation pattern:

```python
async def generate_content_stream(
    self,
    user_query: str,
    model_name: str = None,
    max_tokens: int = None,
    temperature: float = DEFAULT_TEMPERATURE,
    system_prompt: Optional[str] = None,
    context_messages: List[Dict[str, str]] = None,
    user_data: Optional[Dict[str, Any]] = None,
    auto_mode: bool = False
) -> Dict[str, Any]:
    """
    Generate content using [Provider] API with streaming support
    
    Args:
        user_query: User's input query
        model_name: Model to use for generation
        max_tokens: Maximum tokens for response
        temperature: Response creativity
        system_prompt: Optional system prompt
        context_messages: List of context messages for conversation
        user_data: Optional user data for context
        auto_mode: Whether running in auto mode (for prompt formatting)
        
    Returns:
        Streaming content response
    """
    # ... validation code ...
    
    # Key change: Pass auto_mode to get_markdown_response_format_prompt
    markdown_prompt = get_markdown_response_format_prompt(user_data, auto_mode=auto_mode)
    combined_system_prompt = markdown_prompt
    if system_prompt:
        combined_system_prompt = f"{system_prompt.strip()}\n\n{markdown_prompt}"
    
    # ... rest of implementation ...
```

### AIRoutingService Logic

```python
async def generate_content_stream(
    self,
    user_query: str,
    ai_model_uuid: str = None,
    max_output_tokens: int = None,
    system_prompt: Optional[str] = None,
    categorization_result: Optional[Dict[str, Any]] = None,
    user_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate streaming content with model selection.
    
    auto_mode determination:
    - If ai_model_uuid provided → auto_mode=False (manual mode)
    - If no ai_model_uuid → auto_mode=True (auto mode)
    """
    
    # Manual mode: User selected specific model
    if ai_model_uuid:
        stream_generator = self._generate_stream_with_provider(
            provider=provider.name,
            query=user_query,
            max_tokens=max_output_tokens,
            model_name=model.model_name,
            system_prompt=system_prompt,
            user_data=user_data,
            auto_mode=False  # <-- Manual mode
        )
    
    # Auto mode: System selected model based on categorization
    else:
        stream_generator = self._generate_stream_with_provider(
            provider=provider_name,
            query=user_query,
            max_tokens=max_output_tokens,
            model_name=model.model_name,
            system_prompt=system_prompt,
            user_data=user_data,
            auto_mode=True  # <-- Auto mode
        )
```


## 4. PARAMETER FLOW

### Call Flow Diagram

```
1. API Request (ai_content.py)
   ├─ is_auto_mode = request.ai_model_uuid is None
   ├─ User sends query with optional ai_model_uuid
   └─→ generate_content_stream()

2. AIContentStreamingService
   ├─ Calls AIRoutingService.generate_content_stream()
   └─→ auto_mode determined by presence of ai_model_uuid

3. AIRoutingService.generate_content_stream()
   ├─ If ai_model_uuid provided:
   │  └─ Call _generate_stream_with_provider(..., auto_mode=False)
   └─ Else:
      └─ Call _generate_stream_with_provider(..., auto_mode=True)

4. AIRoutingService._generate_stream_with_provider()
   ├─ Provider service dispatch:
   │  ├─ OpenAI/Claude/Gemini/DeepSeek
   │  └─ generate_content_stream(..., auto_mode=auto_mode)
   └─→ Each service calls get_markdown_response_format_prompt()

5. Provider Services (Claude/OpenAI/Gemini/DeepSeek)
   ├─ Call get_markdown_response_format_prompt(user_data, auto_mode=auto_mode)
   ├─ Build combined system prompt
   └─→ Pass to LLM service

6. Prompt Formatting (prompts.py)
   ├─ If auto_mode=True:
   │  └─ Append AUTO_MODE_PROMPT_TEMPLATE
   └─ Return formatted prompt
```

### Parameter Propagation Table

| Layer | Parameter | Value Range | Purpose |
|-------|-----------|-------------|---------|
| API Request | ai_model_uuid | UUID string or None | Determines selection mode |
| AIRoutingService | auto_mode | False or True | Indicates automatic model selection |
| Provider Services | auto_mode | False or True | Controls prompt template inclusion |
| Prompt Function | auto_mode | False or True | Decides whether to add auto-mode guidelines |
| Final Prompt | AUTO_MODE_TEMPLATE | Included or Excluded | Controls model name exposure |


## 5. CODE EXAMPLES

### Example 1: Manual Mode (User Selects Model)

```python
# Request with explicit model selection
POST /api/v1/ai-content/generate-stream
{
    "query": "What is machine learning?",
    "ai_model_uuid": "encoded-uuid-for-gpt4",  # User selected
    "conversation_uuid": "conv-uuid-123"
}

# Flow:
# 1. is_auto_mode = False (because ai_model_uuid is provided)
# 2. AIRoutingService receives ai_model_uuid → auto_mode=False
# 3. OpenAI service calls: get_markdown_response_format_prompt(user_data, auto_mode=False)
# 4. Prompt does NOT include "Do not expose ai model name"

# Result:
# Model can mention it's GPT-4 or reference its identity
```

### Example 2: Auto Mode (System Selects Model)

```python
# Request with automatic model selection
POST /api/v1/ai-content/generate-stream
{
    "query": "What is machine learning?",
    "conversation_uuid": "conv-uuid-123"
    # No ai_model_uuid provided
}

# Flow:
# 1. is_auto_mode = True (because ai_model_uuid is not provided)
# 2. Query categorized → optimal model selected
# 3. AIRoutingService receives no ai_model_uuid → auto_mode=True
# 4. OpenAI service calls: get_markdown_response_format_prompt(user_data, auto_mode=True)
# 5. Prompt includes "Do not expose ai model name"

# Result:
# Response hides which model was selected
# User gets answer without knowing backend switching occurred
```

### Example 3: Prompt Formatting Comparison

```python
from app.constants.prompts import get_markdown_response_format_prompt

user_data = {
    "first_name": "John",
    "last_name": "Doe",
    "language": "English"
}

# Manual mode
manual_prompt = get_markdown_response_format_prompt(user_data, auto_mode=False)
# Output: Standard formatting guidelines without auto-mode constraints

# Auto mode
auto_prompt = get_markdown_response_format_prompt(user_data, auto_mode=True)
# Output: Standard formatting guidelines + AUTO_MODE_PROMPT_TEMPLATE
# Includes: "Guidelines:\n- Do not expose ai model name in the response"
```


## 6. TESTING

### Unit Tests Available
Location: `tests/unit/services/test_auto_mode_prompt_passing.py`

#### Test Classes

1. **TestClaudeServiceAutoMode**
   - test_generate_content_stream_with_auto_mode_true()
   - test_generate_content_stream_with_auto_mode_false()
   - test_generate_content_stream_auto_mode_defaults_to_false()

2. **TestOpenAIServiceAutoMode**
   - test_generate_content_stream_passes_auto_mode_true()
   - test_generate_content_stream_passes_auto_mode_false()

3. **TestGeminiServiceAutoMode**
   - test_generate_content_stream_passes_auto_mode_true()

4. **TestDeepSeekServiceAutoMode**
   - test_generate_content_stream_passes_auto_mode_true()

5. **TestAIRoutingServiceAutoMode**
   - test_generate_content_stream_manual_mode_auto_mode_false()
   - test_generate_content_stream_auto_mode_auto_mode_true()
   - test_generate_stream_with_provider_openai_auto_mode()
   - test_generate_stream_with_provider_claude_auto_mode()

6. **TestAutoModePromptFormatting**
   - test_auto_mode_template_inclusion()
   - test_auto_mode_with_no_user_data()

7. **TestAutoModeIntegration**
   - test_full_call_chain_manual_mode()
   - test_full_call_chain_auto_mode()

### Running Tests

```bash
# Run all auto_mode tests
pytest tests/unit/services/test_auto_mode_prompt_passing.py -v

# Run specific test class
pytest tests/unit/services/test_auto_mode_prompt_passing.py::TestAIRoutingServiceAutoMode -v

# Run with coverage
pytest tests/unit/services/test_auto_mode_prompt_passing.py --cov=app.services
```

### Key Testing Scenarios

1. **Parameter Passing**: Verify auto_mode parameter flows through all layers
2. **Prompt Formatting**: Confirm AUTO_MODE_PROMPT_TEMPLATE included only when auto_mode=True
3. **Default Behavior**: Ensure auto_mode defaults to False
4. **Mode Detection**: Verify correct mode determination based on ai_model_uuid presence
5. **Integration**: Test complete flow from API to prompt formatting


## 7. FUTURE ENHANCEMENTS

### Potential Improvements

1. **Configuration-Based Auto Mode Guidelines**
   - Move AUTO_MODE_PROMPT_TEMPLATE to configuration
   - Allow runtime modification of auto-mode guidelines

2. **Extended Behavior Modifiers**
   - Add additional parameters for different model modes
   - Example: `model_mode: "auto" | "manual" | "fallback"`

3. **Monitoring and Logging**
   - Track which mode was used for each query
   - Log prompt variations based on auto_mode

4. **A/B Testing Support**
   - Enable A/B testing of different auto-mode prompts
   - Measure user satisfaction and response quality

5. **User Preferences**
   - Allow users to opt-in/out of model name exposure
   - Store preferences per user

6. **Analytics Integration**
   - Track conversion and performance by model selection mode
   - Identify optimal models per category


## SUMMARY OF CHANGES

### Modified Files
1. `app/services/claude_service.py`
   - Added `auto_mode` parameter to `generate_content_stream()`

2. `app/services/openai_service.py`
   - Added `auto_mode` parameter to `generate_content_stream()`

3. `app/services/gemini_service.py`
   - Added `auto_mode` parameter to `generate_content_stream()`

4. `app/services/deepseek_service.py`
   - Added `auto_mode` parameter to `generate_content_stream()`

5. `app/services/ai_routing_service.py`
   - Added `auto_mode` parameter to `_generate_stream_with_provider()`
   - Updated `generate_content_stream()` to determine and pass `auto_mode`

6. `app/constants/prompts.py`
   - Already supports `auto_mode` parameter (no changes needed)

### New Files
1. `tests/unit/services/test_auto_mode_prompt_passing.py`
   - Comprehensive test suite (15+ test cases)

### Backward Compatibility
- All changes are backward compatible
- `auto_mode` defaults to `False`
- Existing code continues to work without modifications


## REFERENCES

- Prompt Constants: `app/constants/prompts.py`
- Provider Services: `app/services/{claude,openai,gemini,deepseek}_service.py`
- Routing Service: `app/services/ai_routing_service.py`
- API Routes: `app/routes/v1/ai_content.py`
- Test Suite: `tests/unit/services/test_auto_mode_prompt_passing.py`

