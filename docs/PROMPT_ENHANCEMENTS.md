# Prompt Enhancements Documentation

## Overview
This document describes the enhancements made to the AI system prompts to improve model selection, response quality, and user experience.

## Enhanced Prompts

### 1. QUERY_CATEGORIZATION_SYSTEM_PROMPT

**Location**: `app/constants/prompts.py`

**Purpose**: Categorizes user queries and assigns complexity ranks for intelligent model selection.

#### Key Enhancements

**Ranking Strategy**:
- **Default to Higher Ranks**: The prompt now instructs the AI to prefer ranks in the 50-90 range by default
- **Best Model Selection**: Higher ranks enable access to more capable AI models, leading to better user experience
- **Strategic Assignment**: Only assigns low ranks (0-30) for truly simple, one-sentence questions that need quick answers
- **Complex Query Handling**: Questions requiring explanation, analysis, or multiple steps automatically receive rank 50+ to trigger advanced model selection

**AI Message Guidelines**:
- **Creative and Engaging**: Responses should include appropriate emojis 🎯✨ to make them more attractive
- **Explanatory**: Provide brief but insightful answers that help users understand concepts
- **User-Friendly**: Use formatting and visual elements to enhance readability
- **Context-Aware**: Tailor the style to the query type (technical, creative, general, etc.)
- **Brief but Comprehensive**: Balance conciseness with usefulness

**Response Rules**:
1. **Rank > 30**: Provide a short, engaging fallback answer with emojis (helps users while better models process)
2. **Rank ≤ 30**: Provide a detailed, creative, complete answer with emojis and formatting
3. **Unethical Content**: Category="unethical", rank=0, polite refusal message (no emojis for unethical content)

#### Example Behavior

**Before Enhancement**:
```json
{
  "category": "code_generation",
  "rank": 35,
  "ai_message": "I can help you with that."
}
```

**After Enhancement**:
```json
{
  "category": "code_generation",
  "rank": 75,
  "ai_message": "🎯 Absolutely! I'll help you create a robust solution. Let me break this down into manageable steps..."
}
```

### 2. MARKDOWN_RESPONSE_FORMAT_PROMPT

**Location**: `app/constants/prompts.py`

**Purpose**: Guides AI models to format responses in Markdown with enhanced presentation.

#### Key Enhancements

