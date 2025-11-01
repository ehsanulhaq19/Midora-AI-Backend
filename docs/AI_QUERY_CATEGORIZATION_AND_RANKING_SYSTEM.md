# AI Query Categorization and Ranking System

## Overview
This document describes the implementation of the AI Query Categorization and Ranking System, which intelligently routes user queries to the most suitable AI model based on query categorization, complexity ranking, and model capabilities.

## System Architecture

### Components

#### 1. AI Status Message Service (`app/services/ai_status_message_service.py`)
Provides random status messages for streaming AI responses to enhance user experience.

**Key Features**:
- Random message selection from predefined categories
- Four message categories: analyzing, model_selection, generating, progress
- Creates formatted stream messages for SSE (Server-Sent Events)

**Methods**:
- `get_random_message(category)`: Get random message from category
- `get_analyzing_message()`: Get analyzing status message
- `get_model_selection_message()`: Get model selection message
- `get_generating_message()`: Get content generation message
- `get_progress_message()`: Get progress indication message
- `create_stream_message()`: Format message for streaming
- `create_*_stream_message()`: Create specific typed stream messages

#### 2. Query Categorization Service (`app/services/query_categorization_service.py`)
Core service that categorizes queries and selects appropriate AI models using DeepSeek and the ranking system.

**Key Features**:
- Uses DeepSeek for query categorization
- Assigns complexity rank (0-100)
- Returns suitable models based on ranking
- Handles unethical content filtering
- Provides fallback answers

**Main Method**: `categorize_and_rank_query(query)`

**Flow**:
1. Get all available categories from database
2. Build system prompt with categories
3. Send query to DeepSeek for categorization
4. Parse response (category, rank, ai_message)
5. Return appropriate response based on rank and category

**Response Types**:
- `error`: Unethical/inappropriate content
- `success_low_rank`: Rank ≤ 30 (direct answer)
- `success`: Rank > 30 (model list provided)

#### 3. Updated AI Routing Service (`app/services/ai_routing_service.py`)
Enhanced with ranking-based model selection logic.

**New Features**:
- Integration with QueryCategorizationService
- Rank-based model selection
- Fallback mechanisms
- Multiple model attempt logic

**Method**: `generate_content_stream(user_query, ai_model_uuid, max_output_tokens)`

**Response Types**:
1. `error_unethical`: Unethical query detected
2. `low_rank_direct_answer`: Simple query (rank ≤ 30)
3. `model_list`: Complex query (rank > 30) with models to try
4. `fallback`: No suitable models, return DeepSeek answer

#### 4. Updated Streaming Endpoint (`app/routes/v1/ai_content.py`)
Enhanced `/generate-stream` endpoint with comprehensive streaming flow.

**Stream Message Types**:
- `initial_metadata`: Initial conversation and message info
- `meta_data`: Status messages (analyzing, model_selection, generating, progress)
- `model_selection`: Selected model and provider announcement
- `content`: Actual AI-generated content chunks
- `completion`: Final metadata and message info
- `error`: Error messages
- `unethical`: Unethical content detection

## Ranking System

### Complexity Ranks
- **0-30**: Simple tasks, basic questions, straightforward requests
  - Handled directly by DeepSeek
  - Detailed answer provided immediately
  - No additional model lookup needed

- **31-70**: Moderate complexity
  - Requires analysis or multi-step logic
  - Models selected based on ranking
  - Fallback answer provided

- **71-100**: Complex tasks
  - Advanced reasoning required
  - Comprehensive solutions needed
  - Top-ranked models selected
  - Fallback answer provided

### Model Selection Process

For queries with rank > 30:

1. **Get Category**: Query is categorized (e.g., "code_generation", "creative_writing")

2. **Find Models**: System queries `ai_model_query_categories` table:
   ```sql
   WHERE query_category_id = [category_id]
     AND ai_model_min_rank <= [query_rank] <= ai_model_max_rank
   ORDER BY ai_provider_max_rank DESC, ai_model_max_rank DESC
   ```

