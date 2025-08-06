# In app/api/ai.py - UPDATED VERSION

from fastapi import APIRouter, HTTPException, status, Request, Depends
from app.services.ai_service import AIService
from app.services.smart_model_selector import SmartModelSelector  # NEW IMPORT
import json
import asyncio
import httpx
from app.core.config import Settings, get_settings

router = APIRouter()
ai_service = AIService()


# ======================================================================
# SMART MODEL SELECTION - REPLACES HARDCODED LISTS
# ======================================================================

@router.get("/available")
async def get_available_models(settings: Settings = Depends(get_settings)):
    """
    Get automatically curated latest models from each provider
    No more manual maintenance of model lists!
    """
    try:
        # Get smart-selected models (max 3 per provider for better selection)
        curated_models = await SmartModelSelector.get_curated_models(
            settings,
            max_per_provider=3  # Increased from 2 to 3
        )

        final_structure = []

        # Build response structure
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
        # Fallback to your original hardcoded approach if needed
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get available models: {str(e)}"
        )


@router.get("/recommended")
async def get_recommended_models(settings: Settings = Depends(get_settings)):
    """
    Get single best model from each provider for frontend defaults
    Perfect for your welcome screen default selection
    """
    try:
        defaults = await SmartModelSelector.get_recommended_defaults(settings)
        return {
            "openai_default": defaults.get('openai', 'gpt-4o-mini'),
            "claude_default": defaults.get('anthropic', 'claude-3-5-sonnet-20240620'),
            "gemini_default": defaults.get('google', 'gemini-1.5-pro-latest'),
            "recommended": defaults.get('openai', 'gpt-4o-mini')  # Overall recommendation
        }
    except Exception as e:
        # Fallback defaults
        return {
            "openai_default": "gpt-4o-mini",
            "claude_default": "claude-3-5-sonnet-20240620",
            "gemini_default": "gemini-1.5-pro-latest",
            "recommended": "gpt-4o-mini"
        }


@router.get("/top-picks")
async def get_top_picks(settings: Settings = Depends(get_settings)):
    """
    Get TOP 2 recommended models from each provider
    Returns multiple recommendations per provider
    """
    try:
        curated_models = await SmartModelSelector.get_curated_models(settings, max_per_provider=3)

        top_picks = {}

        for provider, models in curated_models.items():
            # Get top 2 recommended models from each provider
            recommended_models = [m for m in models if m.get('recommended', False)][:2]
            if len(recommended_models) < 2 and models:
                # If less than 2 recommended, fill with best available
                non_recommended = [m for m in models if not m.get('recommended', False)]
                recommended_models.extend(non_recommended[:2 - len(recommended_models)])

            top_picks[provider] = recommended_models[:2]

        return {
            "openai_top": top_picks.get('openai', []),
            "claude_top": top_picks.get('anthropic', []),
            "gemini_top": top_picks.get('google', []),
            "total_models": sum(len(models) for models in top_picks.values())
        }

    except Exception as e:
        return {"error": f"Failed to get top picks: {str(e)}"}


# Keep existing recommended endpoint for single defaults

# ======================================================================
# ENHANCED /ask ENDPOINT WITH SMART MODEL MAPPING
# ======================================================================

@router.post("/ask")
async def ask_endpoint(request: Request):
    """
    Enhanced endpoint that works with frontend model IDs
    Maps user-friendly names to actual backend model IDs
    """
    try:
        body = await request.body()
        if not body:
            raise HTTPException(status_code=400, detail="Request body is empty")

        data = json.loads(body)
        message = data.get("message") or data.get("prompt", "")
        frontend_model = data.get("model", "openai-gpt")  # Frontend model ID
        max_tokens = data.get("max_tokens", 2000)

        if not message or not message.strip():
            raise HTTPException(status_code=400, detail="Message/prompt is required")

        # Map frontend model to backend model
        model_mapping = {
            "openai-gpt": {"provider": "openai", "model_id": "gpt-4o-mini"},
            "anthropic-claude": {"provider": "anthropic", "model_id": "claude-3-5-sonnet-20240620"},
            "google-gemini": {"provider": "google", "model_id": "gemini-1.5-pro-latest"}
        }

        # Get provider and model ID
        if frontend_model not in model_mapping:
            # Fallback: try to determine provider from model name
            if "gpt" in frontend_model.lower() or "openai" in frontend_model.lower():
                provider = "openai"
                model_id = "gpt-4o-mini"
            elif "claude" in frontend_model.lower() or "anthropic" in frontend_model.lower():
                provider = "anthropic"
                model_id = "claude-3-5-sonnet-20240620"
            elif "gemini" in frontend_model.lower() or "google" in frontend_model.lower():
                provider = "google"
                model_id = "gemini-1.5-pro-latest"
            else:
                raise HTTPException(status_code=400, detail=f"Unknown model: {frontend_model}")
        else:
            provider_info = model_mapping[frontend_model]
            provider = provider_info["provider"]
            model_id = provider_info["model_id"]

        # Call appropriate AI service
        try:
            if provider == "openai":
                response = await ai_service.get_openai_response(message, model_id, max_tokens)
                return {
                    "response": response["content"],
                    "model_used": response["model_used"],
                    "provider": "openai",
                    "usage": response.get("usage", {}),
                    "success": True
                }
            elif provider == "anthropic":
                response = await ai_service.get_anthropic_response(message, model_id, max_tokens)
                return {
                    "response": response["content"],
                    "model_used": response["model_used"],
                    "provider": "anthropic",
                    "usage": response.get("usage", {}),
                    "success": True
                }
            elif provider == "google":
                response = await ai_service.get_gemini_response(message, model_id, max_tokens)
                return {
                    "response": response["content"],
                    "model_used": response["model_used"],
                    "provider": "google",
                    "usage": response.get("usage", {}),
                    "success": True
                }
            else:
                raise HTTPException(status_code=400, detail=f"Unsupported provider: {provider}")

        except Exception as ai_error:
            raise HTTPException(
                status_code=500,
                detail=f"AI service error: {str(ai_error)}"
            )

    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in request body")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


# ======================================================================
# EXISTING ENDPOINTS (UNCHANGED)
# ======================================================================

@router.post("/debug")
async def debug_endpoint(request: Request):
    try:
        body = await request.body()
        headers = dict(request.headers)
        return {"body_raw": body.decode() if body else "Empty body", "headers": headers}
    except Exception as e:
        return {"error": str(e)}


@router.get("/health")
async def health_check():
    return {"status": "healthy", "smart_selection": "enabled"}