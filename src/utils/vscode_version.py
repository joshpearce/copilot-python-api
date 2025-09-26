import httpx
from typing import Optional


async def get_vscode_version() -> str:
    """
    Fetch the latest VS Code version from GitHub releases.
    Falls back to a default version if the request fails.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.github.com/repos/microsoft/vscode/releases/latest",
                timeout=10.0
            )
            if response.status_code == 200:
                data = response.json()
                # Version format: "1.95.0" (remove 'v' prefix if present)
                version = data.get("tag_name", "1.95.0")
                return version.lstrip("v")
    except Exception:
        pass

    # Default fallback version
    return "1.95.0"