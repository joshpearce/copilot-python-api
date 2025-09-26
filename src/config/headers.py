import uuid
from typing import Dict, Any

from .settings import settings


def standard_headers() -> Dict[str, str]:
    """Standard headers for API requests."""
    return {
        "content-type": "application/json",
        "accept": "application/json",
    }


def github_headers(github_token: str, vscode_version: str) -> Dict[str, str]:
    """Headers for GitHub API requests."""
    return {
        **standard_headers(),
        "authorization": f"token {github_token}",
        "editor-version": f"vscode/{vscode_version}",
        "editor-plugin-version": f"copilot-chat/{settings.copilot_version}",
        "user-agent": f"GitHubCopilotChat/{settings.copilot_version}",
        "x-github-api-version": settings.api_version,
        "x-vscode-user-agent-library-version": "electron-fetch",
    }


def copilot_headers(copilot_token: str, vscode_version: str, vision: bool = False) -> Dict[str, str]:
    """Headers for Copilot API requests."""
    headers = {
        "Authorization": f"Bearer {copilot_token}",
        "content-type": "application/json",
        "copilot-integration-id": "vscode-chat",
        "editor-version": f"vscode/{vscode_version}",
        "editor-plugin-version": f"copilot-chat/{settings.copilot_version}",
        "user-agent": f"GitHubCopilotChat/{settings.copilot_version}",
        "openai-intent": "conversation-panel",
        "x-github-api-version": settings.api_version,
        "x-request-id": str(uuid.uuid4()),
        "x-vscode-user-agent-library-version": "electron-fetch",
    }

    if vision:
        headers["copilot-vision-request"] = "true"

    return headers


def copilot_base_url(account_type: str) -> str:
    """Get the Copilot API base URL based on account type."""
    if account_type == "individual":
        return "https://api.githubcopilot.com"
    return f"https://api.{account_type}.githubcopilot.com"