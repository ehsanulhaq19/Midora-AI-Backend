"""
User Constants
Contains user-related constants including supported languages
"""

SUPPORTED_LANGUAGES = {
    "English": "English",
    "Chinese": "Chinese",
    "German": "German",
    "Arabic": "Arabic"
}

ALLOWED_LANGUAGE_NAMES = list(SUPPORTED_LANGUAGES.keys())

DEFAULT_LANGUAGE = "English"

def is_valid_language(language: str) -> bool:
    """
    Check if the provided language is supported.
    
    Args:
        language: Language name to validate
        
    Returns:
        bool: True if language is supported, False otherwise
    """
    if not language:
        return False
    return language in SUPPORTED_LANGUAGES

