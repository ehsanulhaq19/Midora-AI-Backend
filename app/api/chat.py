# backend/app/api/chat.py
from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from typing import List

from app.services.ai_service import AIService
from app.services import auth as auth_service

# --- Configuration for Summarization ---
# Trigger summarization when message count exceeds this
SUMMARY_THRESHOLD = 20
# After summarizing, keep this many recent messages for immediate context
CONTEXT_WINDOW_AFTER_SUMMARY = 8
# Use a fast, cheap model for the summarization task
SUMMARIZATION_MODEL = "gpt-4o-mini"


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]
    model: str


router = APIRouter()
ai_service = AIService()


@router.post("")
async def handle_chat(
        chat_request: ChatRequest,
        current_user: dict = Depends(auth_service.get_current_user)
):
    print("--- 1. INSIDE /api/chat ENDPOINT (with context awareness) ---")
    try:
        history = [msg.dict() for msg in chat_request.messages]
        model_id = chat_request.model.lower()

        print(f"--- 2. Received history with {len(history)} messages for model: '{model_id}' ---")

        # --- NEW SUMMARIZATION LOGIC ---
        if len(history) > SUMMARY_THRESHOLD:
            print(
                f"--- 2a. History length ({len(history)}) exceeds threshold ({SUMMARY_THRESHOLD}). Summarizing... ---")

            try:
                # 1. Split the history into the part to summarize and the part to keep
                history_to_summarize = history[:-CONTEXT_WINDOW_AFTER_SUMMARY]
                recent_history = history[-CONTEXT_WINDOW_AFTER_SUMMARY:]

                # 2. Create a prompt for the summarization task
                summarization_prompt = (
                    "You are a summarization expert. Briefly summarize the key points, facts, names, "
                    "and user intentions from the following conversation. Be concise and focus on information "
                    "that would be necessary to continue the conversation without losing context. "
                    "Output ONLY the summary text."
                )

                # The history to summarize becomes the "user" message for the summarizer
                summary_request_messages = [
                    {"role": "system", "content": summarization_prompt},
                    {"role": "user",
                     "content": "\n".join([f"{m['role']}: {m['content']}" for m in history_to_summarize])}
                ]

                # 3. Call the AI service to get the summary
                summary_response = await ai_service.get_openai_response(
                    summary_request_messages, model_id=SUMMARIZATION_MODEL
                )
                summary_text = summary_response.get("content", "Summary could not be generated.")
                print(f"--- 2b. Generated Summary: {summary_text[:100]}... ---")

                # 4. Reconstruct the history with the summary
                history = [
                    {"role": "system", "content": f"This is a summary of the conversation so far: {summary_text}"},
                    *recent_history
                ]
                print(f"--- 2c. Pruned history now has {len(history)} messages. ---")

            except Exception as e:
                print(f"---! WARNING: Summarization failed: {e}. Proceeding with truncated history. !---")
                # Fallback: If summarization fails, use simple truncation (a sliding window)
                history = history[-CONTEXT_WINDOW_AFTER_SUMMARY:]

        response_data = None

        if "claude" in model_id:
            print("--- 3. Calling Anthropic (Claude) service ---")
            response_data = await ai_service.get_anthropic_response(history, model_id=model_id)
            print("--- 4. Anthropic (Claude) service returned ---")

        elif "gemini" in model_id:
            print("--- 3. Calling Google (Gemini) service ---")
            response_data = await ai_service.get_gemini_response(history, model_id=model_id)
            print("--- 4. Google (Gemini) service returned ---")

        elif "gpt" in model_id:
            print("--- 3. Calling OpenAI (GPT) service ---")
            response_data = await ai_service.get_openai_response(history, model_id=model_id)
            print("--- 4. OpenAI (GPT) service returned ---")

        else:
            print(f"---! UNKNOWN PROVIDER for model '{model_id}'. Check model ID format. !---")
            raise HTTPException(status_code=400, detail=f"Unknown or unsupported model provider for: {model_id}")

        print("--- 5. Preparing final response ---")
        final_response = {
            "content": response_data.get("content"),
            "modelUsed": response_data.get("model_used"),
            "usage": response_data.get("usage", {})
        }
        print("--- 6. Sending final response back to frontend ---")
        return final_response

    except Exception as e:
        print(f"---! ERROR at /api/chat: {str(e)} !---")
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred in the chat service: {str(e)}"
        )