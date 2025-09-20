"""
Pydantic models for validating the responses from the GitHub Models API.

These schemas provide a layer of robustness, ensuring that the data received
from the external API conforms to the expected structure before being processed.
This prevents runtime errors like KeyError or IndexError if the API response
changes unexpectedly.
"""
from pydantic import BaseModel
from typing import List, Optional

# Schemas for streaming responses (delta)
class GitHubStreamChoiceDelta(BaseModel):
    content: Optional[str] = None

class GitHubStreamChoice(BaseModel):
    delta: GitHubStreamChoiceDelta
    index: int

class GitHubStreamResponse(BaseModel):
    choices: List[GitHubStreamChoice]

# Schemas for blocking responses (full message)
class GitHubMessage(BaseModel):
    content: str

class GitHubChoice(BaseModel):
    message: GitHubMessage

class GitHubResponse(BaseModel):
    choices: List[GitHubChoice]