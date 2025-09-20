"""
This module provides an alternative client for the GitHub Models API,
leveraging the langchain-azure-ai package.
"""
from typing import Any
import logging

from langchain_azure_ai.chat_models import AzureAIChatCompletionsModel

from app.core.config import settings

logger = logging.getLogger(__name__)

class AzureAIProxyChat(AzureAIChatCompletionsModel):
    """
    A custom wrapper around AzureAIChat to interact with the GitHub Models API.
    
    This class leverages the discovery that the GitHub API is a proxy for the
    Azure AI Inference API. By inheriting from AzureAIChat, we get all advanced
    features (streaming, tool calling, etc.) for free, simply by overriding
    the endpoint configuration.
    """
    def __init__(self, **kwargs: Any):
        # --- Encapsulated Logic ---
        # This constructor acts as an adapter, translating the generic parameters
        # from our gateway into the specific parameters expected by the parent class.

        # Map generic 'api_url' to the specific 'endpoint'
        if "api_url" in kwargs:
            api_url = str(kwargs.pop("api_url"))
            # The parent class expects a base endpoint and appends '/chat/completions' itself.
            # We must remove it from our URL to avoid duplication.
            base_endpoint = api_url.removesuffix("/chat/completions")
            kwargs["endpoint"] = base_endpoint

        # Map generic 'api_key' to the specific 'credential'
        if "api_key" in kwargs:
            # The parent class uses the 'credential' to set both an 'api-key'
            # header and an 'Authorization: Bearer <credential>' header.
            # By passing the real API key, the 'Authorization' header will be
            # correctly formatted. The GitHub API should ignore the extra 'api-key' header.
            kwargs["credential"] = kwargs.pop("api_key").get_secret_value()

        # Conditionally enable detailed logging from the underlying library
        if settings.LOG_LEVEL == "DEBUG":
            kwargs.setdefault("client_kwargs", {})["logging_enable"] = True

        # Set a read timeout to prevent the application from hanging indefinitely
        # if a model provider opens a stream but never sends any data.
        # This is passed directly to the underlying httpx client.
        # We use setdefault to avoid overwriting if it's already present.
        client_kwargs = kwargs.setdefault("client_kwargs", {})
        if "timeout" not in client_kwargs:
            client_kwargs["timeout"] = 30.0 # 30-second default read timeout

        super().__init__(**kwargs)

    @property
    def _llm_type(self) -> str:
        return "azure_ai_proxy_chat"