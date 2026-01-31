"""
Model Constants Backup
Contains all model-related constants and configurations for migration purposes
(Aligned to LangChain integration model IDs)
"""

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
        "model_name": "GPT-3.5 Turbo",
        "input_cost_per_million": "0.5",
        "output_cost_per_million": "1.5",
        "provider": "OpenAI",
        "api_model_name": "gpt-3.5-turbo",
        "image_path": "/images/providers/openai.png",
        "release_date": "2022-11-30"
    },
    {
        "model_name": "GPT - 4.1 nano",
        "input_cost_per_million": "0.2",
        "output_cost_per_million": "0.8",
        "provider": "OpenAI",
        "api_model_name": "gpt-4.1-nano",
        "image_path": "/images/providers/openai.png",
        "release_date": "2024-09-01"
    },
    {
        "model_name": "GPT - 4.1 mini",
        "input_cost_per_million": "0.8",
        "output_cost_per_million": "3.2",
        "provider": "OpenAI",
        "api_model_name": "gpt-4.1-mini",
        "image_path": "/images/providers/openai.png",
        "release_date": "2024-09-01"
    },
    {
        "model_name": "GPT - 4.1",
        "input_cost_per_million": "3",
        "output_cost_per_million": "12",
        "provider": "OpenAI",
        "api_model_name": "gpt-4.1",
        "image_path": "/images/providers/openai.png",
        "release_date": "2024-09-01"
    },
    {
        "model_name": "GPT - 5 nano",
        "input_cost_per_million": "0.05",
        "output_cost_per_million": "0.4",
        "provider": "OpenAI",
        "api_model_name": "gpt-5-nano",
        "image_path": "/images/providers/openai.png",
        "release_date": "2025-01-15"
    },
    {
        "model_name": "GPT - 5 mini",
        "input_cost_per_million": "0.25",
        "output_cost_per_million": "2",
        "provider": "OpenAI",
        "api_model_name": "gpt-5-mini",
        "image_path": "/images/providers/openai.png",
        "release_date": "2025-01-15"
    },
    {
        "model_name": "GPT - 5 5.1",
        "input_cost_per_million": "1.2",
        "output_cost_per_million": "10",
        "provider": "OpenAI",
        "api_model_name": "gpt-5.1",
        "image_path": "/images/providers/openai.png",
        "release_date": "2025-01-15"
    },
    {
        "model_name": "GPT - 5 pro",
        "input_cost_per_million": "15",
        "output_cost_per_million": "120",
        "provider": "OpenAI",
        "api_model_name": "gpt-5-pro",
        "image_path": "/images/providers/openai.png",
        "release_date": "2025-01-15"
    },
    {
        "model_name": "GPT-4o Mini",
        "input_cost_per_million": "4",
        "output_cost_per_million": "16",
        "provider": "OpenAI",
        "api_model_name": "gpt-4o-mini",
        "image_path": "/images/providers/openai.png",
        "release_date": "2024-05-13"
    },
    {
        "model_name": "GPT - 5.2",
        "input_cost_per_million": "1.75",
        "output_cost_per_million": "14.00",
        "provider": "OpenAI",
        "api_model_name": "gpt-5.2",
        "image_path": "/images/providers/openai.png",
        "release_date": "2025-12-11"
    },
    {
        "model_name": "GPT - 5.2 Pro",
        "input_cost_per_million": "21.00",
        "output_cost_per_million": "168.00",
        "provider": "OpenAI",
        "api_model_name": "gpt-5.2-pro",
        "image_path": "/images/providers/openai.png",
        "release_date": "2025-12-11"
    }
]

