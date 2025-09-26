import asyncio
import time
from typing import Dict, Any, Optional

import httpx
from rich.console import Console
from rich.panel import Panel

from ..config.settings import settings
from ..config.headers import standard_headers


console = Console()


class DeviceCodeResponse:
    def __init__(self, data: Dict[str, Any]):
        self.device_code: str = data["device_code"]
        self.user_code: str = data["user_code"]
        self.verification_uri: str = data["verification_uri"]
        self.expires_in: int = data["expires_in"]
        self.interval: int = data["interval"]


class GitHubOAuth:
    """Handles GitHub OAuth device flow authentication."""

    def __init__(self):
        self.client_id = settings.github_client_id
        self.scopes = settings.github_scopes
        self.base_url = settings.github_base_url

    async def get_device_code(self) -> DeviceCodeResponse:
        """Request a device code from GitHub."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/login/device/code",
                headers=standard_headers(),
                json={
                    "client_id": self.client_id,
                    "scope": self.scopes,
                }
            )

            if response.status_code != 200:
                raise Exception(f"Failed to get device code: {response.status_code} {response.text}")

            return DeviceCodeResponse(response.json())

    async def poll_for_access_token(self, device_code: str, interval: int, expires_in: int) -> str:
        """Poll GitHub for the access token after user authorization."""
        start_time = time.time()

        async with httpx.AsyncClient() as client:
            while time.time() - start_time < expires_in:
                response = await client.post(
                    f"{self.base_url}/login/oauth/access_token",
                    headers=standard_headers(),
                    json={
                        "client_id": self.client_id,
                        "device_code": device_code,
                        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                    }
                )

                if response.status_code == 200:
                    data = response.json()

                    if "error" in data:
                        if data["error"] == "authorization_pending":
                            # User hasn't authorized yet, keep polling
                            await asyncio.sleep(interval)
                            continue
                        elif data["error"] == "slow_down":
                            # Rate limited, wait longer
                            await asyncio.sleep(interval + 5)
                            continue
                        elif data["error"] == "expired_token":
                            raise Exception("Device code expired. Please try again.")
                        elif data["error"] == "access_denied":
                            raise Exception("User denied access.")
                        else:
                            raise Exception(f"OAuth error: {data['error']}")

                    # Success! Return the access token
                    return data["access_token"]

                await asyncio.sleep(interval)

            raise Exception("Device code expired. Please try again.")

    async def authenticate(self) -> str:
        """
        Perform the full OAuth device flow authentication.
        Returns the GitHub access token.
        """
        console.print("[yellow]Starting GitHub OAuth device flow...[/yellow]")

        # Get device code
        device_code_response = await self.get_device_code()

        # Display user instructions
        console.print(Panel.fit(
            f"[bold]GitHub Authentication Required[/bold]\n\n"
            f"1. Open your browser and go to: [blue]{device_code_response.verification_uri}[/blue]\n"
            f"2. Enter this code: [green bold]{device_code_response.user_code}[/green bold]\n"
            f"3. Authorize the application\n\n"
            f"[dim]This code expires in {device_code_response.expires_in // 60} minutes[/dim]",
            title="🔐 Authentication",
            border_style="blue"
        ))

        # Poll for access token
        console.print("[yellow]Waiting for authorization...[/yellow]")
        access_token = await self.poll_for_access_token(
            device_code_response.device_code,
            device_code_response.interval,
            device_code_response.expires_in
        )

        console.print("[green]✓ Successfully authenticated with GitHub![/green]")
        return access_token