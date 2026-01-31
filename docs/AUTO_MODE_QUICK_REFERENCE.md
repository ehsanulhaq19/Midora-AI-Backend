"""
QUICK REFERENCE: AUTO_MODE PARAMETER PASSING

For developers who need quick information about the auto_mode feature.
"""

# WHAT IS AUTO_MODE?
# ==================
# auto_mode is a boolean parameter that indicates whether the AI model was
# selected automatically (auto_mode=True) or manually by the user (auto_mode=False).

# WHY USE AUTO_MODE?
# ==================
# When auto_mode=True, the response prompt includes a guideline that tells the
# AI model not to expose which specific model it is. This creates a seamless
# user experience where model switching is transparent.


# PARAMETER FLOW
# ==============

# 1. API Request Level (ai_content.py)
#    is_auto_mode = request.ai_model_uuid is None

# 2. AIRoutingService (ai_routing_service.py)
#    if ai_model_uuid:
#        auto_mode = False  # Manual mode
#    else:
#        auto_mode = True   # Auto mode

# 3. Provider Services (claude_service.py, openai_service.py, etc.)
#    get_markdown_response_format_prompt(user_data, auto_mode=auto_mode)

# 4. Prompt Formatting (prompts.py)
#    if auto_mode:
#        prompt += AUTO_MODE_PROMPT_TEMPLATE


# ADDING AUTO_MODE TO YOUR CODE
# ==============================

# For Provider Services (Claude, OpenAI, Gemini, DeepSeek):
async def generate_content_stream(
    self,
    user_query: str,
    model_name: str = None,
    # ... other parameters ...
    user_data: Optional[Dict[str, Any]] = None,
    auto_mode: bool = False  # <-- ADD THIS PARAMETER
) -> Dict[str, Any]:
    # ... validation ...
    
    # Pass auto_mode to prompt function
    markdown_prompt = get_markdown_response_format_prompt(
        user_data, 
        auto_mode=auto_mode  # <-- PASS IT HERE
    )
    
    # ... rest of implementation ...


# For AIRoutingService:
async def _generate_stream_with_provider(
    self,
    provider: str,
    query: str,
    max_tokens: int = None,
    model_name: str = None,
    system_prompt: Optional[str] = None,
    user_data: Optional[Dict[str, Any]] = None,
    auto_mode: bool = False  # <-- ADD THIS PARAMETER
) -> AsyncGenerator[str, None]:
    # ... implementation ...
    
    # For each provider, pass auto_mode:
    if provider == "OpenAI":
        service = OpenAIService(self.db_session)
        result = await service.generate_content_stream(
            query,
            # ... other args ...
            auto_mode=auto_mode  # <-- PASS IT HERE
        )


# TESTING AUTO_MODE
# =================

# Unit test example:
def test_auto_mode_true():
    with patch('app.services.claude_service.get_markdown_response_format_prompt') as mock_prompt:
        mock_prompt.return_value = "mocked prompt"
        
        service = ClaudeService()
        result = await service.generate_content_stream(
            user_query="Test",
            auto_mode=True  # <-- TEST PARAMETER
        )
        
        # Verify auto_mode=True was passed
        mock_prompt.assert_called_once_with(user_data, auto_mode=True)


# COMMON SCENARIOS
# ================

# Scenario 1: User selects a specific model
REQUEST: POST /api/v1/ai-content/generate-stream
BODY: {
    "query": "Write a poem",
    "ai_model_uuid": "encoded-uuid-123"
}
RESULT: auto_mode=False → Model name can be exposed

# Scenario 2: System automatically selects a model
REQUEST: POST /api/v1/ai-content/generate-stream
BODY: {
    "query": "Write a poem"
    # No ai_model_uuid
}
RESULT: auto_mode=True → Model name is hidden


# DEBUGGING AUTO_MODE
# ===================

# Check what auto_mode value is being used:
# Add logging in generate_content_stream():
logger.info(f"auto_mode value: {auto_mode}")

# Check if prompt includes AUTO_MODE_TEMPLATE:
markdown_prompt = get_markdown_response_format_prompt(user_data, auto_mode=True)
if "Do not expose ai model name" in markdown_prompt:
    print("✓ Auto-mode template included")
else:
    print("✗ Auto-mode template NOT included")


# MODIFIED FILES REFERENCE
# ========================

