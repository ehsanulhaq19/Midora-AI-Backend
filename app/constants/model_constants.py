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
        "model_name": "GPT-4o",
        "capability": "Most capable OpenAI general model",
        "input_cost_per_million": 5.00,
        "output_cost_per_million": 15.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4o",
        "generation_category": ["text"],
        "image_path": "/images/providers/openai.png"
    },
    {
        "model_name": "GPT-4o Mini",
        "capability": "Fast and efficient; great default",
        "input_cost_per_million": 0.15,
        "output_cost_per_million": 0.60,
        "provider": "OpenAI",
        "api_model_name": "gpt-4o-mini",
        "generation_category": ["text"],
        "image_path": "/images/providers/openai.png"
    },
    {
        "model_name": "GPT-4 Turbo",
        "capability": "Previous generation high-performance model",
        "input_cost_per_million": 10.00,
        "output_cost_per_million": 30.00,
        "provider": "OpenAI",
        "api_model_name": "gpt-4-turbo",
        "generation_category": ["text"],
        "image_path": "/images/providers/openai.png"
    },
    {
        "model_name": "GPT-3.5 Turbo",
        "capability": "Legacy model for basic tasks",
        "input_cost_per_million": 0.50,
        "output_cost_per_million": 1.50,
        "provider": "OpenAI",
        "api_model_name": "gpt-3.5-turbo",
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
        "input_cost_per_million": "Check Official API Pricing",
        "output_cost_per_million": "Check Official API Pricing",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-pro",
        "generation_category": ["text", "multimodal"],
        "image_path": "/images/providers/google.png"
    },
    {
        "model_name": "Gemini 2.5 Flash",
        "capability": "Our best model for price-performance. Fast, lower-cost, and high-quality for everyday tasks, with a 1M token context window.",
        "input_cost_per_million": "Check Official API Pricing",
        "output_cost_per_million": "Check Official API Pricing",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash",
        "generation_category": ["text", "multimodal"],
        "image_path": "/images/providers/google.png"
    },
    {
        "model_name": "Gemini 2.5 Flash-Lite",
        "capability": "Our most cost-efficient and fastest model in the 2.5 line. Optimized for high-throughput, low-latency, and cost-conscious applications.",
        "input_cost_per_million": "Check Official API Pricing",
        "output_cost_per_million": "Check Official API Pricing",
        "provider": "Gemini",
        "api_model_name": "gemini-2.5-flash-lite",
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
        "api_model_name": "claude-sonnet-4-20250514",
        "generation_category": ["text"],
        "image_path": "/images/providers/anthropic.png"
    },
    {
        "model_name": "Claude 3.7 Sonnet (latest)",
        "capability": "Latest Sonnet with extended thinking capabilities",
        "input_cost_per_million": 3.00,
        "output_cost_per_million": 15.00,
        "provider": "Claude",
        "api_model_name": "claude-3-7-sonnet-latest",
        "generation_category": ["text"],
        "image_path": "/images/providers/anthropic.png"
    },
    {
        "model_name": "Claude 3.5 Sonnet (latest)",
        "capability": "Balanced performance and cost",
        "input_cost_per_million": 3.00,
        "output_cost_per_million": 15.00,
        "provider": "Claude",
        "api_model_name": "claude-3-5-sonnet-latest",
        "generation_category": ["text"],
        "image_path": "/images/providers/anthropic.png"
    },
    {
        "model_name": "Claude 3.5 Haiku (latest)",
        "capability": "Fastest & most affordable Claude",
        "input_cost_per_million": 0.80,
        "output_cost_per_million": 4.00,
        "provider": "Claude",
        "api_model_name": "claude-3-5-haiku-latest",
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
    "Claude": "Claude 4 Sonnet (latest)",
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


# AI Service Provider Category Mapping
# Ranks are distributed across 0-100 with no overlaps between providers or models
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
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 100,
                        "rank_min": 94
                    },
                    {
                        "model_name": "claude-3-7-sonnet-latest",
                        "rank_max": 93,
                        "rank_min": 85
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 84,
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
                        "model_name": "gpt-4o",
                        "rank_max": 75,
                        "rank_min": 67
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 66,
                        "rank_min": 58
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 57,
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 32,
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
                        "model_name": "deepseek-chat",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-reasoner",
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
                "service_provider_name": "deepseek",
                "rank_max": 100,
                "rank_min": 76,
                "models": [
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 100,
                        "rank_min": 88
                    },
                    {
                        "model_name": "deepseek-chat",
                        "rank_max": 87,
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
                        "model_name": "claude-3-7-sonnet-latest",
                        "rank_max": 75,
                        "rank_min": 68
                    },
                    {
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 67,
                        "rank_min": 59
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 58,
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
                        "model_name": "gpt-4o",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 32,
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 25,
                        "rank_min": 17
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 16,
                        "rank_min": 8
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 7,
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
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 100,
                        "rank_min": 92
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 91,
                        "rank_min": 83
                    },
                    {
                        "model_name": "claude-3-7-sonnet-latest",
                        "rank_max": 82,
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
                        "model_name": "gpt-4o",
                        "rank_max": 75,
                        "rank_min": 67
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 66,
                        "rank_min": 58
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 57,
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
                        "model_name": "deepseek-chat",
                        "rank_max": 50,
                        "rank_min": 38
                    },
                    {
                        "model_name": "deepseek-reasoner",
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 25,
                        "rank_min": 17
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 16,
                        "rank_min": 8
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 7,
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 100,
                        "rank_min": 92
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 91,
                        "rank_min": 83
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 82,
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
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 75,
                        "rank_min": 67
                    },
                    {
                        "model_name": "claude-3-7-sonnet-latest",
                        "rank_max": 66,
                        "rank_min": 58
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 57,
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
                        "model_name": "gpt-4o",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 32,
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
                        "model_name": "deepseek-chat",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-reasoner",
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 100,
                        "rank_min": 89
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 88,
                        "rank_min": 77
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 76,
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
                        "model_name": "gpt-4o",
                        "rank_max": 66,
                        "rank_min": 55
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 54,
                        "rank_min": 44
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 43,
                        "rank_min": 34
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 33,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 33,
                        "rank_min": 25
                    },
                    {
                        "model_name": "claude-3-7-sonnet-latest",
                        "rank_max": 24,
                        "rank_min": 16
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 15,
                        "rank_min": 8
                    },
                    {
                        "model_name": "claude-3-5-haiku-latest",
                        "rank_max": 7,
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
                        "model_name": "gpt-4o",
                        "rank_max": 100,
                        "rank_min": 92
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 91,
                        "rank_min": 83
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 82,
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
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 75,
                        "rank_min": 67
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 66,
                        "rank_min": 58
                    },
                    {
                        "model_name": "claude-3-5-haiku-latest",
                        "rank_max": 57,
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
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 32,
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
                        "model_name": "deepseek-chat",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-reasoner",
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
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 100,
                        "rank_min": 92
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 91,
                        "rank_min": 83
                    },
                    {
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 82,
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
                        "rank_min": 63
                    },
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 62,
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
                        "model_name": "gpt-4o-mini",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gpt-3.5-turbo",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "gpt-4o",
                        "rank_max": 32,
                        "rank_min": 26
                    }
                ]
            },
            {
                "service_provider_name": "claude",
                "rank_max": 25,
                "rank_min": 0,
                "models": [
                    {
                        "model_name": "claude-3-5-haiku-latest",
                        "rank_max": 25,
                        "rank_min": 17
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 16,
                        "rank_min": 8
                    },
                    {
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 7,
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
                        "model_name": "gpt-4o",
                        "rank_max": 100,
                        "rank_min": 92
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 91,
                        "rank_min": 83
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 82,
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
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 75,
                        "rank_min": 67
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 66,
                        "rank_min": 58
                    },
                    {
                        "model_name": "claude-3-7-sonnet-latest",
                        "rank_max": 57,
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 32,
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
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 100,
                        "rank_min": 92
                    },
                    {
                        "model_name": "claude-3-7-sonnet-latest",
                        "rank_max": 91,
                        "rank_min": 83
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 82,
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
                        "model_name": "gpt-4o",
                        "rank_max": 75,
                        "rank_min": 67
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 66,
                        "rank_min": 58
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 57,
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 32,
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
                        "model_name": "deepseek-chat",
                        "rank_max": 25,
                        "rank_min": 13
                    },
                    {
                        "model_name": "deepseek-reasoner",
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
                        "model_name": "gpt-4o",
                        "rank_max": 100,
                        "rank_min": 92
                    },
                    {
                        "model_name": "gpt-4o-mini",
                        "rank_max": 91,
                        "rank_min": 83
                    },
                    {
                        "model_name": "gpt-4-turbo",
                        "rank_max": 82,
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
                        "rank_min": 63
                    },
                    {
                        "model_name": "deepseek-reasoner",
                        "rank_max": 62,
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
                        "model_name": "claude-sonnet-4-20250514",
                        "rank_max": 50,
                        "rank_min": 42
                    },
                    {
                        "model_name": "claude-3-5-sonnet-latest",
                        "rank_max": 41,
                        "rank_min": 33
                    },
                    {
                        "model_name": "claude-3-5-haiku-latest",
                        "rank_max": 32,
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
                        "model_name": "gemini-2.5-pro",
                        "rank_max": 25,
                        "rank_min": 17
                    },
                    {
                        "model_name": "gemini-2.5-flash",
                        "rank_max": 16,
                        "rank_min": 8
                    },
                    {
                        "model_name": "gemini-2.5-flash-lite",
                        "rank_max": 7,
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