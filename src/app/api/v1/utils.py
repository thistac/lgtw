"""
Utility functions for API v1 endpoints.
"""
import json
import time
import uuid
from typing import Generator

def format_as_openai_sse(text_generator: Generator[str, None, None], model_name: str) -> Generator[str, None, None]:
    """
    Takes a generator of text chunks and formats them into the OpenAI-compatible
    Server-Sent Events (SSE) format.
    """
    chat_id = f"chatcmpl-{uuid.uuid4()}"
    created_time = int(time.time())

    for chunk in text_generator:
        if not chunk:
            continue
        
        sse_payload = {
            "id": chat_id,
            "object": "chat.completion.chunk",
            "created": created_time,
            "model": model_name,
            "choices": [{"index": 0, "delta": {"content": chunk}, "finish_reason": None}],
        }
        yield f"data: {json.dumps(sse_payload)}\n\n"

    yield "data: [DONE]\n\n"