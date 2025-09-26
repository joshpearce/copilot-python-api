#!/usr/bin/env python3
"""
GitHub Copilot API Proxy - Python Implementation
Command-line interface for the Copilot API proxy server.
"""

import asyncio
import sys
from typing import Optional

import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel

from src.auth.token_manager import TokenManager
from src.auth.github_oauth import GitHubOAuth
from src.config.settings import settings


app = typer.Typer(
    name="copilot-python-api",
    help="GitHub Copilot API Proxy - Python Implementation",
    add_completion=False
)
console = Console()


@app.command()
def start(
    port: int = typer.Option(4141, "--port", "-p", help="Port to listen on"),
    host: str = typer.Option("localhost", "--host", help="Host to bind to"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging"),
    account_type: str = typer.Option("individual", "--account-type", "-a", help="Account type (individual, business, enterprise)"),
    github_token: Optional[str] = typer.Option(None, "--github-token", "-g", help="Provide GitHub token directly"),
):
    """Start the Copilot API server."""

    # Update settings
    settings.port = port
    settings.host = host
    settings.verbose = verbose
    settings.account_type = account_type
    if github_token:
        settings.github_token = github_token

    console.print(Panel.fit(
        f"[bold]GitHub Copilot API Proxy[/bold]\n\n"
        f"🚀 Starting server on [blue]http://{host}:{port}[/blue]\n"
        f"📁 Account type: [green]{account_type}[/green]\n"
        f"🔍 Verbose logging: [yellow]{'Enabled' if verbose else 'Disabled'}[/yellow]",
        title="🤖 Copilot Python API",
        border_style="blue"
    ))

    # Start the server
    uvicorn.run(
        "src.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="debug" if verbose else "info"
    )


@app.command()
def auth(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging"),
    show_token: bool = typer.Option(False, "--show-token", help="Show GitHub token after authentication"),
):
    """Run GitHub authentication flow without starting the server."""

    async def run_auth():
        console.print("[yellow]Starting GitHub authentication...[/yellow]")

        oauth = GitHubOAuth()
        token = await oauth.authenticate()

        # Save token
        token_manager = TokenManager()
        await token_manager.storage.save_github_token(token)

        console.print("[green]✓ Authentication completed and token saved![/green]")

        if show_token:
            console.print(f"[dim]GitHub token: {token}[/dim]")

        console.print("[blue]You can now start the server with: python cli.py start[/blue]")

    asyncio.run(run_auth())


@app.command()
def check_usage():
    """Show your current GitHub Copilot usage and quota information."""

    async def run_check():
        try:
            token_manager = TokenManager()
            await token_manager.initialize()

            from src.api.openai_compat import CopilotAPIClient
            client = CopilotAPIClient(token_manager)
            usage_info = await client.get_usage()

            console.print(Panel.fit(
                f"[bold]GitHub Copilot Usage Information[/bold]\n\n"
                f"Quota: {usage_info.quota}\n"
                f"Usage: {usage_info.usage}",
                title="📊 Usage Stats",
                border_style="green"
            ))

        except Exception as e:
            console.print(f"[red]Error checking usage: {e}[/red]")
            sys.exit(1)

    asyncio.run(run_check())


@app.command()
def debug(
    json_output: bool = typer.Option(False, "--json", help="Output debug info as JSON"),
):
    """Display diagnostic information for troubleshooting."""

    import json as json_module
    import platform
    from pathlib import Path
    from src.storage.token_storage import TokenStorage

    debug_info = {
        "version": "1.0.0",
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "settings": {
            "github_client_id": settings.github_client_id,
            "account_type": settings.account_type,
            "app_dir": str(TokenStorage()._get_app_data_dir()),
        }
    }

    if json_output:
        console.print(json_module.dumps(debug_info, indent=2))
    else:
        console.print(Panel.fit(
            f"[bold]Debug Information[/bold]\n\n"
            f"Version: [green]{debug_info['version']}[/green]\n"
            f"Python: [blue]{debug_info['python_version']}[/blue]\n"
            f"Platform: [yellow]{debug_info['platform']}[/yellow]\n"
            f"Account Type: [magenta]{debug_info['settings']['account_type']}[/magenta]\n"
            f"App Directory: [dim]{debug_info['settings']['app_dir']}[/dim]",
            title="🔧 Debug Info",
            border_style="yellow"
        ))


if __name__ == "__main__":
    app()