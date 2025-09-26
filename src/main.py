import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from rich.console import Console

from .auth.token_manager import TokenManager
from .api.openai_compat import CopilotAPIClient
from .api.models import (
    ChatCompletionRequest, EmbeddingRequest, UsageInfo
)
from .config.settings import settings


console = Console()

# Global instances
token_manager: TokenManager = None
copilot_client: CopilotAPIClient = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan context manager."""
    global token_manager, copilot_client

    console.print("[bold blue]🚀 Starting Copilot Python API[/bold blue]")

    # Initialize token manager
    token_manager = TokenManager()
    github_token = settings.github_token if settings.github_token else None
    await token_manager.initialize(github_token)

    # Initialize Copilot client
    copilot_client = CopilotAPIClient(token_manager)

    console.print(f"[green]✓ Server ready on http://{settings.host}:{settings.port}[/green]")
    console.print(f"[green]✓ Account type: {settings.account_type}[/green]")

    yield

    # Cleanup
    if token_manager:
        await token_manager.cleanup()
    console.print("[yellow]👋 Shutting down Copilot Python API[/yellow]")


app = FastAPI(
    title="GitHub Copilot API Proxy",
    description="OpenAI-compatible API proxy for GitHub Copilot",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "GitHub Copilot API Proxy",
        "version": "1.0.0",
        "account_type": settings.account_type
    }


@app.get("/v1/models")
async def get_models():
    """Get available models."""
    try:
        return await copilot_client.get_models()
    except Exception as e:
        console.print(f"[red]Error getting models: {e}[/red]")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/v1/chat/completions")
async def create_chat_completion(request: ChatCompletionRequest):
    """Create a chat completion."""
    try:
        if request.stream:
            return await copilot_client.create_chat_completion_stream(request)
        else:
            return await copilot_client.create_chat_completion(request)
    except Exception as e:
        console.print(f"[red]Error creating chat completion: {e}[/red]")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/v1/embeddings")
async def create_embeddings(request: EmbeddingRequest):
    """Create embeddings."""
    try:
        return await copilot_client.create_embeddings(request)
    except Exception as e:
        console.print(f"[red]Error creating embeddings: {e}[/red]")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/usage")
async def get_usage():
    """Get usage information."""
    try:
        return await copilot_client.get_usage()
    except Exception as e:
        console.print(f"[red]Error getting usage: {e}[/red]")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/token")
async def get_current_token():
    """Get current Copilot token (for debugging)."""
    try:
        return {
            "token": token_manager.get_copilot_token(),
            "vscode_version": token_manager.get_vscode_version()
        }
    except Exception as e:
        console.print(f"[red]Error getting token: {e}[/red]")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=False
    )