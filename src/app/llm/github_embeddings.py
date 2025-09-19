import httpx
from typing import List

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel, SecretStr


class GitHubEmbeddings(BaseModel, Embeddings):
    """
    Custom LangChain Embeddings class that uses GitHub's API.
    This version combines Pydantic-based configuration with robust API handling.
    """

    github_token: SecretStr
    model: str = "openai/text-embedding-3-small"
    api_url: str = "https://api.github.com/inference/embeddings"
    timeout: float = 30.0

    def _call_api(self, texts: List[str]) -> List[List[float]]:
        """Helper function to call the GitHub embeddings API."""
        # Robustness: Handle empty input list
        if not texts:
            return []

        headers = {
            "Authorization": f"Bearer {self.github_token.get_secret_value()}",
            "Content-Type": "application/json",
        }
        json_data = {"input": texts, "model": self.model}

        try:
            with httpx.Client() as client:
                response = client.post(
                    self.api_url, headers=headers, json=json_data, timeout=self.timeout
                )
                response.raise_for_status()
            
            response_json = response.json()
            
            if "data" not in response_json or not isinstance(response_json["data"], list):
                raise ValueError("Invalid response format from GitHub Embeddings API: 'data' field is missing or not a list.")

            # Robustness: Sort embeddings by original index to maintain order
            response_json["data"].sort(key=lambda e: e["index"])
            
            embeddings = [item["embedding"] for item in response_json["data"]]
            return embeddings

        except httpx.HTTPStatusError as e:
            # Log or handle the error more gracefully
            print(f"API call failed: {e.response.text}")
            raise
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            raise

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents."""
        return self._call_api(texts)

    def embed_query(self, text: str) -> List[float]:
        """Embed a single query."""
        # Robustness: Handle empty results gracefully
        result = self._call_api([text])
        return result[0] if result else []