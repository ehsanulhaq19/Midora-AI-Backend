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
# Updated with current supported model names
# ---------------------------
OPENAI_MODELS = [
    {
        "model_name": "GPT-4o",
        "capability": "Most capable OpenAI general model",
        "input_cost_per_million": 5.00,
        "output_cost_per_million": 15.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4o",  # Updated: Removed date suffix - LangChain uses aliased names
        "generation_category": ["text"],
        "image_path": "/images/providers/openai.png"
    },
    {
        "model_name": "GPT-4o Mini",
        "capability": "Fast and efficient; great default",
        "input_cost_per_million": 0.15,
        "output_cost_per_million": 0.60,
        "provider": "OpenAI",
        "api_model_name": "gpt-4o-mini",  # Updated: Removed date suffix
        "generation_category": ["text"],
        "image_path": "/images/providers/openai.png"
    },
    {
        "model_name": "GPT-4 Turbo",
        "capability": "Previous generation high-performance model",
        "input_cost_per_million": 10.00,
        "output_cost_per_million": 30.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4-turbo",  # Updated: This is the current supported name
        "generation_category": ["text"],
        "image_path": "/images/providers/openai.png"
    },
    {
        "model_name": "GPT-3.5 Turbo",
        "capability": "Legacy model for basic tasks",
        "input_cost_per_million": 0.50,
        "output_cost_per_million": 1.50,
        "provider": "OpenAI",
        "api_model_name": "gpt-3.5-turbo",  # Updated: Standard model name
        "generation_category": ["text"],
        "image_path": "/images/providers/openai.png"
    },
]

# ---------------------------
# Gemini (langchain-google-genai)
# Docs: https://python.langchain.com/docs/integrations/chat/google_generative_ai/
# These model names are correct and supported
# ---------------------------
GEMINI_MODELS = [
    {
        "model_name": "Gemini 2.5 Pro",
        "capability": "Our most advanced reasoning model. Best for highly complex tasks, coding, and multi-turn, long-context conversations (1M token context window).",
        "input_cost_per_million": "Check Official API Pricing", # Note: Input and output costs are for reference only and subject to change. Always verify current prices.
        "output_cost_per_million": "Check Official API Pricing",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-pro", # Stable API name for the latest Pro model
        "generation_category": ["text", "multimodal"],
        "image_path": "/images/providers/google.png"
    },
    {
        "model_name": "Gemini 2.5 Flash",
        "capability": "Our best model for price-performance. Fast, lower-cost, and high-quality for everyday tasks, with a 1M token context window.",
        "input_cost_per_million": "Check Official API Pricing",
        "output_cost_per_million": "Check Official API Pricing",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash", # Stable API name for the latest Flash model
        "generation_category": ["text", "multimodal"],
        "image_path": "/images/providers/google.png"
    },
    {
        "model_name": "Gemini 2.5 Flash-Lite",
        "capability": "Our most cost-efficient and fastest model in the 2.5 line. Optimized for high-throughput, low-latency, and cost-conscious applications.",
        "input_cost_per_million": "Check Official API Pricing",
        "output_cost_per_million": "Check Official API Pricing",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash-lite", # Stable API name for the latest Flash-Lite model
        "generation_category": ["text", "multimodal"],
        "image_path": "/images/providers/google.png"
    },
]

# ---------------------------
# Claude (langchain-anthropic)
# Docs: https://python.langchain.com/docs/integrations/chat/anthropic/
# Updated with current supported model names from Anthropic
# ---------------------------
CLAUDE_MODELS = [
    {
        "model_name": "Claude 4 Sonnet (latest)",
        "capability": "Latest Claude 4 model with advanced capabilities",
        "input_cost_per_million": 3.00,
        "output_cost_per_million": 15.00,
        "provider": "Claude",
        "api_model_name": "claude-sonnet-4-20250514",  # Updated: Current Claude 4 model ID
        "generation_category": ["text"],
        "image_path": "/images/providers/anthropic.png"
    },
    {
        "model_name": "Claude 3.7 Sonnet (latest)",
        "capability": "Latest Sonnet with extended thinking capabilities",
        "input_cost_per_million": 3.00,
        "output_cost_per_million": 15.00,
        "provider": "Claude",
        "api_model_name": "claude-3-7-sonnet-latest",  # Updated: This is correct for latest
        "generation_category": ["text"],
        "image_path": "/images/providers/anthropic.png"
    },
    {
        "model_name": "Claude 3.5 Sonnet (latest)",
        "capability": "Balanced performance and cost",
        "input_cost_per_million": 3.00,
        "output_cost_per_million": 15.00,
        "provider": "Claude",
        "api_model_name": "claude-3-5-sonnet-latest",  # Updated: This is correct for latest
        "generation_category": ["text"],
        "image_path": "/images/providers/anthropic.png"
    },
    {
        "model_name": "Claude 3.5 Haiku (latest)",
        "capability": "Fastest & most affordable Claude",
        "input_cost_per_million": 0.80,
        "output_cost_per_million": 4.00,
        "provider": "Claude",
        "api_model_name": "claude-3-5-haiku-latest",  # Updated: This is correct for latest
        "generation_category": ["text"],
        "image_path": "/images/providers/anthropic.png"
    },
]

# ---------------------------
# DeepSeek (langchain-deepseek)
# Docs: https://python.langchain.com/docs/integrations/chat/deepseek/
# These model names appear correct based on the DeepSeek integration pattern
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
        "image_path": "/images/providers/deepseek.png"
    },
    {
        "model_name": "DeepSeek-Reasoner (R1)",
        "capability": "High reasoning (no tools/structured output)",
        "input_cost_per_million": 0.14,
        "output_cost_per_million": 2.19,
        "provider": "DeepSeek",
        "api_model_name": "deepseek-reasoner",
        "generation_category": ["text"],
        "image_path": "/images/providers/deepseek.png"
    },
]

# All models combined
ALL_MODELS = {
    "OpenAI": OPENAI_MODELS,
    "Gemini": GEMINI_MODELS,
    "Claude": CLAUDE_MODELS,
    "DeepSeek": DEEPSEEK_MODELS,
}

# Default and fallback models - Updated with correct API names
DEFAULT_MODELS = {
    "OpenAI": "GPT-4o",
    "Gemini": "Gemini 2.5 Pro", 
    "Claude": "Claude 4 Sonnet (latest)",  # Updated to use Claude 4
    "DeepSeek": "DeepSeek-Chat (V3)",
}

FALLBACK_MODELS = {
    "OpenAI": "GPT-4o Mini",
    "Gemini": "Gemini 2.5 Flash-Lite",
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