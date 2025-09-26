import os
import stat
from pathlib import Path
from typing import Optional

import aiofiles

from ..config.settings import settings


class TokenStorage:
    """Handles secure storage and retrieval of GitHub tokens."""

    def __init__(self):
        self.app_dir = Path.home() / ".local" / "share" / settings.app_dir_name
        self.github_token_path = self.app_dir / "github_token"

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