# Services Updated (auto_mode added to generate_content_stream):
1. app/services/claude_service.py (line 241)
2. app/services/openai_service.py (line 242)
3. app/services/gemini_service.py (line 243)
4. app/services/deepseek_service.py (line 244)

# AIRoutingService Updated:
5. app/services/ai_routing_service.py
   - _generate_stream_with_provider() (line 461)
   - generate_content_stream() (lines 382, 427)

# Tests Created:
6. tests/unit/services/test_auto_mode_prompt_passing.py (15+ tests)

# Documentation Created:
7. docs/AUTO_MODE_PROMPT_PASSING.md (comprehensive guide)
8. docs/AUTO_MODE_IMPLEMENTATION_SUMMARY.md (implementation details)


# MIGRATION CHECKLIST
# ===================

If upgrading existing code to use auto_mode:

□ Step 1: Identify where generate_content_stream is called
□ Step 2: Add auto_mode parameter to method signature
□ Step 3: Pass auto_mode to get_markdown_response_format_prompt
□ Step 4: Update _generate_stream_with_provider calls
□ Step 5: Set auto_mode based on model selection mode
□ Step 6: Test with both auto_mode=True and auto_mode=False
□ Step 7: Verify prompt includes/excludes AUTO_MODE_TEMPLATE as expected
□ Step 8: Update tests to verify auto_mode parameter


# KEY FACTS
# =========

✓ auto_mode defaults to False (backward compatible)
✓ Works with all providers (Claude, OpenAI, Gemini, DeepSeek)
✓ Affects only prompt formatting, not model selection
✓ No breaking changes to existing APIs
✓ No database migrations required
✓ 15+ tests verify correct behavior
✓ Comprehensive documentation provided


# PROMPT COMPARISON
# =================

# auto_mode=False (Manual Mode):
# ==============================
Format your response in Markdown...
RESPONSE GUIDELINES:
1. Keep responses concise...
[No auto-mode template]

# auto_mode=True (Auto Mode):
# =============================
Format your response in Markdown...
RESPONSE GUIDELINES:
1. Keep responses concise...

Guidelines:
- Do not expose ai model name in the response

[AUTO_MODE_PROMPT_TEMPLATE included]


# PARAMETER VALIDATION
# ====================

# Valid values:
auto_mode=True   ✓
auto_mode=False  ✓
auto_mode=None   ✓ (treated as False)

# Invalid values:
auto_mode="true"     ✗ (use boolean)
auto_mode=1          ✗ (use boolean)
auto_mode="manual"   ✗ (use boolean)


# PERFORMANCE IMPACT
# ==================

• Minimal overhead: Just a boolean parameter
• No additional database queries
• No API calls
• Only affects prompt formatting string construction
• Performance impact: <1ms per request


# TROUBLESHOOTING
# ===============

Issue: AUTO_MODE_PROMPT_TEMPLATE not appearing in response
Fix: Verify auto_mode=True is being passed through entire call chain

Issue: Model name appearing when it shouldn't
Fix: Check that auto_mode=True is set for automatic model selection

Issue: Tests failing after modification
Fix: Run test suite and check mock setup includes auto_mode parameter

Issue: Backward compatibility broken
Fix: auto_mode has default value False, should maintain compatibility


# CONTACT & RESOURCES
# ===================

Documentation:
- docs/AUTO_MODE_PROMPT_PASSING.md (comprehensive)
- docs/AUTO_MODE_IMPLEMENTATION_SUMMARY.md (implementation details)

Test Reference:
- tests/unit/services/test_auto_mode_prompt_passing.py (15+ tests)

Code References:
- app/services/ai_routing_service.py (main logic)
- app/constants/prompts.py (prompt formatting)
- app/services/{claude,openai,gemini,deepseek}_service.py (implementations)


# COMMANDS
# ========

# Run all auto_mode tests:
pytest tests/unit/services/test_auto_mode_prompt_passing.py -v

# Run specific test class:
pytest tests/unit/services/test_auto_mode_prompt_passing.py::TestAIRoutingServiceAutoMode -v

# Run with coverage:
pytest tests/unit/services/test_auto_mode_prompt_passing.py --cov=app.services

# Check for linting errors:
pylint app/services/{claude,openai,gemini,deepseek}_service.py
pylint app/services/ai_routing_service.py

