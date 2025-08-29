"""
Model Constants
Contains all model-related constants and configurations
(Aligned to LangChain integration model IDs)
"""

from app.constants.error_messages import ERROR_MESSAGES

# Query Categories
QUERY_CATEGORIES = {
    "CODE": "code",
    "CREATIVE": "creative",
    "ANALYTICAL": "analytical",
    "GENERAL": "general",
    "UNETHICAL": "unethical",
}

# AI Providers
PROVIDERS = {
    "OPENAI": "OpenAI",
    "GEMINI": "Gemini",
    "CLAUDE": "Claude",
    "DEEPSEEK": "DeepSeek",
}

# ---------------------------
# OpenAI (langchain-openai)
# Docs: https://python.langchain.com/docs/integrations/chat/openai/
# ---------------------------
OPENAI_MODELS = [
    {
        "model_name": "GPT-4o",
        "capability": "Most capable OpenAI general model",
        "input_cost_per_million": 5.00,   # update if you use pricing logic
        "output_cost_per_million": 15.00, # update if you use pricing logic
        "provider": "OpenAI",
        "api_model_name": "gpt-4o",
        "generation_category": ["text"],
    },
    {
        "model_name": "GPT-4o Mini",
        "capability": "Fast and efficient; great default",
        "input_cost_per_million": 0.15,
        "output_cost_per_million": 0.60,
        "provider": "OpenAI",
        "api_model_name": "gpt-4o-mini",
        "generation_category": ["text"],
    },
    {
        "model_name": "GPT-4.1",
        "capability": "High-performance reasoning & tools",
        "input_cost_per_million": 5.00,
        "output_cost_per_million": 15.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4.1",
        "generation_category": ["text"],
    },
    {
        "model_name": "GPT-4.1 Mini",
        "capability": "Smaller, cheaper 4.1 family model",
        "input_cost_per_million": 1.00,
        "output_cost_per_million": 5.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4.1-mini",
        "generation_category": ["text"],
    },
]

# ---------------------------
# Gemini (langchain-google-genai)
# Docs: https://python.langchain.com/docs/integrations/chat/google_generative_ai/
# Supported examples include gemini-1.5-pro / gemini-1.5-flash / gemini-1.5-flash-8b
# ---------------------------
GEMINI_MODELS = [
    {
        "model_name": "Gemini 1.5 Pro",
        "capability": "Most capable Gemini model (1.5)",
        "input_cost_per_million": 3.50,
        "output_cost_per_million": 10.50,
        "provider": "Gemini",
        "api_model_name": "gemini-1.5-pro",
        "generation_category": ["text"],
    },
    {
        "model_name": "Gemini 1.5 Flash",
        "capability": "Fast, lower cost general model",
        "input_cost_per_million": 0.075,
        "output_cost_per_million": 0.30,
        "provider": "Gemini",
        "api_model_name": "gemini-1.5-flash",
        "generation_category": ["text"],
    },
    {
        "model_name": "Gemini 1.5 Flash-8B",
        "capability": "Small, very low cost",
        "input_cost_per_million": 0.02,
        "output_cost_per_million": 0.08,
        "provider": "Gemini",
        "api_model_name": "gemini-1.5-flash-8b",
        "generation_category": ["text"],
    },
]

# ---------------------------
# Claude (langchain-anthropic)
# Docs: https://python.langchain.com/docs/integrations/chat/anthropic/
# Prefer the "-latest" aliases which Anthropic maintains.
# ---------------------------
CLAUDE_MODELS = [
    {
        "model_name": "Claude 3.7 Sonnet (latest)",
        "capability": "Newest Sonnet; strong coding & reasoning",
        "input_cost_per_million": 3.00,
        "output_cost_per_million": 15.00,
        "provider": "Claude",
        "api_model_name": "claude-3-7-sonnet-latest",
        "generation_category": ["text"],
    },
    {
        "model_name": "Claude 3.5 Sonnet (latest)",
        "capability": "Balanced performance and cost",
        "input_cost_per_million": 3.00,
        "output_cost_per_million": 15.00,
        "provider": "Claude",
        "api_model_name": "claude-3-5-sonnet-latest",
        "generation_category": ["text"],
    },
    {
        "model_name": "Claude 3.5 Haiku (latest)",
        "capability": "Fastest & most affordable Claude",
        "input_cost_per_million": 0.80,
        "output_cost_per_million": 4.00,
        "provider": "Claude",
        "api_model_name": "claude-3-5-haiku-latest",
        "generation_category": ["text"],
    },
]

# ---------------------------
# DeepSeek (langchain-deepseek)
# Docs: https://python.langchain.com/docs/integrations/chat/deepseek/
# ---------------------------
DEEPSEEK_MODELS = [
    {
        "model_name": "DeepSeek-Chat (V3)",
        "capability": "General conversation & tools (V3)",
        "input_cost_per_million": 0.07,
        "output_cost_per_million": 1.10,
        "provider": "DeepSeek",
        "api_model_name": "deepseek-chat",
        "generation_category": ["text"],
    },
    {
        "model_name": "DeepSeek-Reasoner (R1)",
        "capability": "High reasoning (no tools/structured output)",
        "input_cost_per_million": 0.14,
        "output_cost_per_million": 2.19,
        "provider": "DeepSeek",
        "api_model_name": "deepseek-reasoner",
        "generation_category": ["text"],
    },
]

# All models combined
ALL_MODELS = {
    "OpenAI": OPENAI_MODELS,
    "Gemini": GEMINI_MODELS,
    "Claude": CLAUDE_MODELS,
    "DeepSeek": DEEPSEEK_MODELS,
}

# Default and fallback models
DEFAULT_MODELS = {
    "OpenAI": "GPT-4o",
    "Gemini": "Gemini 1.5 Pro",
    "Claude": "Claude 3.7 Sonnet (latest)",
    "DeepSeek": "DeepSeek-Chat (V3)",
}

FALLBACK_MODELS = {
    "OpenAI": "GPT-4o Mini",
    "Gemini": "Gemini 1.5 Flash-8B",
    "Claude": "Claude 3.5 Haiku (latest)",
    "DeepSeek": "DeepSeek-Reasoner (R1)",
}

# Category to provider mapping (unchanged)
CATEGORY_PROVIDER_MAPPING = {
    QUERY_CATEGORIES["CODE"]: PROVIDERS["CLAUDE"],
    QUERY_CATEGORIES["CREATIVE"]: PROVIDERS["GEMINI"],
    QUERY_CATEGORIES["ANALYTICAL"]: PROVIDERS["OPENAI"],
    QUERY_CATEGORIES["GENERAL"]: PROVIDERS["OPENAI"],
    QUERY_CATEGORIES["UNETHICAL"]: None,  # No provider for unethical queries
}

FALLBACK_PROVIDER = PROVIDERS["DEEPSEEK"]
