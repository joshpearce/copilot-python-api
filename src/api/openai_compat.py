import json
import time
import uuid
from typing import List, Dict, Any, AsyncGenerator

import httpx
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from .models import (
    ChatCompletionRequest, ChatCompletionResponse, ChatCompletionChoice,
    ChatCompletionStreamResponse, ChatCompletionStreamChoice, ChatCompletionStreamDelta,
    ModelsResponse, Model, EmbeddingRequest, EmbeddingResponse, EmbeddingData,
    UsageInfo, ChatMessage
)
from ..config.headers import copilot_headers, copilot_base_url
from ..config.settings import settings


class CopilotAPIClient:
    """Client for making requests to the Copilot API."""

    def __init__(self, token_manager):
        self.token_manager = token_manager

    def _get_headers(self, vision: bool = False) -> Dict[str, str]:
        """Get headers for Copilot API requests."""
        return copilot_headers(
            self.token_manager.get_copilot_token(),
            self.token_manager.get_vscode_version(),
            vision
        )

    def _get_base_url(self) -> str:
        """Get the Copilot API base URL."""
        return copilot_base_url(settings.account_type)

    async def get_models(self) -> ModelsResponse:
        """Get available models from Copilot API."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self._get_base_url()}/v1/engines",
                headers=self._get_headers()
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Failed to get models: {response.text}"
                )

            data = response.json()
            models = []
            for engine in data.get("data", []):
                models.append(Model(
                    id=engine["id"],
                    created=int(time.time()),
                    owned_by="github-copilot"
                ))

            return ModelsResponse(data=models)

    async def create_chat_completion(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        """Create a chat completion."""
        # Convert messages to Copilot format
        copilot_messages = []
        for msg in request.messages:
            copilot_messages.append({
                "role": msg.role,
                "content": msg.content
            })

        copilot_request = {
            "messages": copilot_messages,
            "model": request.model,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
            "stream": False,
        }

        if request.top_p is not None:
            copilot_request["top_p"] = request.top_p

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self._get_base_url()}/v1/chat/completions",
                headers=self._get_headers(),
                json=copilot_request
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Failed to create chat completion: {response.text}"
                )

            data = response.json()

            # Convert response to OpenAI format
            choices = []
            for choice in data.get("choices", []):
                choices.append(ChatCompletionChoice(
                    index=choice["index"],
                    message=ChatMessage(
                        role=choice["message"]["role"],
                        content=choice["message"]["content"]
                    ),
                    finish_reason=choice.get("finish_reason")
                ))

            return ChatCompletionResponse(
                id=data.get("id", str(uuid.uuid4())),
                created=data.get("created", int(time.time())),
                model=data.get("model", request.model),
                choices=choices,
                usage=data.get("usage")
            )

    async def create_chat_completion_stream(self, request: ChatCompletionRequest) -> StreamingResponse:
        """Create a streaming chat completion."""
        # Convert messages to Copilot format
        copilot_messages = []
        for msg in request.messages:
            copilot_messages.append({
                "role": msg.role,
                "content": msg.content
            })

        copilot_request = {
            "messages": copilot_messages,
            "model": request.model,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
            "stream": True,
        }

        if request.top_p is not None:
            copilot_request["top_p"] = request.top_p

        async def generate_stream():
            async with httpx.AsyncClient(timeout=60.0) as client:
                async with client.stream(
                    "POST",
                    f"{self._get_base_url()}/v1/chat/completions",
                    headers=self._get_headers(),
                    json=copilot_request
                ) as response:
                    if response.status_code != 200:
                        raise HTTPException(
                            status_code=response.status_code,
                            detail=f"Failed to create chat completion stream: {response.text}"
                        )

                    completion_id = str(uuid.uuid4())
                    created_time = int(time.time())

                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]  # Remove "data: " prefix

                            if data_str.strip() == "[DONE]":
                                yield f"data: [DONE]\n\n"
                                break

                            try:
                                data = json.loads(data_str)

                                # Convert to OpenAI format
                                choices = []
                                for choice in data.get("choices", []):
                                    delta = ChatCompletionStreamDelta()
                                    if "delta" in choice:
                                        if "role" in choice["delta"]:
                                            delta.role = choice["delta"]["role"]
                                        if "content" in choice["delta"]:
                                            delta.content = choice["delta"]["content"]

                                    choices.append(ChatCompletionStreamChoice(
                                        index=choice["index"],
                                        delta=delta,
                                        finish_reason=choice.get("finish_reason")
                                    ))

                                stream_response = ChatCompletionStreamResponse(
                                    id=completion_id,
                                    created=created_time,
                                    model=data.get("model", request.model),
                                    choices=choices
                                )

                                yield f"data: {stream_response.model_dump_json()}\n\n"

                            except json.JSONDecodeError:
                                continue

        return StreamingResponse(
            generate_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )

    async def create_embeddings(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """Create embeddings."""
        copilot_request = {
            "input": request.input,
            "model": request.model,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self._get_base_url()}/v1/embeddings",
                headers=self._get_headers(),
                json=copilot_request
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Failed to create embeddings: {response.text}"
                )

            data = response.json()

            # Convert response to OpenAI format
            embeddings = []
            for i, embedding in enumerate(data.get("data", [])):
                embeddings.append(EmbeddingData(
                    embedding=embedding["embedding"],
                    index=i
                ))

            return EmbeddingResponse(
                data=embeddings,
                model=data.get("model", request.model),
                usage=data.get("usage", {})
            )

    async def get_usage(self) -> UsageInfo:
        """Get usage information."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.github.com/copilot/usage",
                headers={
                    "authorization": f"token {self.token_manager.github_token}",
                    "accept": "application/json"
                }
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Failed to get usage: {response.text}"
                )

            data = response.json()
            return UsageInfo(quota=data, usage=data)