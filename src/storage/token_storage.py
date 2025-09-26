import os
import stat
import platform
from pathlib import Path
from typing import Optional

import aiofiles

from ..config.settings import settings


class TokenStorage:
    """Handles secure storage and retrieval of GitHub tokens."""

    def __init__(self):
        self.app_dir = self._get_app_data_dir()
        self.github_token_path = self.app_dir / "github_token"

    def _get_app_data_dir(self) -> Path:
        """Get the appropriate application data directory for the current platform."""
        system = platform.system()

        if system == "Windows":
            # Use LOCALAPPDATA on Windows (equivalent to ~/.local/share on Unix)
            local_app_data = os.environ.get("LOCALAPPDATA")
            if local_app_data:
                return Path(local_app_data) / settings.app_dir_name
            # Fallback to user home if LOCALAPPDATA is not set
            return Path.home() / "AppData" / "Local" / settings.app_dir_name
        elif system == "Darwin":  # macOS
            # Use Application Support directory on macOS
            return Path.home() / "Library" / "Application Support" / settings.app_dir_name
        else:
            # Unix/Linux - use XDG specification
            xdg_data_home = os.environ.get("XDG_DATA_HOME")
            if xdg_data_home:
                return Path(xdg_data_home) / settings.app_dir_name
            return Path.home() / ".local" / "share" / settings.app_dir_name

    async def ensure_paths(self) -> None:
        """Ensure storage directories and files exist with proper permissions."""
        # Create app directory
        self.app_dir.mkdir(parents=True, exist_ok=True)

        # Create token file with restricted permissions if it doesn't exist
        if not self.github_token_path.exists():
            async with aiofiles.open(self.github_token_path, "w") as f:
                await f.write("")
            # Set permissions to read/write for owner only (0o600)
            os.chmod(self.github_token_path, stat.S_IRUSR | stat.S_IWUSR)

    async def save_github_token(self, token: str) -> None:
        """Save GitHub token to secure storage."""
        await self.ensure_paths()
        async with aiofiles.open(self.github_token_path, "w") as f:
            await f.write(token)

    async def load_github_token(self) -> Optional[str]:
        """Load GitHub token from secure storage."""
        try:
            if not self.github_token_path.exists():
                return None

            async with aiofiles.open(self.github_token_path, "r") as f:
                token = await f.read()
                return token.strip() if token.strip() else None
        except Exception:
            return None

    async def clear_github_token(self) -> None:
        """Clear stored GitHub token."""
        if self.github_token_path.exists():
            async with aiofiles.open(self.github_token_path, "w") as f:
                await f.write("")