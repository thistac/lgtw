"""
Defines the native API endpoint for chat completions.

This is the primary endpoint used by the gateway's own frontend.
"""
import time
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

# Local components
from app.schemas.chat import ChatRequest, ChatResponse
from app.db.session import get_db
from app.services.chat_service import run_chat_completion

router = APIRouter()


@router.post("", response_model=ChatResponse)
def chat_completion(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Handles a chat completion request by delegating the core logic 
    to the chat_service and returning the model's response.
    """

    # Delegate the core LLM logic to the service layer
    provider, llm_response_text = run_chat_completion(request, db)

    # Return the final HTTP response
    return ChatResponse(content=llm_response_text)