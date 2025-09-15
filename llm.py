"""
LLM Client for AI Mentor Pro.

Provides an interface to interact with various language models, with support for
local models via Ollama and external APIs.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Union, AsyncGenerator

import aiohttp
import backoff
from pydantic import BaseModel, Field, HttpUrl

from ..config import settings
from ..utils import async_retry, exponential_backoff

logger = logging.getLogger(__name__)


class MessageRole(str, Enum):
    """Roles for chat messages."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    FUNCTION = "function"


@dataclass
class Message:
    """A message in a conversation."""
    role: MessageRole
    content: str
    name: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary format for API calls."""
        return {
            "role": self.role.value,
            "content": self.content,
            **({} if self.name is None else {"name": self.name})
        }


@dataclass
class ModelInfo:
    """Information about an available model."""
    id: str
    name: str
    description: str
    context_size: int
    supports_functions: bool = False
    is_local: bool = False
    is_available: bool = True


class LLMError(Exception):
    """Base exception for LLM-related errors."""
    pass


class LLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def generate(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a response to a list of messages.

        Args:
            messages: List of messages in the conversation.
            temperature: Controls randomness (0-2).
            max_tokens: Maximum number of tokens to generate.
            **kwargs: Additional model-specific parameters.

        Returns:
            The generated response text.
        """
        pass

    @abstractmethod
    async def stream(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Stream a response to a list of messages.

        Args:
            messages: List of messages in the conversation.
            temperature: Controls randomness (0-2).
            max_tokens: Maximum number of tokens to generate.
            **kwargs: Additional model-specific parameters.

        Yields:
            Chunks of the generated response.
        """
        pass

    @abstractmethod
    async def list_models(self) -> List[ModelInfo]:
        """List available models.

        Returns:
            List of available models with their information.
        """
        pass

    @abstractmethod
    async def get_model_info(self, model_id: str) -> Optional[ModelInfo]:
        """Get information about a specific model.

        Args:
            model_id: The ID of the model to get info for.

        Returns:
            Model information if found, None otherwise.
        """
        pass


class OllamaClient(LLMClient):
    """Client for interacting with Ollama's local LLM API."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        default_model: str = "llama3.1:8b",
        timeout: int = 300,
    ):
        """Initialize the Ollama client.

        Args:
            base_url: Base URL of the Ollama API server.
            default_model: Default model to use if none specified.
            timeout: Request timeout in seconds.
        """
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self._session = None
        self._available_models = None
        self._model_info_cache = {}

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create an aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=self.timeout)
        return self._session

    async def close(self):
        """Close the client and release resources."""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None

    @async_retry(max_retries=3, backoff=exponential_backoff(1, 60))
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make an HTTP request to the Ollama API."""
        session = await self._get_session()
        url = f"{self.base_url}/api{endpoint}"
        
        try:
            async with session.request(method, url, **kwargs) as response:
                response.raise_for_status()
                return await response.json()
        except aiohttp.ClientError as e:
            logger.error(f"Request to {url} failed: {e}")
            raise LLMError(f"API request failed: {e}")

    async def generate(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a response to a list of messages.

        Args:
            messages: List of messages in the conversation.
            model: Model to use for generation. Defaults to the client's default model.
            temperature: Controls randomness (0-2).
            max_tokens: Maximum number of tokens to generate.
            **kwargs: Additional parameters to pass to the API.

        Returns:
            The generated response text.
        """
        model = model or self.default_model
        
        # Convert messages to Ollama format
        ollama_messages = [
            {"role": msg.role.value, "content": msg.content}
            for msg in messages
        ]
        
        # Prepare request data
        data = {
            "model": model,
            "messages": ollama_messages,
            "options": {
                "temperature": max(0.01, min(temperature, 2.0)),
                **kwargs
            },
        }
        
        if max_tokens:
            data["options"]["num_predict"] = max_tokens
        
        # Make the request
        response = await self._make_request(
            "POST",
            "/chat",
            json=data,
            headers={"Content-Type": "application/json"}
        )
        
        return response.get("message", {}).get("content", "")

    async def stream(
        self,
        messages: List[Message],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Stream a response to a list of messages.

        Args:
            messages: List of messages in the conversation.
            model: Model to use for generation. Defaults to the client's default model.
            temperature: Controls randomness (0-2).
            max_tokens: Maximum number of tokens to generate.
            **kwargs: Additional parameters to pass to the API.

        Yields:
            Chunks of the generated response.
        """
        model = model or self.default_model
        
        # Convert messages to Ollama format
        ollama_messages = [
            {"role": msg.role.value, "content": msg.content}
            for msg in messages
        ]
        
        # Prepare request data
        data = {
            "model": model,
            "messages": ollama_messages,
            "stream": True,
            "options": {
                "temperature": max(0.01, min(temperature, 2.0)),
                **kwargs
            },
        }
        
        if max_tokens:
            data["options"]["num_predict"] = max_tokens
        
        session = await self._get_session()
        url = f"{self.base_url}/api/chat"
        
        try:
            async with session.post(url, json=data) as response:
                response.raise_for_status()
                
                async for line in response.content:
                    if not line.strip():
                        continue
                        
                    try:
                        chunk = json.loads(line)
                        if "message" in chunk and "content" in chunk["message"]:
                            yield chunk["message"]["content"]
                    except json.JSONDecodeError:
                        logger.warning(f"Failed to parse chunk: {line}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"Streaming request failed: {e}")
            raise LLMError(f"Streaming request failed: {e}")

    async def list_models(self) -> List[ModelInfo]:
        """List available models.

        Returns:
            List of available models with their information.
        """
        if self._available_models is not None:
            return self._available_models
            
        try:
            response = await self._make_request("GET", "/tags")
            models = response.get("models", [])
            
            self._available_models = [
                ModelInfo(
                    id=model["model"],
                    name=model["name"],
                    description=model.get("details", {}).get("description", ""),
                    context_size=model.get("details", {}).get("context_size", 2048),
                    is_local=True,
                    supports_functions=False,
                )
                for model in models
            ]
            
            return self._available_models
            
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []

    async def get_model_info(self, model_id: str) -> Optional[ModelInfo]:
        """Get information about a specific model.

        Args:
            model_id: The ID of the model to get info for.

        Returns:
            Model information if found, None otherwise.
        """
        if model_id in self._model_info_cache:
            return self._model_info_cache[model_id]
            
        try:
            # First check if it's in our available models
            models = await self.list_models()
            for model in models:
                if model.id == model_id or model.name == model_id:
                    self._model_info_cache[model_id] = model
                    return model
            
            # If not found, try to get it directly
            response = await self._make_request(
                "POST",
                "/show",
                json={"name": model_id}
            )
            
            if not response:
                return None
                
            model_info = ModelInfo(
                id=response["name"],
                name=response["name"].split(":")[0],
                description=response.get("details", {}).get("description", ""),
                context_size=response.get("details", {}).get("context_size", 2048),
                is_local=True,
                supports_functions=False,
            )
            
            self._model_info_cache[model_id] = model_info
            return model_info
            
        except Exception as e:
            logger.error(f"Failed to get model info for {model_id}: {e}")
            return None


# Factory function to create the appropriate client
def create_llm_client(
    client_type: str = "ollama",
    **kwargs
) -> LLMClient:
    """Create an LLM client of the specified type.
    
    Args:
        client_type: Type of client to create ("ollama", "openai", etc.)
        **kwargs: Additional arguments to pass to the client constructor.
        
    Returns:
        An instance of the requested LLM client.
        
    Raises:
        ValueError: If the client type is not supported.
    """
    client_type = client_type.lower()
    
    if client_type == "ollama":
        return OllamaClient(**kwargs)
    # Add other client types here as needed
    else:
        raise ValueError(f"Unsupported LLM client type: {client_type}")


# Default client instance
llm_client = OllamaClient(
    base_url=settings.ollama_base_url,
    default_model=settings.ollama_model,
    timeout=settings.ollama_timeout
)
