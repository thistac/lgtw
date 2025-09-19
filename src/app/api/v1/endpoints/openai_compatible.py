"""
Defines the OpenAI-compatible API endpoint for chat completions.

This module provides a translation layer to allow tools designed for the OpenAI API
(like Open WebUI) to interact with our gateway.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse, OpenAICompatibleRequest
from app.services.chat_service import stream_chat_completion
from app.api.v1.utils import format_as_openai_sse

router = APIRouter()

@router.post("/chat/completions")
def openai_chat_completion(
    request: OpenAICompatibleRequest, 
    db: Session = Depends(get_db)
):
    """
    OpenAI-compatible endpoint. It expects the model string to contain the provider
    and model, separated by the first '/'.
    Example: 'github_chat/openai/gpt-4.1-mini'
    """
    try:
        # --- Translation Layer ---
        # Here we parse the 'model' string to extract our internal provider_id and the actual model name.
        provider_id, model_name = request.model.split('/', 1)
        
        # We build the internal ChatRequest object that our service understands.
        internal_request = ChatRequest(
            provider_id=provider_id,
            model=model_name,
            messages=request.messages
        )
    except (ValueError, IndexError):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid 'model' format. Expected 'provider_id/model_name', but got '{request.model}'."
        )

    # Now, we call our existing service with the translated request.
    # The rest of the flow is identical.
    raw_text_generator = stream_chat_completion(internal_request, db)
    
    # Wrap the raw text generator with the SSE formatter
    sse_generator = format_as_openai_sse(raw_text_generator, request.model)
    
    return StreamingResponse(sse_generator, media_type="text/event-stream")