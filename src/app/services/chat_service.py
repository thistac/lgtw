"""
Core service for handling chat completion logic.

This module contains the business logic for:
- Selecting the correct LLM provider based on the request.
- Instantiating the appropriate LangChain client with credentials from the database.
- Converting message formats.
- Invoking the LLM and handling exceptions.
"""
import logging
from fastapi import HTTPException, Depends
from pydantic import SecretStr, BaseModel
from typing import TypeAlias, Tuple, Generator
from sqlalchemy.orm import Session

# LangChain components
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage

from app.core.config import settings
# Local components
from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatMessage
from app.llm.github import GitHubChat
from app.llm.azure_ai_proxy import AzureAIProxyChat
from app.services import credential_service, provider_service

# Define a clear type for the return value of the provider factory
LLMProviderInfo: TypeAlias = Tuple[str, ChatOpenAI | GitHubChat | AzureAIProxyChat] # AzureAIProxyChat is a subclass of BaseChatModel


def get_llm_provider(provider_id: str, model_name: str, db: Session) -> LLMProviderInfo:
    """
    Dynamically determines the LLM provider and instantiates the correct client
    by querying the providers table in the database.
    """
    matched_provider = provider_service.get_provider(db, provider_id=provider_id)

    if not matched_provider:
        raise HTTPException(status_code=404, detail=f"Provider '{provider_id}' not found.")

    # Now we are sure matched_provider is an instance of the Provider model
    provider_id_str = str(matched_provider.provider_id)
    api_key = credential_service.get_credential(db, provider_id=provider_id_str)

    if not api_key:
        raise HTTPException(status_code=500, detail=f"API key for provider '{provider_id_str}' not configured in the database.")

    # Instantiate the correct LangChain client based on the provider_id
    if provider_id_str == "openai":
        # Pass the base_url from the database to the client
        llm = ChatOpenAI(model=model_name, api_key=SecretStr(api_key), base_url=str(matched_provider.api_base_url))
        return provider_id_str, llm
    elif provider_id_str == "github_chat":
        # Our custom GitHubChat now accepts the same parameters
        llm = GitHubChat(model=model_name, api_key=SecretStr(api_key), api_url=str(matched_provider.api_base_url))
        return provider_id_str, llm
    elif provider_id_str == "github_proxy":
        # The new experimental client. All specific logic is now encapsulated
        # within the AzureAIProxyChat class itself.
        llm = AzureAIProxyChat(
            model=model_name,
            api_key=SecretStr(api_key),
            api_url=str(matched_provider.api_base_url)
        )
        return provider_id_str, llm

    raise HTTPException(status_code=400, detail=f"Model provider client for '{provider_id_str}' is not implemented.")

def convert_messages(messages: list[ChatMessage]) -> list[BaseMessage]:
    """Converts our Pydantic Message models to LangChain BaseMessage models."""
    lc_messages = []
    for msg in messages:
        if msg.role == "user":
            lc_messages.append(HumanMessage(content=msg.content))
        elif msg.role == "system":
            lc_messages.append(SystemMessage(content=msg.content))
        elif msg.role == "assistant":
            lc_messages.append(AIMessage(content=msg.content))
    return lc_messages

def stream_chat_completion(request: ChatRequest, db: Session) -> Generator[str, None, None]:
    """
    Runs the chat completion logic using LangChain's streaming capabilities.
    
    Yields response chunks as they are received from the LLM.
    """
    try:
        # 1. Get the appropriate LLM provider
        _, llm = get_llm_provider(request.provider_id, request.model, db)
        
        # 2. Convert incoming messages to LangChain format
        lc_messages = convert_messages(request.messages)

        # 3. Use the .stream() method which returns an iterator
        for chunk in llm.stream(lc_messages):
            yield str(chunk.content)

    except Exception as e:
        logging.exception("An error occurred during chat streaming.")
        # Yield a final error message to be displayed in the stream on the frontend
        yield f"\n\nSTREAM ERROR: {str(e)}"
