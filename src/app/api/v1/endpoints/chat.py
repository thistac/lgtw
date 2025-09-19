"""
Defines the native API endpoint for chat completions.

This is the primary endpoint used by the gateway's own frontend.
"""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

# Local components
from app.schemas.chat import ChatRequest, ChatResponse
from app.db.session import get_db
from app.services.chat_service import stream_chat_completion
from app.api.v1.utils import format_as_openai_sse

router = APIRouter()


@router.post("")
def chat_completion(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Handles a chat completion request by delegating to the streaming service.
    Returns a StreamingResponse that yields Server-Sent Events (SSE).
    """
    # 1. Get the raw text stream from the service
    raw_text_generator = stream_chat_completion(request, db)
    
    # 2. Format the stream into the standard SSE format
    sse_generator = format_as_openai_sse(raw_text_generator, request.model)
    
    return StreamingResponse(sse_generator, media_type="text/event-stream")