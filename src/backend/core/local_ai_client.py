#!/usr/bin/env python3
"""
Local AI Client for Auriel AI
Replaces external OpenAI API calls with local model services
"""

import os
import logging
from typing import Dict, List, Optional, Any, Union
import httpx
import asyncio
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ChatMessage:
    role: str
    content: str

class LocalAIClient:
    """
    Drop-in replacement for OpenAI client using local model services
    """
    
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or os.getenv("MODEL_MANAGER_URL", "http://model-manager:8004")
        self.client = httpx.AsyncClient(timeout=60.0)
        self.chat = ChatCompletion(self)
        self.embeddings = Embeddings(self)
        self.audio = Audio(self)
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()

class ChatCompletion:
    """Chat completion interface compatible with OpenAI"""
    
    def __init__(self, client: LocalAIClient):
        self.client = client
    
    async def create(
        self,
        model: str = "llama2",
        messages: List[Dict[str, str]] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Create chat completion using local models"""
        
        # Convert messages to single prompt
        prompt = self._messages_to_prompt(messages or [])
        
        # Prepare request for model manager
        request_data = {
            "task": "text_generation",
            "content": prompt,
            "model": model,
            "parameters": {
                "temperature": temperature,
                "max_tokens": max_tokens,
                **kwargs
            }
        }
        
        try:
            response = await self.client.client.post(
                f"{self.client.base_url}/process",
                json=request_data
            )
            response.raise_for_status()
            result = response.json()
            
            # Format response to match OpenAI API
            return {
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": result["result"]
                    },
                    "finish_reason": "stop"
                }],
                "model": result["model_used"],
                "usage": {
                    "total_tokens": len(prompt.split()) + len(result["result"].split()),
                    "prompt_tokens": len(prompt.split()),
                    "completion_tokens": len(result["result"].split())
                }
            }
        
        except Exception as e:
            logger.error(f"Chat completion failed: {e}")
            raise
    
    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """Convert OpenAI messages format to single prompt"""
        prompt_parts = []
        
        for message in messages:
            role = message.get("role", "user")
            content = message.get("content", "")
            
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"Human: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        
        return "\n".join(prompt_parts) + "\nAssistant:"

class Embeddings:
    """Embeddings interface compatible with OpenAI"""
    
    def __init__(self, client: LocalAIClient):
        self.client = client
    
    async def create(
        self,
        input: Union[str, List[str]],
        model: str = "text-embedding-ada-002",
        **kwargs
    ) -> Dict[str, Any]:
        """Create embeddings using local models"""
        
        # Ensure input is a list
        texts = [input] if isinstance(input, str) else input
        
        embeddings_data = []
        
        for i, text in enumerate(texts):
            request_data = {
                "task": "embedding",
                "content": text,
                "parameters": kwargs
            }
            
            try:
                response = await self.client.client.post(
                    f"{self.client.base_url}/process",
                    json=request_data
                )
                response.raise_for_status()
                result = response.json()
                
                embeddings_data.append({
                    "object": "embedding",
                    "index": i,
                    "embedding": result["result"]
                })
            
            except Exception as e:
                logger.error(f"Embedding creation failed for text {i}: {e}")
                raise
        
        return {
            "object": "list",
            "data": embeddings_data,
            "model": model,
            "usage": {
                "prompt_tokens": sum(len(text.split()) for text in texts),
                "total_tokens": sum(len(text.split()) for text in texts)
            }
        }

class Audio:
    """Audio interface compatible with OpenAI"""
    
    def __init__(self, client: LocalAIClient):
        self.client = client
        self.transcriptions = Transcriptions(client)

class Transcriptions:
    """Audio transcription interface"""
    
    def __init__(self, client: LocalAIClient):
        self.client = client
    
    async def create(
        self,
        file,
        model: str = "whisper-1",
        **kwargs
    ) -> Dict[str, Any]:
        """Create transcription using local Whisper"""
        
        try:
            # Read file content (assuming it's already base64 encoded or file-like)
            if hasattr(file, 'read'):
                content = file.read()
            else:
                content = file
            
            request_data = {
                "task": "transcription",
                "content": content,
                "model": model,
                "parameters": kwargs
            }
            
            response = await self.client.client.post(
                f"{self.client.base_url}/process",
                json=request_data
            )
            response.raise_for_status()
            result = response.json()
            
            return {
                "text": result["result"]
            }
        
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise

class LocalOpenAI:
    """
    Main class that mimics the OpenAI client interface
    """
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        # Ignore api_key for local deployment
        self._client = LocalAIClient(base_url)
    
    @property
    def chat(self):
        return self._client.chat
    
    @property
    def embeddings(self):
        return self._client.embeddings
    
    @property
    def audio(self):
        return self._client.audio
    
    async def close(self):
        await self._client.close()

# Factory function to create client based on environment
def create_ai_client(force_local: bool = None) -> Union[LocalOpenAI, Any]:
    """
    Create AI client - local or OpenAI based on configuration
    """
    
    # Check if we should use local models
    use_local = force_local or os.getenv("USE_LOCAL_AI", "false").lower() == "true"
    airgapped_mode = os.getenv("AIRGAPPED_MODE", "false").lower() == "true"
    
    if use_local or airgapped_mode:
        logger.info("Using local AI models")
        return LocalOpenAI()
    
    # Fall back to OpenAI if available and not in air-gapped mode
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if openai_api_key and not airgapped_mode:
        try:
            import openai
            logger.info("Using OpenAI API")
            return openai.AsyncOpenAI(api_key=openai_api_key)
        except ImportError:
            logger.warning("OpenAI library not available, falling back to local models")
            return LocalOpenAI()
    
    # Default to local models
    logger.info("No OpenAI API key found, using local models")
    return LocalOpenAI()

# Async context manager for proper cleanup
class AIClientManager:
    def __init__(self, force_local: bool = None):
        self.force_local = force_local
        self.client = None
    
    async def __aenter__(self):
        self.client = create_ai_client(self.force_local)
        return self.client
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if hasattr(self.client, 'close'):
            await self.client.close()
