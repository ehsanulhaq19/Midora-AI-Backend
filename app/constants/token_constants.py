"""
Token Constants
Contains all token-related constants and configurations for AI services
"""

# Default token limits for different AI providers
DEFAULT_MAX_TOKENS = {
    "OpenAI": 15000,
    "Gemini": 15000,
    "Claude": 15000,
    "DeepSeek": 15000
}

# Maximum token limits for different AI providers
MAX_TOKEN_LIMITS = {
    "OpenAI": {
        "GPT-4o": 15000,
        "GPT-4o Mini": 15000,
        "GPT-4 Turbo": 15000
    },
    "Gemini": {
        "Gemini 2.5 Pro": 15000,
        "Gemini 2.5 Flash": 15000,
        "Gemini 2.5 Flash-Lite": 15000
    },
    "Claude": {
        "Claude Opus 4": 15000,
        "Claude Sonnet 4": 15000,
        "Claude Haiku 3.5": 15000
    },
    "DeepSeek": {
        "DeepSeek-Reasoner (R1-0528)": 15000,
        "DeepSeek-Chat (V3-0324)": 15000,
        "DeepSeek-V2.5": 15000
    }
}

# Default temperature settings
DEFAULT_TEMPERATURE = 0.7

# Context window management
CONTEXT_WINDOW_BUFFER = 1000  # Buffer tokens to leave for safety
CONTEXT_WINDOW_RATIO = 0.8    # Use 80% of available context window