# ---------------------------
# Gemini (langchain-google-genai)
# Docs: https://python.langchain.com/docs/integrations/chat/google_generative_ai/
# These model names are correct and supported
# ---------------------------
GEMINI_MODELS = [
    {
        "model_name": "Gemini 2.0 Flash-Lite",
        "input_cost_per_million": "0.075",
        "output_cost_per_million": "0.3",
        "provider": "Gemini",
        "api_model_name": "gemini-2.0-flash-lite",
        "image_path": "/images/providers/google.png",
        "release_date": "2024-05-14"
    },
    {
        "model_name": "Gemini 2.0 Flash",
        "input_cost_per_million": "0.1",
        "output_cost_per_million": "0.4",
        "provider": "Gemini",
        "api_model_name": "gemini-2.0-flash",
        "image_path": "/images/providers/google.png",
        "release_date": "2024-05-14"
    },
    {
        "model_name": "Gemini 2.5 Flash-Lite",
        "input_cost_per_million": "0.1",
        "output_cost_per_million": "0.4",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash-lite",
        "image_path": "/images/providers/google.png",
        "release_date": "2024-12-11"
    },
    {
        "model_name": "Gemini 2.5 Flash",
        "input_cost_per_million": "0.3",
        "output_cost_per_million": "2.5",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash",
        "image_path": "/images/providers/google.png",
        "release_date": "2024-12-11"
    },
    {
        "model_name": "Gemini 2.5 Pro",
        "input_cost_per_million": "1.25",
        "output_cost_per_million": "10",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-pro",
        "image_path": "/images/providers/google.png",
        "release_date": "2024-12-11"
    },
    {
        "model_name": "Gemini 3 Pro Preview",
        "input_cost_per_million": "2",
        "output_cost_per_million": "12",
        "provider": "Gemini",
        "api_model_name": "gemini-3-pro-preview",
        "image_path": "/images/providers/google.png",
        "release_date": "2025-02-05"
    },
]

