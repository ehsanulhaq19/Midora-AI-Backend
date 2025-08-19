"""
Model Constants
Contains all model-related constants and configurations
"""

from app.constants.error_messages import ERROR_MESSAGES

# Query Categories
QUERY_CATEGORIES = {
    "CODE": "code",
    "CREATIVE": "creative", 
    "ANALYTICAL": "analytical",
    "GENERAL": "general",
    "UNETHICAL": "unethical"
}

# AI Providers
PROVIDERS = {
    "OPENAI": "OpenAI",
    "GEMINI": "Gemini", 
    "CLAUDE": "Claude",
    "DEEPSEEK": "DeepSeek"
}

# OpenAI Models
OPENAI_MODELS = [
    {
        "model_name": "GPT-4o",
        "capability": "Most capable model; best for complex tasks",
        "input_cost_per_million": 2.50,
        "output_cost_per_million": 10.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4o",
        "generation_category": ["text"],
    },
    {
        "model_name": "GPT-4o Mini",
        "capability": "Fast and efficient; good for most tasks",
        "input_cost_per_million": 0.15,
        "output_cost_per_million": 0.60,
        "provider": "OpenAI", 
        "api_model_name": "gpt-4o-mini",
        "generation_category": ["text"],
    },
    {
        "model_name": "GPT-4 Turbo",
        "capability": "High performance; good for complex reasoning",
        "input_cost_per_million": 10.00,
        "output_cost_per_million": 30.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4-turbo",
        "generation_category": ["text"],
    }
]

# Gemini Models
GEMINI_MODELS = [
    {
        "model_name": "Gemini 2.5 Pro",
        "capability": "Most capable Gemini model; best for complex tasks",
        "input_cost_per_million": 3.50,
        "output_cost_per_million": 10.50,
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-pro",
        "generation_category": ["text"],
    },
    {
        "model_name": "Gemini 2.5 Flash",
        "capability": "Fast and efficient; good for most tasks",
        "input_cost_per_million": 0.075,
        "output_cost_per_million": 0.30,
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash",
        "generation_category": ["text"],
    },
    {
        "model_name": "Gemini 2.5 Flash-Lite",
        "capability": "Fastest and most affordable; good for simple tasks",
        "input_cost_per_million": 0.025,
        "output_cost_per_million": 0.10,
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash-lite",
        "generation_category": ["text"],
    }
]

# Claude Models
CLAUDE_MODELS = [
    {
        "model_name": "Claude Opus 4",
        "capability": "Most intelligent; best for complex coding/AI agents",
        "input_cost_per_million": 15.0,
        "output_cost_per_million": 75.0,
        "provider": "Anthropic",
        "api_model_name": "claude-3-5-opus-20241022",
        "generation_category": ["text"],
    },
    {
        "model_name": "Claude Sonnet 4",
        "capability": "Balanced performance and economy",
        "input_cost_per_million": 3.0,
        "output_cost_per_million": 15.0,
        "provider": "Anthropic",
        "api_model_name": "claude-3-5-sonnet-20241022",
        "generation_category": ["text"],
    },
    {
        "model_name": "Claude Haiku 3.5",
        "capability": "Fastest, most affordable in Claude lineup",
        "input_cost_per_million": 0.80,
        "output_cost_per_million": 4.0,
        "provider": "Anthropic",
        "api_model_name": "claude-3-5-haiku-20241022",
        "generation_category": ["text"],
    }
]

# DeepSeek Models — retain original
DEEPSEEK_MODELS = [
    {
        "model_name": "DeepSeek-Reasoner (R1-0528)",
        "capability": "High reasoning with chain-of-thought; context caching",
        "input_cost_per_million": 0.14,
        "output_cost_per_million": 2.19,
        "provider": "DeepSeek",
        "api_model_name": "deepseek-reasoner",
        "generation_category": ["text"],
    },
    {
        "model_name": "DeepSeek-Chat (V3-0324)",
        "capability": "General conversation model; efficient",
        "input_cost_per_million": 0.07,
        "output_cost_per_million": 1.10,
        "provider": "DeepSeek",
        "api_model_name": "deepseek-chat",
        "generation_category": ["text"],
    },
    {
        "model_name": "DeepSeek-V2.5",
        "capability": "General-purpose & coding hybrid; solid performance",
        "input_cost_per_million": 0.14,
        "output_cost_per_million": 0.28,
        "provider": "DeepSeek",
        "api_model_name": "deepseek-v2.5",
        "generation_category": ["text"],
    }
]

# All models combined
ALL_MODELS = {
    "OpenAI": OPENAI_MODELS,
    "Gemini": GEMINI_MODELS,
    "Claude": CLAUDE_MODELS,
    "DeepSeek": DEEPSEEK_MODELS
}

# Default and fallback models (retained)
DEFAULT_MODELS = {
    "OpenAI": "GPT-4o",
    "Gemini": "Gemini 2.5 Pro",
    "Claude": "Claude Sonnet 4",
    "DeepSeek": "DeepSeek-Chat (V3-0324)"
}

FALLBACK_MODELS = {
    "OpenAI": "GPT-4o Mini",
    "Gemini": "Gemini 2.5 Flash-Lite",
    "Claude": "Claude Haiku 3.5",
    "DeepSeek": "DeepSeek-V2.5"
}

# Category to provider mapping (unchanged)
CATEGORY_PROVIDER_MAPPING = {
    QUERY_CATEGORIES["CODE"]: PROVIDERS["CLAUDE"],
    QUERY_CATEGORIES["CREATIVE"]: PROVIDERS["GEMINI"],
    QUERY_CATEGORIES["ANALYTICAL"]: PROVIDERS["OPENAI"],
    QUERY_CATEGORIES["GENERAL"]: PROVIDERS["OPENAI"],
    QUERY_CATEGORIES["UNETHICAL"]: None  # No provider for unethical queries
}

FALLBACK_PROVIDER = PROVIDERS["DEEPSEEK"]
