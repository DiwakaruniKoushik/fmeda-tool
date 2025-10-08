# backend/infrastructure/llm/ollama_client.py
"""
Ollama LLM client implementation.
Connects to local Ollama instance for model inference.
"""
import aiohttp
from typing import Dict, Any
import logging

from .base_client import LLMClient, ProcessingError
from config.settings import settings

logger = logging.getLogger(__name__)


class OllamaClient(LLMClient):
    """Ollama LLM client implementation"""
    
    def __init__(self):
        """Initialize Ollama client with settings from config"""
        super().__init__(timeout=settings.ollama_timeout)
        self.host = settings.ollama_host
        self.model = settings.ollama_model
        self.temperature = settings.ollama_temperature
        self.max_tokens = settings.ollama_max_tokens
        
        logger.info(
            f"Initialized Ollama client: {self.host}, "
            f"model={self.model}, timeout={self.timeout}s"
        )
    
    async def _call_api(self, prompt: str, **kwargs) -> str:
        """
        Call Ollama API with the given prompt.
        
        Args:
            prompt: The prompt to send
            **kwargs: Override default parameters (temperature, max_tokens, etc.)
            
        Returns:
            Raw text response from Ollama
            
        Raises:
            ProcessingError: If API call fails
        """
        url = f"{self.host}/api/generate"
        
        # Build request payload
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,  # We want complete response, not streaming
            "options": {
                "temperature": kwargs.get("temperature", self.temperature),
                "num_predict": kwargs.get("max_tokens", self.max_tokens),
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    # Check for HTTP errors
                    if response.status != 200:
                        error_text = await response.text()
                        raise ProcessingError(
                            f"Ollama API error {response.status}: {error_text}"
                        )
                    
                    # Parse response
                    result = await response.json()
                    
                    # Ollama returns response in 'response' field
                    if "response" not in result:
                        raise ProcessingError(
                            f"Ollama response missing 'response' field: {result}"
                        )
                    
                    return result["response"]
                    
        except aiohttp.ClientError as e:
            raise ProcessingError(f"Ollama connection error: {str(e)}")
        except Exception as e:
            raise ProcessingError(f"Ollama API call failed: {str(e)}")