from typing import Dict, Any
import httpx

from ..config.settings import settings
from ..config.headers import github_headers


class CopilotTokenResponse:
    def __init__(self, data: Dict[str, Any]):
        self.token: str = data["token"]
        self.expires_at: int = data["expires_at"]
        self.refresh_in: int = data["refresh_in"]


class CopilotAuth:
    """Handles conversion of GitHub tokens to Copilot API tokens."""

    def __init__(self):
        self.github_api_base = settings.github_api_base_url

    async def get_copilot_token(self, github_token: str, vscode_version: str) -> CopilotTokenResponse:
        """
        Convert a GitHub access token to a Copilot API token.
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.github_api_base}/copilot_internal/v2/token",
                headers=github_headers(github_token, vscode_version)
            )

            if response.status_code != 200:
                raise Exception(f"Failed to get Copilot token: {response.status_code} {response.text}")

            return CopilotTokenResponse(response.json())

    async def verify_github_user(self, github_token: str, vscode_version: str) -> Dict[str, Any]:
        """
        Verify the GitHub token and get user information.
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.github_api_base}/user",
                headers=github_headers(github_token, vscode_version)
            )

            if response.status_code != 200:
                raise Exception(f"Failed to verify GitHub user: {response.status_code} {response.text}")

            return response.json()