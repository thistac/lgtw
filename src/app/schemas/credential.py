from pydantic import BaseModel, Field
from datetime import datetime

class CredentialBase(BaseModel):
    provider_id: str = Field(
        ..., # The '...' indicates that this field is required
        description="The unique identifier of the provider. Must be a provider that already exists in the system. Use the GET /api/v1/providers endpoint to see available provider IDs.",
        examples=["openai", "github_copilot_chat"]
    )

class CredentialCreate(CredentialBase):
    api_key: str = Field(..., description="The API key for the provider.")

class CredentialUpdate(BaseModel):
    api_key: str = Field(..., description="The new API key for the provider.")

class CredentialRead(CredentialBase):
    id: int = Field(..., description="The unique integer ID of the credential.")
    created_at: datetime = Field(..., description="The timestamp when the credential was created.")
    updated_at: datetime | None = Field(None, description="The timestamp when the credential was last updated.")

    class Config:
        from_attributes = True