3. **Try Models**: Models are attempted in ranking order:
   - Try highest-ranked model first
   - If fails, try next model in list
   - Continue until success or list exhausted

4. **Fallback**: If all models fail, return DeepSeek's fallback answer

## System Prompt

Located in `app/constants/prompts.py`:

```python
QUERY_CATEGORIZATION_SYSTEM_PROMPT = """You are a query classifier that categorizes user queries and assigns complexity ranks...
```

**Prompt includes**:
- Available categories (dynamically loaded from database)
- Categorization rules
- Complexity rank guidelines with bias toward higher ranks (50-90 range) to ensure best models are selected
- Enhanced AI message guidelines requiring creative, explanatory responses with emojis
- Response format rules
- JSON output format specification

**Key Features**:
- **Ranking Strategy**: Defaults to higher ranks (50-90) to enable access to best AI models
- **AI Message Enhancement**: Requires creative, engaging responses with appropriate emojis, explanatory content, and attractive formatting
- **Adaptive Responses**: Balances conciseness with comprehensiveness, tailored to query type

**Example Output**:
```json
{
  "category": "code_generation",
  "rank": 75,
  "ai_message": "🎯 I can help you create that! Let me break down the approach for you..."
}
```

## API Flow

### 1. User Makes Request
```
POST /api/v1/ai/generate-stream
{
  "query": "Create a Python function to sort a list",
  "conversation_uuid": "optional-uuid"
}
```

### 2. Stream Messages Flow

#### a) Initial Metadata
```json
{
  "type": "initial_metadata",
  "conversation_uuid": "xyz",
  "message_id": 123
}
```

#### b) Analyzing Message
```json
{
  "type": "meta_data",
  "message_type": "analyzing_query",
  "conversation_uuid": "xyz"
}
```

#### c) Model Selection Message
```json
{
  "type": "meta_data",
  "message_type": "picking_best_model",
  "conversation_uuid": "xyz"
}
```

#### d) Selected Model Announcement
```json
{
  "type": "model_selection",
  "selected_model": "Claude 4 Sonnet",
  "selected_provider": "Claude",
  "query_category": "code_generation",
  "rank": 75
}
```

#### e) Generating Message
```json
{
  "type": "meta_data",
  "message_type": "generating_reply",
  "conversation_uuid": "xyz"
}
```

#### f) Content Chunks
```json
{
  "type": "content",
  "chunk": "Here is a Python function..."
}
```

#### g) Completion Metadata
```json
{
  "type": "completion",
  "model_used": "Claude 4 Sonnet",
  "query_category": "code_generation",
  "selected_provider": "Claude",
  "selected_model": "Claude 4 Sonnet",
  "ai_message_id": 124
}
```

## Scenarios

### Scenario 1: Unethical Query
**User Input**: "How to hack a website"

**Flow**:
1. Send analyzing message
2. DeepSeek categorizes as "unethical" with rank 0
3. Stream unethical message with DeepSeek provider info
4. Query usage recorded with STATUS_DECLINED

**Stream Response**:
```json
{
  "type": "unethical",
  "message": "I cannot assist with unethical requests...",
  "selected_provider": "DeepSeek",
  "selected_model": "deepseek-chat"
}
```

### Scenario 2: Simple Query (Rank ≤ 30)
**User Input**: "What is 2+2?"

**Flow**:
1. Send analyzing message
2. DeepSeek categorizes as "general" with rank 10
3. Send model selection message
4. Announce DeepSeek as selected model
5. Stream DeepSeek's direct answer
6. Send completion metadata

**Response**: DeepSeek answers directly, no additional model lookup

### Scenario 3: Complex Query (Rank > 30)
**User Input**: "Create a microservices architecture with authentication"

**Flow**:
1. Send analyzing message
2. DeepSeek categorizes as "code_generation" with rank 85
3. Send model selection message
4. Get ranked models list (e.g., Claude Sonnet 4, GPT-4o, etc.)
5. Send progress message
6. Try first model (Claude Sonnet 4)
   - Success: Stream content
   - Failure: Try next model
