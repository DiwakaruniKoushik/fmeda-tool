"""
Factory for creating LLM clients based on configuration.
"""
import logging

from .base_client import LLMClient
from .ollama_client import OllamaClient
from .anthropic_client import AnthropicClient
from config.settings import settings

logger = logging.getLogger(__name__)


def get_llm_client() -> LLMClient:
    """
    Factory function to get configured LLM client.
    
    Returns:
        Configured LLM client instance
        
    Raises:
        ValueError: If provider is unknown or not configured
    """
    provider = settings.llm_provider.lower()
    
    logger.info(f"Creating LLM client for provider: {provider}")
    
    if provider == "ollama":
        return OllamaClient()
    
    elif provider == "anthropic":
        return AnthropicClient()
    
    elif provider == "openai":
        raise NotImplementedError(
            "OpenAI client not yet implemented. Use 'ollama' or 'anthropic' provider."
        )
    
    else:
        raise ValueError(
            f"Unknown LLM provider: {provider}. "
            f"Valid options: 'ollama', 'anthropic'"
        )