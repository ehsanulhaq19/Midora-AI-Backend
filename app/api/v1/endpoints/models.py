# backend/app/api/v1/endpoints/models.py - UPDATED to use SmartModelSelector

import httpx
from fastapi import APIRouter, HTTPException, Depends
from app.core.config import Settings, get_settings
from app.services.smart_model_selector import SmartModelSelector  # ADD THIS IMPORT

router = APIRouter()

@router.get("/models/available", tags=["Models"])
async def get_available_models(settings: Settings = Depends(get_settings)):
    """
    Get available models using SmartModelSelector instead of hardcoded lists
    This ensures consistency with your /api/ai/available endpoint
    """
    try:
        # Use your SmartModelSelector instead of hardcoded logic
        curated_models = await SmartModelSelector.get_curated_models(
            settings,
            max_per_provider=3  # Get more models for this endpoint
        )

        final_structure = []

        # Build response structure (same format as before)
        if curated_models['openai']:
            final_structure.append({
                "category": "OpenAI GPT",
                "icon": "🤖",
                "models": curated_models['openai']
            })

        if curated_models['anthropic']:
            final_structure.append({
                "category": "Claude (Anthropic)",
                "icon": "🧠",
                "models": curated_models['anthropic']
            })

        if curated_models['google']:
            final_structure.append({
                "category": "Gemini (Google)",
                "icon": "✨",
                "models": curated_models['google']
            })

        if not final_structure:
            raise HTTPException(
                status_code=503,
                detail="Could not fetch models from any provider."
            )

        return final_structure

    except Exception as e:
        print(f"Error in smart model selection: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get available models: {str(e)}"
        )


# REMOVE ALL THE OLD HARDCODED LOGIC:
# - CLAUDE_MODELS list
# - format_google_model_name function
# - Manual API calls with httpx
#
# SmartModelSelector handles all of this automatically!