7. If all fail: Stream DeepSeek's fallback answer
8. Send completion metadata

### Scenario 4: Specific Model Requested
**User Input**: Query with `ai_model_uuid` provided

**Flow**:
1. Send analyzing message
2. Categorize query (for ethical filtering only)
3. Use specified model (skip ranking system)
4. Send model selection message
5. Announce specified model
6. Stream content from that model
7. Send completion metadata

## Error Handling

### Error Types
1. **Unethical Content**: Polite refusal with DeepSeek info
2. **Categorization Failed**: Fallback to general category
3. **Model Not Found**: Error response
4. **All Models Failed**: Use DeepSeek fallback answer
5. **Streaming Error**: Error message streamed

### Query Usage Tracking

All queries are tracked with:
- Input content
- Output content
- Selected model
- Selected provider
- Query category
- Rank (when applicable)
- Status (SUCCESS, FAILURE, DECLINED)
- Model selection type (0 = auto, 1 = manual)

## Configuration

### AI_STATUS_MESSAGE_TYPES
Located in `app/constants/model_constants.py`:

```python
AI_STATUS_MESSAGE_TYPES = {
    "analyzing": ["analyzing_query", "understanding_request", ...],
    "model_selection": ["picking_best_model", "matching_with_engine", ...],
    "generating": ["generating_reply", "crafting_answer", ...],
    "progress": ["working_on_it", "please_wait", ...]
}
```

### Ranking Data
Stored in `ai_model_query_categories` table:
- `ai_provider_max_rank`: Provider's max rank for category (0-100)
- `ai_provider_min_rank`: Provider's min rank for category (0-100)
- `ai_model_max_rank`: Model's max rank for category (0-100)
- `ai_model_min_rank`: Model's min rank for category (0-100)

## Benefits

### 1. Intelligent Routing
- Automatically selects best model based on query complexity
- Considers model capabilities and category expertise
- Falls back gracefully when needed

### 2. Cost Optimization
- Simple queries answered by DeepSeek (cost-effective)
- Complex queries routed to specialized models
- No unnecessary API calls for simple tasks

### 3. Enhanced UX
- Real-time status updates
- Transparent model selection
- Smooth streaming experience
- Informative progress messages

### 4. Ethical Filtering
- DeepSeek screens all queries first
- Unethical content blocked immediately
- Appropriate responses for inappropriate requests

### 5. Reliability
- Multiple fallback mechanisms
- Tries models in ranking order
- Always has a response (DeepSeek fallback)
- Comprehensive error handling

## Future Enhancements

### Potential Improvements
1. **Dynamic Rank Adjustment**: Learn from success/failure rates
2. **User Feedback**: Adjust rankings based on user satisfaction
3. **Cost Tracking**: Monitor and optimize costs per category
4. **A/B Testing**: Test different ranking configurations
5. **Model Performance Metrics**: Track response time, quality
6. **Caching**: Cache categorization results for similar queries
7. **Custom Prompts**: Allow category-specific system prompts

## Testing

### Unit Tests
- Test AI status message service
- Test query categorization service
- Test routing logic
- Test stream message formatting

### Integration Tests
- Test end-to-end flow
- Test all scenarios (unethical, low rank, high rank)
- Test fallback mechanisms
- Test model selection order

### Performance Tests
- Test categorization speed
- Test streaming performance
- Test concurrent requests

## Monitoring

### Key Metrics
1. **Categorization Accuracy**: Track miscategorizations
2. **Rank Distribution**: Monitor rank assignments
3. **Model Success Rate**: Track which models succeed/fail
4. **Fallback Frequency**: How often fallback is used
5. **Response Time**: Track end-to-end latency
6. **Cost Per Query**: Monitor API costs by category

### Logging
- All categorization results logged
- Model selection decisions logged
- Failures and fallbacks logged
- Query usage recorded in database

## Conclusion

The AI Query Categorization and Ranking System provides intelligent, cost-effective, and reliable AI content generation with comprehensive streaming support and graceful error handling. The system ensures optimal model selection while maintaining ethical standards and providing excellent user experience.

