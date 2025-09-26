import asyncio
import time
from typing import Optional

from rich.console import Console

from .github_oauth import GitHubOAuth
from .copilot_auth import CopilotAuth, CopilotTokenResponse
from ..storage.token_storage import TokenStorage
from ..utils.vscode_version import get_vscode_version
from ..config.settings import settings


console = Console()


class TokenManager:
    """Manages GitHub and Copilot tokens with automatic refresh."""

    def __init__(self):
        self.storage = TokenStorage()
        self.github_oauth = GitHubOAuth()
        self.copilot_auth = CopilotAuth()

        # In-memory state
        self.github_token: Optional[str] = None
        self.copilot_token: Optional[str] = None
        self.vscode_version: Optional[str] = None
        self.refresh_task: Optional[asyncio.Task] = None

    async def initialize(self, provided_github_token: Optional[str] = None) -> None:
        """
        Initialize token manager with authentication.
        """
        await self.storage.ensure_paths()

        # Get VS Code version
        self.vscode_version = await get_vscode_version()
        console.print(f"[dim]Using VS Code version: {self.vscode_version}[/dim]")

        # Handle GitHub token
        if provided_github_token:
            self.github_token = provided_github_token
            console.print("[green]Using provided GitHub token[/green]")
        else:
            # Try to load existing token
            self.github_token = await self.storage.load_github_token()

            if not self.github_token:
                # Need to authenticate
                console.print("[yellow]No existing GitHub token found. Starting authentication...[/yellow]")
                self.github_token = await self.github_oauth.authenticate()
                await self.storage.save_github_token(self.github_token)

        # Verify GitHub token and get user info
        try:
            user_info = await self.copilot_auth.verify_github_user(self.github_token, self.vscode_version)
            console.print(f"[green]Authenticated as: {user_info.get('login', 'Unknown')}[/green]")
        except Exception as e:
            console.print(f"[red]Failed to verify GitHub token: {e}[/red]")
            # Clear invalid token and retry
            await self.storage.clear_github_token()
            raise Exception("Invalid GitHub token. Please re-authenticate.")

        # Get initial Copilot token
        await self.refresh_copilot_token()

    async def refresh_copilot_token(self) -> None:
        """Refresh the Copilot API token."""
        try:
            console.print("[yellow]Refreshing Copilot token...[/yellow]")
            copilot_response = await self.copilot_auth.get_copilot_token(
                self.github_token, self.vscode_version
            )
            self.copilot_token = copilot_response.token

            console.print("[green]✓ Copilot token refreshed[/green]")

            # Schedule next refresh (60 seconds before expiration)
            refresh_delay = max(copilot_response.refresh_in - 60, 30)
            console.print(f"[dim]Next token refresh in {refresh_delay} seconds[/dim]")

            # Cancel existing refresh task
            if self.refresh_task and not self.refresh_task.done():
                self.refresh_task.cancel()

            # Schedule new refresh
            self.refresh_task = asyncio.create_task(self._schedule_refresh(refresh_delay))

        except Exception as e:
            console.print(f"[red]Failed to refresh Copilot token: {e}[/red]")
            raise

    async def _schedule_refresh(self, delay: int) -> None:
        """Schedule the next token refresh."""
        try:
            await asyncio.sleep(delay)
            await self.refresh_copilot_token()
        except asyncio.CancelledError:
            pass  # Task was cancelled, which is expected
        except Exception as e:
            console.print(f"[red]Scheduled token refresh failed: {e}[/red]")

    def get_copilot_token(self) -> str:
        """Get the current Copilot token."""
        if not self.copilot_token:
            raise Exception("No Copilot token available. Please authenticate first.")
        return self.copilot_token

    def get_vscode_version(self) -> str:
        """Get the VS Code version."""
        if not self.vscode_version:
            return "1.95.0"  # fallback
        return self.vscode_version

    async def cleanup(self) -> None:
        """Clean up resources."""
        if self.refresh_task and not self.refresh_task.done():
            self.refresh_task.cancel()
            try:
                await self.refresh_task
            except asyncio.CancelledError:
                pass