# ---------------------------
# Claude (langchain-anthropic)
# Docs: https://python.langchain.com/docs/integrations/chat/anthropic/
# Updated with current supported model names from Anthropic
# ---------------------------
CLAUDE_MODELS = [
    {
        "model_name": "Claude - Haiku 3",
        "input_cost_per_million": "0.25",
        "output_cost_per_million": "1.25",
        "provider": "Claude",
        "api_model_name": "claude-3-haiku-20240307",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2024-03-07"
    },
    {
        "model_name": "Claude - Haiku 3.5",
        "input_cost_per_million": "0.8",
        "output_cost_per_million": "4",
        "provider": "Claude",
        "api_model_name": "claude-3-5-haiku-20241022",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2024-10-22"
    },
    {
        "model_name": "Claude - Haiku 4.5",
        "input_cost_per_million": "1",
        "output_cost_per_million": "5",
        "provider": "Claude",
        "api_model_name": "claude-haiku-4-5-20251001",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2025-10-01"
    },
    {
        "model_name": "Claude - Sonnet 3.7",
        "input_cost_per_million": "3",
        "output_cost_per_million": "15",
        "provider": "Claude",
        "api_model_name": "claude-3-7-sonnet-20250219",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2025-02-19"
    },
    {
        "model_name": "Claude - Sonnet 4.5",
        "input_cost_per_million": "3",
        "output_cost_per_million": "15",
        "provider": "Claude",
        "api_model_name": "claude-sonnet-4-5-20250929",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2025-09-29"
    },
    {
        "model_name": "Claude - Opus 3",
        "input_cost_per_million": "15",
        "output_cost_per_million": "75",
        "provider": "Claude",
        "api_model_name": "claude-3-opus-20240229",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2024-02-29"
    },
    {
        "model_name": "Claude - 4.1",
        "input_cost_per_million": "15",
        "output_cost_per_million": "75",
        "provider": "Claude",
        "api_model_name": "claude-opus-4-1-20250514",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2025-05-14"
    },
    {
        "model_name": "Claude - Opus 4",
        "input_cost_per_million": "15",
        "output_cost_per_million": "75",
        "provider": "Claude",
        "api_model_name": "claude-opus-4-20250514",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2025-05-14"
    },
    {
        "model_name": "Claude - Opus 4.5",
        "input_cost_per_million": "5",
        "output_cost_per_million": "25",
        "provider": "Claude",
        "api_model_name": "claude-opus-4-5-20250514",
        "image_path": "/images/providers/anthropic.png",
        "release_date": "2025-05-14"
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
        "input_cost_per_million": "0.28",
        "output_cost_per_million": "0.42",
        "provider": "DeepSeek",
        "api_model_name": "deepseek-chat",
        "generation_category": ["text"],
        "image_path": "/images/providers/deepseek.png",
        "release_date": "2024-01-29"
    },
    {
        "model_name": "DeepSeek-Reasoner (R1)",
        "capability": "High reasoning (no tools/structured output)",
        "input_cost_per_million": "0.28",
        "output_cost_per_million": "0.42",
        "provider": "DeepSeek",
        "api_model_name": "deepseek-reasoner",
        "generation_category": ["text"],
        "image_path": "/images/providers/deepseek.png",
        "release_date": "2024-06-12"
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
    "OpenAI": "GPT-3.5 Turbo",
    "Gemini": "Gemini 2.0 Flash-Lite",
    "Claude": "Claude - Haiku 3",
    "DeepSeek": "DeepSeek-Chat (V3)",
}

FALLBACK_MODELS = {
    "OpenAI": "GPT-3.5 Turbo",
    "Gemini": "Gemini 2.0 Flash-Lite",
    "Claude": "Claude - Haiku 3",
    "DeepSeek": "DeepSeek-Chat (V3)",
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

# Midora AI model name constant
MIDORA_AI_MODEL_NAME = "Midora AI"


# AI Service Provider Category Mapping
# Ranks are distributed across 0-100 with no overlaps between providers or models
# Updated based on models.csv with all available models
CATEGORY_AI_MAPPING = [
    {
        "category_name": "creative_writing",
        "description": "Creative content like stories, poems, scripts, marketing copy",
        "ai_service_providers": [
            {
                "service_provider_name": "claude",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 84,
                        "rank_min": 78
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 77,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "openai",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 75,
                        "rank_min": 72
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 71,
                        "rank_min": 69
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 68,
                        "rank_min": 66
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 65,
                        "rank_min": 63
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 62,
                        "rank_min": 60
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 59,
                        "rank_min": 57
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 56,
                        "rank_min": 54
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 53,
                        "rank_min": 52
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 51,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "gemini",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 38,
                        "rank_min": 31
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 30,
                        "rank_min": 27
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 26,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 12,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "reasoning_logic",
        "description": "Complex problem-solving, mathematical reasoning, logical analysis",
        "ai_service_providers": [
            {
                "service_provider_name": "claude",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 84,
                        "rank_min": 78
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 77,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "openai",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 75,
                        "rank_min": 72
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 71,
                        "rank_min": 69
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 68,
                        "rank_min": 66
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 65,
                        "rank_min": 63
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 62,
                        "rank_min": 60
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 59,
                        "rank_min": 57
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 56,
                        "rank_min": 54
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 53,
                        "rank_min": 52
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 51,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "gemini",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 38,
                        "rank_min": 31
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 30,
                        "rank_min": 27
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 26,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 12,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "code_generation",
        "description": "Writing, debugging, and explaining code across languages",
        "ai_service_providers": [
            {
                "service_provider_name": "claude",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 84,
                        "rank_min": 78
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 77,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "openai",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 75,
                        "rank_min": 72
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 71,
                        "rank_min": 69
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 68,
                        "rank_min": 66
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 65,
                        "rank_min": 63
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 62,
                        "rank_min": 60
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 59,
                        "rank_min": 57
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 56,
                        "rank_min": 54
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 53,
                        "rank_min": 52
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 51,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 50,
                        "rank_min": 38
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 37,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "gemini",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 25,
                        "rank_min": 22
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 21,
                        "rank_min": 18
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 17,
                        "rank_min": 14
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 13,
                        "rank_min": 6
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 5,
                        "rank_min": 2
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 1,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "long_context_analysis",
        "description": "Processing large documents, multi-document analysis, extensive context",
        "ai_service_providers": [
            {
                "service_provider_name": "gemini",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 88,
                        "rank_min": 81
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 80,
                        "rank_min": 77
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 76,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 75,
                        "rank_min": 68
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 67,
                        "rank_min": 64
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 63,
                        "rank_min": 60
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 59,
                        "rank_min": 56
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 55,
                        "rank_min": 53
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 52,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "openai",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 38,
                        "rank_min": 35
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 34,
                        "rank_min": 31
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 30,
                        "rank_min": 28
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 27,
                        "rank_min": 27
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 26,
                        "rank_min": 26
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 25,
                        "rank_min": 25
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 24,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 24,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 12,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "multimodal_vision",
        "description": "Image analysis, visual understanding, image-to-text tasks",
        "ai_service_providers": [
            {
                "service_provider_name": "gemini",
                "rank_max": 100,
                "rank_min": 67,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 100,
                        "rank_min": 96
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 95,
                        "rank_min": 91
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 90,
                        "rank_min": 86
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 85,
                        "rank_min": 76
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 75,
                        "rank_min": 69
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 68,
                        "rank_min": 67
                    }
                ]
            },
            {
                "service_provider_name": "openai",
                "rank_max": 66,
                "rank_min": 34,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 66,
                        "rank_min": 62
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 61,
                        "rank_min": 57
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 56,
                        "rank_min": 52
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 51,
                        "rank_min": 47
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 46,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 41,
                        "rank_min": 38
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 37,
                        "rank_min": 36
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 35,
                        "rank_min": 34
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 33,
                        "rank_min": 33
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 32,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 32,
                        "rank_min": 29
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 28,
                        "rank_min": 25
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 24,
                        "rank_min": 21
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 20,
                        "rank_min": 17
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 16,
                        "rank_min": 10
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 9,
                        "rank_min": 7
                    },
                    {
                        "model_name": "claude-haiku-4-5-20251001",
                        "rank_max": 6,
                        "rank_min": 4
                    },
                    {
                        "model_name": "claude-3-5-haiku-20241022",
                        "rank_max": 3,
                        "rank_min": 2
                    },
                    {
                        "model_name": "claude-3-haiku-20240307",
                        "rank_max": 1,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "conversational_chat",
        "description": "Natural dialogue, Q&A, general assistance, casual conversation",
        "ai_service_providers": [
            {
                "service_provider_name": "openai",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 84,
                        "rank_min": 81
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 80,
                        "rank_min": 78
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 77,
                        "rank_min": 77
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 76,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 75,
                        "rank_min": 72
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 71,
                        "rank_min": 68
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 67,
                        "rank_min": 64
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 63,
                        "rank_min": 60
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 59,
                        "rank_min": 53
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 52,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "gemini",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 38,
                        "rank_min": 31
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 30,
                        "rank_min": 27
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 26,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 12,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "fast_simple_tasks",
        "description": "Quick responses, simple queries, high-throughput needs, cost-efficient tasks",
        "ai_service_providers": [
            {
                "service_provider_name": "gemini",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 96,
                        "rank_min": 89
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 84,
                        "rank_min": 78
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 77,
                        "rank_min": 77
                    },
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 76,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "openai",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 75,
                        "rank_min": 72
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 71,
                        "rank_min": 69
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 68,
                        "rank_min": 66
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 65,
                        "rank_min": 63
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 62,
                        "rank_min": 60
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 59,
                        "rank_min": 57
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 56,
                        "rank_min": 54
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 53,
                        "rank_min": 52
                    },
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 51,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "claude-3-haiku-20240307",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "claude-3-5-haiku-20241022",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "claude-haiku-4-5-20251001",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 38,
                        "rank_min": 35
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 34,
                        "rank_min": 31
                    },
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 30,
                        "rank_min": 27
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 26,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 12,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "data_analysis",
        "description": "Analyzing datasets, extracting insights, statistical analysis, data summarization",
        "ai_service_providers": [
            {
                "service_provider_name": "openai",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 84,
                        "rank_min": 81
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 80,
                        "rank_min": 78
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 77,
                        "rank_min": 77
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 76,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 75,
                        "rank_min": 72
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 71,
                        "rank_min": 68
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 67,
                        "rank_min": 64
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 63,
                        "rank_min": 60
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 59,
                        "rank_min": 53
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 52,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "gemini",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 38,
                        "rank_min": 31
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 30,
                        "rank_min": 27
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 26,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 12,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "technical_documentation",
        "description": "Creating documentation, technical writing, API docs, user guides",
        "ai_service_providers": [
            {
                "service_provider_name": "claude",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 84,
                        "rank_min": 78
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 77,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "openai",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 75,
                        "rank_min": 72
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 71,
                        "rank_min": 69
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 68,
                        "rank_min": 66
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 65,
                        "rank_min": 63
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 62,
                        "rank_min": 60
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 59,
                        "rank_min": 57
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 56,
                        "rank_min": 54
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 53,
                        "rank_min": 52
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 51,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "gemini",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 38,
                        "rank_min": 31
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 30,
                        "rank_min": 27
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 26,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 12,
                        "rank_min": 0
                    }
                ]
            }
        ]
    },
    {
        "category_name": "tool_function_calling",
        "description": "Structured outputs, API calls, tool usage, function execution",
        "ai_service_providers": [
            {
                "service_provider_name": "openai",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "gpt-5-pro",
                        "rank_max": 100,
                        "rank_min": 97
                    },
                    {
                        "model_name": "gpt-4.1",
                        "rank_max": 96,
                        "rank_min": 93
                    },
                    {
                        "model_name": "gpt-5.1",
                        "rank_max": 92,
                        "rank_min": 89
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 88,
                        "rank_min": 85
                    },
                    {
                        "model_name": "gpt-4.1-mini",
                        "rank_max": 84,
                        "rank_min": 81
                    },
                    {
                        "model_name": "gpt-4.1-nano",
                        "rank_max": 80,
                        "rank_min": 78
                    },
                    {
                        "model_name": "gpt-5-mini",
                        "rank_max": 77,
                        "rank_min": 77
                    },
                    {
                        "model_name": "gpt-5-nano",
                        "rank_max": 76,
                        "rank_min": 76
                    }
                ]
            },
            {
                "service_provider_name": "deepseek",
                "rank_max": 75,
                "rank_min": 51,
                "models": [
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 75,
                        "rank_min": 51
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 50,
                "rank_min": 26,
                "models": [
                    {
                        "model_name": "claude-opus-4-5-20250514",
                        "rank_max": 50,
                        "rank_min": 47
                    },
                    {
                        "model_name": "claude-opus-4-20250514",
                        "rank_max": 46,
                        "rank_min": 43
                    },
                    {
                        "model_name": "claude-3-opus-20240229",
                        "rank_max": 42,
                        "rank_min": 39
                    },
                    {
                        "model_name": "claude-opus-4-1-20250514",
                        "rank_max": 38,
                        "rank_min": 35
                    },
                    {
                        "model_name": "claude-sonnet-4-5-20250929",
                        "rank_max": 34,
                        "rank_min": 28
                    },
                    {
                        "model_name": "claude-3-7-sonnet-20250219",
                        "rank_max": 27,
                        "rank_min": 27
                    },
                    {
                        "model_name": "claude-haiku-4-5-20251001",
                        "rank_max": 26,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "gemini",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "gemini-3-pro-preview",
                        "rank_max": 25,
                        "rank_min": 22
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 21,
                        "rank_min": 18
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 17,
                        "rank_min": 14
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 13,
                        "rank_min": 6
                    },
                    {
                        "model_name": "gemini-2.0-flash",
                        "rank_max": 5,
                        "rank_min": 2
                    },
                    {
                        "model_name": "gemini-2.0-flash-lite",
                        "rank_max": 1,
                        "rank_min": 0
                    }
                ]
            }
        ]
    }
]

AI_STATUS_MESSAGE_TYPES = {
    "analyzing": [
        "analyzing_query",
        "understanding_request",
        "processing_input",
        "reading_question",
        "getting_context",
        "interpreting_meaning",
        "breaking_down_request",
        "scanning_message",
        "extracting_key_details",
        "thinking_through_query"
    ],
    
    "model_selection": [
        "picking_best_model",
        "matching_with_engine",
        "comparing_model_strengths",
        "selecting_suitable_ai",
        "evaluating_ai_options",
        "routing_to_model",
        "finding_smartest_brain",
        "choosing_for_accuracy",
        "determining_best_fit",
        "ready_to_generate"
    ],
    
    "generating": [
        "generating_reply",
        "crafting_answer",
        "forming_response",
        "composing_output",
        "writing_answer",
        "building_response",
        "creating_text",
        "assembling_reply",
        "finalizing_output",
        "almost_done"
    ],
    
    "progress": [
        "working_on_it",
        "please_wait",
        "almost_there",
        "getting_ready",
        "loading_results",
        "hold_on",
        "fine_tuning",
        "preparing_details",
        "stay_with_me",
        "on_it"
    ]
}