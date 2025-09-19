
from typing import Any, List, Dict, Optional
import httpx
import logging
from pydantic import SecretStr

from langchain_core.callbacks.manager import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult

logger = logging.getLogger(__name__)

class GitHubChat(BaseChatModel):
    """
    Custom LangChain ChatModel class that uses the GitHub Models Chat API.
    It now behaves like a standard LangChain chat model, making it interchangeable
    with other models like ChatOpenAI.
    """
    model: str
    api_url: str
    api_key: SecretStr
    timeout: int = 120

    @property
    def _llm_type(self) -> str:
        return "github_chat"

    @property
    def _identifying_params(self) -> Dict[str, Any]:
        """Get the identifying parameters."""
        return {"model": self.model, "api_url": self.api_url}

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Makes the API call to the GitHub Chat API and formats the response."""
        
        # Map LangChain message types to the string roles the API expects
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

        try:
            with httpx.Client() as client:
                response = client.post(
                    self.api_url, headers=headers, json=payload, timeout=self.timeout
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                
                # Wrap the response in LangChain's expected objects
                chat_generation = ChatGeneration(message=AIMessage(content=content))
                return ChatResult(generations=[chat_generation])

        except httpx.HTTPStatusError as e:
            logger.exception(f"HTTP error occurred during GitHub Chat API call: {e.response.text}")
            raise
        except Exception as e:
            logger.exception("An unexpected error occurred during GitHub Chat API call.")
            raise
