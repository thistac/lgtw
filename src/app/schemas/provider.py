from pydantic import BaseModel, Field
from typing import Optional

class ProviderBase(BaseModel):
    provider_id: str = Field(
        ..., 
        description="Unique string identifier for the provider.", 
        examples=["openai", "github_copilot_chat"]
    )
    display_name: str = Field(
        ..., 
        description="Human-readable name for the UI.", 
        examples=["OpenAI", "GitHub Copilot Chat"]
    )
    api_base_url: str = Field(
        ..., 
        description="The base URL for API requests.", 
        examples=["https://api.openai.com/v1", "https://api.githubcopilot.com"]
    )
    model_catalog_url: Optional[str] = Field(
        None, 
        description="Optional URL to fetch the list of available models.", 
        examples=["https://api.openai.com/v1/models"]
    )
    is_active: bool = Field(True, description="Flag to enable or disable the provider in the system.")

class ProviderCreate(ProviderBase):
    pass

class ProviderUpdate(BaseModel):
    provider_id: Optional[str] = Field(None, description="New unique string identifier for the provider.")
    display_name: Optional[str] = Field(None, description="New human-readable name.")
    api_base_url: Optional[str] = Field(None, description="New base URL for API requests.")
    model_catalog_url: Optional[str] = Field(None, description="New URL for the model catalog.")
    is_active: Optional[bool] = Field(None, description="New status for the provider.")

class ProviderInDB(ProviderBase):
    id: int = Field(..., description="The auto-incrementing integer ID for the provider.")
    class Config:
        from_attributes = True