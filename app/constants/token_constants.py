"""
Token Constants
Contains all token-related constants and configurations for AI services
"""

# Default token limits for different AI providers
DEFAULT_MAX_TOKENS = {
    "OpenAI": 100000,
    "Gemini": 100000,
    "Claude": 100000,
    "DeepSeek": 100000
}

# Maximum token limits for different AI providers
MAX_TOKEN_LIMITS = {
    "OpenAI": {
        "GPT-4o": 128000,
        "GPT-4o Mini": 128000,
        "GPT-4 Turbo": 128000
    },
    "Gemini": {
        "Gemini 2.5 Pro": 1000000,
        "Gemini 2.5 Flash": 1000000,
        "Gemini 2.5 Flash-Lite": 1000000
    },
    "Claude": {
        "Claude Opus 4": 200000,
        "Claude Sonnet 4": 200000,
        "Claude Haiku 3.5": 200000
    },
    "DeepSeek": {
        "DeepSeek-Reasoner (R1-0528)": 128000,
        "DeepSeek-Chat (V3-0324)": 128000,
        "DeepSeek-V2.5": 128000
    }
}

# Default temperature settings
DEFAULT_TEMPERATURE = 0.7

# Context window management
CONTEXT_WINDOW_BUFFER = 1000  # Buffer tokens to leave for safety
CONTEXT_WINDOW_RATIO = 0.8    # Use 80% of available context window
