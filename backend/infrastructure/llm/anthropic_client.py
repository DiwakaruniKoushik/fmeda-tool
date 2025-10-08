"""
Anthropic Claude API client implementation.
Uses the Messages API for Claude models.
"""
import aiohttp
from typing import Dict, Any
import logging

from .base_client import LLMClient, ProcessingError
from config.settings import settings

logger = logging.getLogger(__name__)


class AnthropicClient(LLMClient):
    """Anthropic Claude API client implementation"""
    
    def __init__(self):
        """Initialize Anthropic client with settings from config"""
        super().__init__(timeout=settings.anthropic_timeout)
        self.api_key = settings.anthropic_api_key
        self.model = settings.anthropic_model
        self.temperature = settings.anthropic_temperature
        self.max_tokens = settings.anthropic_max_tokens
        
        if not self.api_key:
            raise ValueError(
                "Anthropic API key not configured. Set ANTHROPIC_API_KEY in environment."
            )
        
        logger.info(
            f"Initialized Anthropic client: model={self.model}, "
            f"timeout={self.timeout}s"
        )
    
    async def _call_api(self, prompt: str, **kwargs) -> str:
        """
        Call Anthropic Messages API with the given prompt.
        
        Args:
            prompt: The prompt to send
            **kwargs: Override default parameters (temperature, max_tokens, etc.)
            
        Returns:
            Raw text response from Claude
            
        Raises:
            ProcessingError: If API call fails
        """
        url = "https://api.anthropic.com/v1/messages"
        
        headers = {
            "anthropic-version": "2023-06-01",
            "x-api-key": self.api_key,
            "content-type": "application/json"
        }
        
        # Build request payload for Messages API
        payload = {
            "model": self.model,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    # Check for HTTP errors
                    if response.status != 200:
                        error_text = await response.text()
                        raise ProcessingError(
                            f"Anthropic API error {response.status}: {error_text}"
                        )
                    
                    # Parse response
                    result = await response.json()
                    
                    # Extract text from Messages API response
                    # Response format: { "content": [{ "type": "text", "text": "..." }], ... }
                    if "content" not in result or not result["content"]:
                        raise ProcessingError(
                            f"Anthropic response missing content: {result}"
                        )
                    
                    # Get first content block (should be text)
                    content_block = result["content"][0]
                    if content_block.get("type") != "text":
                        raise ProcessingError(
                            f"Unexpected content type: {content_block.get('type')}"
                        )
                    
                    return content_block["text"]
                    
        except aiohttp.ClientError as e:
            raise ProcessingError(f"Anthropic connection error: {str(e)}")
        except Exception as e:
            raise ProcessingError(f"Anthropic API call failed: {str(e)}")