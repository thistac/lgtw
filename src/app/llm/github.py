
from typing import Any, Dict, Iterator, List, Optional
import httpx
from datetime import datetime, timezone, timedelta
import logging
import json
from pydantic import SecretStr, ValidationError

from langchain_core.callbacks.manager import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult, ChatGenerationChunk

from .github_schema import GitHubResponse, GitHubStreamResponse

logger = logging.getLogger(__name__)

# Module-level dictionary to act as a model-specific circuit breaker.
# This avoids Pydantic's interference with class-level mutable attributes.
_RATE_LIMIT_BLOCKED_UNTIL: Dict[str, datetime] = {}

class GitHubChat(BaseChatModel):
    """
    Custom LangChain ChatModel class that uses the GitHub Models Chat API.
    It now behaves like a standard LangChain chat model, making it interchangeable
    with other models like ChatOpenAI.

    NOTE: This implementation provides interface parity for basic chat and streaming.
    It does NOT support advanced features like tool calling, structured output, etc.,
    which would require significant additional logic to format requests and parse responses.
    """
    model: str
    api_url: str
    api_key: SecretStr
    timeout: int = 120
    _client: httpx.Client = httpx.Client() # Reusable HTTP client

    @property
    def _llm_type(self) -> str:
        return "github_chat"

    @property
    def _identifying_params(self) -> Dict[str, Any]:
        """Get the identifying parameters."""
        return {"model": self.model, "api_url": self.api_url}

    def _check_rate_limit_block(self):
        """
        Checks if the API is currently blocked due to rate limiting.
        If it is, raises an exception immediately without making a new call.
        """
        blocked_until = _RATE_LIMIT_BLOCKED_UNTIL.get(self.model)
        if blocked_until and datetime.now(timezone.utc) < blocked_until:
            wait_until_str = blocked_until.strftime('%Y-%m-%d %H:%M:%S %Z')
            raise Exception(f"Rate limit for model '{self.model}' is active. Please try again after {wait_until_str}.")

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Makes the API call to the GitHub Chat API and formats the response."""
        # DRY Principle: _generate is now just a consumer of _stream
        # Explicitly cast chunk content to string to satisfy the type checker,
        # as AIMessageChunk.content can be a list in other contexts.
        full_response_content = "".join(str(chunk.message.content) for chunk in self._stream(messages, stop, run_manager, **kwargs))
        
        chat_generation = ChatGeneration(message=AIMessage(content=full_response_content))
        return ChatResult(generations=[chat_generation])

    def _handle_api_error(self, e: httpx.HTTPStatusError, context: str):
        """
        A centralized handler for HTTP errors from the GitHub API.
        It gives special treatment to rate-limiting errors.
        """
        if e.response.status_code == 429:  # Too Many Requests
            reset_time_header = e.response.headers.get("x-ratelimit-reset")
            retry_after_header = e.response.headers.get("retry-after")
            
            wait_message = "Rate limit exceeded."
            if retry_after_header:
                wait_seconds = int(retry_after_header)
                _RATE_LIMIT_BLOCKED_UNTIL[self.model] = datetime.now(timezone.utc) + timedelta(seconds=wait_seconds)
                wait_message += f" Please try again after {wait_seconds} seconds."
            elif reset_time_header:
                unlock_time = datetime.fromtimestamp(int(reset_time_header), tz=timezone.utc)
                _RATE_LIMIT_BLOCKED_UNTIL[self.model] = unlock_time
                wait_message += f" Please try again after {unlock_time.strftime('%Y-%m-%d %H:%M:%S %Z')}."
            
            logger.warning(wait_message)
            raise Exception(wait_message) from e
        
        logger.exception(f"HTTP error occurred during {context}: {e.response.status_code} - {e.response.text}")
        raise Exception(f"API call failed with status {e.response.status_code}") from e

    def _prepare_request_payload(self, messages: List[BaseMessage], stream: bool = False) -> tuple[dict, dict]:
        """Prepares the headers and payload for the GitHub API call."""
        role_mapping = {
            HumanMessage: "user",
            AIMessage: "assistant",
            SystemMessage: "system",
        }
        
        dict_messages = [
            {"role": role_mapping.get(type(msg), "user"), "content": str(msg.content)}
            for msg in messages
        ]

        headers = {
            "Authorization": f"Bearer {self.api_key.get_secret_value()}",
            "Content-Type": "application/json"
        }

        payload = {"model": self.model, "messages": dict_messages}
        if stream:
            payload["stream"] = True
            
        return headers, payload

    def _stream(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        """Makes a streaming API call to the GitHub Chat API."""
        
        # Proactively check if we are blocked before making a call
        self._check_rate_limit_block()
        
        headers, payload = self._prepare_request_payload(messages, stream=True)

        try:
            with self._client.stream("POST", self.api_url, headers=headers, json=payload, timeout=self.timeout) as response:
                response.raise_for_status()
                
                # Iterate over the SSE (Server-Sent Events) stream line by line
                for line in response.iter_lines():
                    if not line.strip():
                        continue # Skip empty lines

                    # SSE lines start with "data: "
                    if line.startswith("data: "):
                        # Remove the prefix and parse the JSON
                        json_str = line[len("data: "):].strip()

                        # Check for the end-of-stream signal
                        if json_str == "[DONE]":
                            break

                        try:
                            # Validate the response chunk with Pydantic
                            data = GitHubStreamResponse.model_validate_json(json_str)
                            
                            if not data.choices:
                                logger.debug(f"Received stream chunk with no choices: {data}")
                                continue

                            content = data.choices[0].delta.content
                            if content is not None: # Can be an empty string
                                yield ChatGenerationChunk(message=AIMessageChunk(content=content))
                        except ValidationError as ve:
                            logger.warning(f"Could not validate stream chunk: {ve}. JSON: '{json_str}'")
                            continue
                        except (json.JSONDecodeError, IndexError) as pe:
                            logger.warning(f"Could not parse stream line: {pe}. JSON: '{json_str}'")
                            continue

        except httpx.HTTPStatusError as e:
            self._handle_api_error(e, context="streaming call")
        except Exception:
            logger.exception("An unexpected error occurred during GitHub Chat API streaming call.")
            raise
