from pydantic_settings import BaseSettings
from typing import Literal


class Settings(BaseSettings):
    """Application configuration settings."""

    # Server configuration
    port: int = 4141
    host: str = "localhost"
    verbose: bool = False

    # GitHub configuration
    github_client_id: str = "Iv1.b507a08c87ecfe98"
    github_base_url: str = "https://github.com"
    github_api_base_url: str = "https://api.github.com"
    github_scopes: str = "read:user"

    # Copilot configuration
    account_type: Literal["individual", "business", "enterprise"] = "individual"
    copilot_version: str = "0.26.7"
    api_version: str = "2025-04-01"

    # Storage configuration
    app_dir_name: str = "copilot-python-api"

    # Optional GitHub token (for non-interactive environments)
    github_token: str = ""

    model_config = {
        "env_prefix": "COPILOT_",
        "env_file": ".env"
    }


settings = Settings()