**Response Guidelines**:
1. **Structure**: Keep responses concise, clear, and well-structured
2. **Markdown Formatting**: Use appropriate formatting elements:
   - Headings (# ## ###) for sections
   - Lists (- or *) for items
   - **Bold** for emphasis
   - `Code blocks` for code
   - Tables when presenting structured data
3. **Emoji Enhancement**: Include emojis where appropriate to make responses more engaging and visually appealing
4. **Explanatory Content**: Make responses helpful - explain concepts clearly
5. **User Preference Adaptation**: 
   - If user explicitly requests no emojis, do not include them
   - If user requests minimal formatting, keep it simple
   - Follow user's specific formatting requests when mentioned

**Balance Philosophy**:
- Balance professionalism with engagement
- Use emojis thoughtfully to enhance understanding
- Make content more attractive while prioritizing clarity and accuracy

#### Example Behavior

**User Query**: "Explain Python decorators"

**Before Enhancement**:
```markdown
Python decorators are functions that modify other functions.
```

**After Enhancement**:
```markdown
# Python Decorators 🐍✨

Python decorators are powerful tools that **modify or enhance** other functions or methods.

## Key Concepts:
- Decorators wrap functions
- They add functionality without changing core logic
- Use `@decorator_name` syntax

Let me show you an example...
```

**User Query**: "Explain Python decorators, but no emojis please"

**Response**:
```markdown
# Python Decorators

Python decorators are powerful tools that **modify or enhance** other functions or methods.

## Key Concepts:
- Decorators wrap functions
- They add functionality without changing core logic
- Use `@decorator_name` syntax

Let me show you an example...
```

## Impact on System Behavior

### Model Selection

**Before**: Queries often received lower ranks (30-40), routing to basic models
**After**: Queries default to higher ranks (50-90), accessing best available models

**Benefits**:
- Better quality responses for complex queries
- More appropriate model selection based on actual complexity
- Improved user satisfaction with response quality

### Response Quality

**Before**: Responses were functional but plain
**After**: Responses are engaging, well-formatted, and visually appealing

**Benefits**:
- More attractive and readable responses
- Better user engagement
- Clearer explanations with formatting
- Respects user preferences for formatting style

### User Experience

**Improvements**:
- **Visual Appeal**: Emojis and formatting make responses more engaging
- **Clarity**: Structured markdown improves readability
- **Flexibility**: User preferences are respected (no emojis when requested)
- **Professionalism**: Balance between engagement and professionalism maintained

## Implementation Details

### Prompt Structure

Both prompts follow a clear structure:
1. **Purpose Statement**: Clear description of the prompt's role
2. **Guidelines**: Detailed instructions for behavior
3. **Examples**: Implicit examples through guidelines
4. **Constraints**: Rules for edge cases (unethical content, user preferences)

### Integration Points

**QUERY_CATEGORIZATION_SYSTEM_PROMPT**:
- Used in `app/services/query_categorization_service.py`
- Invoked during query categorization flow
- Influences model selection decisions

**MARKDOWN_RESPONSE_FORMAT_PROMPT**:
- Used in all AI service providers:
  - `app/services/gemini_service.py`
  - `app/services/openai_service.py`
  - `app/services/deepseek_service.py`
  - `app/services/claude_service.py`
- Applied as default system prompt when no custom prompt provided
- Influences all AI-generated responses

## Configuration

### Customization

Both prompts can be customized in `app/constants/prompts.py`:

```python
# Modify QUERY_CATEGORIZATION_SYSTEM_PROMPT to adjust ranking strategy
QUERY_CATEGORIZATION_SYSTEM_PROMPT = """..."""

# Modify MARKDOWN_RESPONSE_FORMAT_PROMPT to adjust formatting guidelines
MARKDOWN_RESPONSE_FORMAT_PROMPT = """..."""
```

### User Preference Detection

The MARKDOWN_RESPONSE_FORMAT_PROMPT includes logic to detect user preferences:
- Searches for phrases like "no emojis", "don't use emojis", "remove emojis"
- Searches for phrases like "minimal formatting", "simple format"
- Adapts response style accordingly

## Testing Recommendations

### Test Scenarios

1. **Ranking Bias Test**:
   - Submit various query complexities
   - Verify higher ranks (50-90) are assigned more frequently
   - Ensure simple queries still get low ranks appropriately

2. **Emoji Usage Test**:
   - Submit queries and verify emojis are included
   - Submit queries with "no emojis" request
   - Verify emojis are omitted when requested

3. **Formatting Test**:
   - Verify markdown formatting is applied correctly
   - Test with different query types (code, explanation, creative)
   - Verify user preference detection works

4. **Quality Test**:
   - Compare response quality before/after enhancements
   - Measure user satisfaction metrics
   - Track model selection accuracy

## Monitoring

### Key Metrics

1. **Rank Distribution**: Track rank assignments to ensure higher ranks are used more frequently
2. **Model Selection**: Monitor which models are selected (should favor better models)
3. **User Engagement**: Track user interaction with responses
4. **Preference Detection**: Monitor how often user preferences are detected and respected
5. **Response Quality**: Measure response quality metrics

### Logging

All categorization results and response formatting should be logged:
- Rank assignments
- Model selections
- User preference detection
- Response formatting applied

## Future Enhancements

### Potential Improvements

1. **Dynamic Emoji Selection**: Choose emojis based on query category
2. **Formatting Templates**: Category-specific formatting templates
3. **Learning from Feedback**: Adjust prompts based on user feedback
4. **A/B Testing**: Test different prompt variations
5. **Preference Memory**: Remember user formatting preferences across sessions

## Conclusion

These prompt enhancements significantly improve:
- **Model Selection**: Better routing to appropriate models
- **Response Quality**: More engaging and well-formatted responses
- **User Experience**: Professional yet attractive responses
- **Flexibility**: Respects user preferences for formatting

The enhancements maintain a balance between engagement and professionalism while ensuring the best models are selected for each query.

