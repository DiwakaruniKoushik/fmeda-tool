"""
Unit tests for LLM clients.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_llm_clients.py -v
"""
import pytest
import asyncio
import json
from unittest.mock import Mock, patch, AsyncMock

from infrastructure.llm.base_client import LLMClient, ProcessingError
from infrastructure.llm.ollama_client import OllamaClient
from infrastructure.llm.anthropic_client import AnthropicClient
from infrastructure.llm.client_factory import get_llm_client


# Test concrete implementation for base client tests
class MockLLMClient(LLMClient):
    """Mock implementation of LLMClient"""
    
    def __init__(self, mock_response: str = '{"test": "value"}'):
        super().__init__(timeout=5)
        self.mock_response = mock_response
        self.call_count = 0
    
    async def _call_api(self, prompt: str, **kwargs) -> str:
        self.call_count += 1
        return self.mock_response


class TestBaseLLMClient:
    """Test base LLM client functionality"""
    
    @pytest.mark.asyncio
    async def test_successful_json_parsing(self):
        """Test successful JSON response parsing"""
        client = MockLLMClient('{"key": "value", "number": 42}')
        result = await client.generate_json("test prompt")
        
        assert result == {"key": "value", "number": 42}
        assert client.call_count == 1
    
    @pytest.mark.asyncio
    async def test_json_with_markdown_wrapper(self):
        """Test parsing JSON wrapped in markdown code blocks"""
        client = MockLLMClient('```json\n{"wrapped": true}\n```')
        result = await client.generate_json("test prompt")
        
        assert result == {"wrapped": True}
    
    @pytest.mark.asyncio
    async def test_json_with_simple_markdown(self):
        """Test parsing JSON with simple markdown wrapper"""
        client = MockLLMClient('```\n{"simple": "wrapper"}\n```')
        result = await client.generate_json("test prompt")
        
        assert result == {"simple": "wrapper"}
    
    @pytest.mark.asyncio
    async def test_retry_on_timeout(self):
        """Test retry logic on timeout"""
        
        class TimeoutClient(LLMClient):
            def __init__(self):
                super().__init__(timeout=1)
                self.attempt = 0
            
            async def _call_api(self, prompt: str, **kwargs) -> str:
                self.attempt += 1
                if self.attempt < 2:
                    await asyncio.sleep(2)  # Timeout
                return '{"success": true}'
        
        client = TimeoutClient()
        result = await client.generate_json("test", max_retries=2)
        
        assert result == {"success": True}
        assert client.attempt == 2
    
    @pytest.mark.asyncio
    async def test_retry_on_json_error(self):
        """Test retry logic on JSON parse error"""
        
        class InvalidJSONClient(LLMClient):
            def __init__(self):
                super().__init__(timeout=5)
                self.attempt = 0
            
            async def _call_api(self, prompt: str, **kwargs) -> str:
                self.attempt += 1
                if self.attempt < 2:
                    return "invalid json {"
                return '{"valid": "json"}'
        
        client = InvalidJSONClient()
        result = await client.generate_json("test", max_retries=2)
        
        assert result == {"valid": "json"}
        assert client.attempt == 2
    
    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self):
        """Test that ProcessingError is raised after max retries"""
        
        class AlwaysFailClient(LLMClient):
            async def _call_api(self, prompt: str, **kwargs) -> str:
                return "not valid json"
        
        client = AlwaysFailClient()
        
        with pytest.raises(ProcessingError) as exc_info:
            await client.generate_json("test", max_retries=1)
        
        assert "failed after 2 attempts" in str(exc_info.value)


class TestOllamaClient:
    """Test Ollama client implementation"""
    
    @pytest.mark.asyncio
    async def test_successful_api_call(self):
        """Test successful Ollama API call"""
        mock_response = {
            "response": '{"test": "ollama"}',
            "model": "test-model"
        }
        
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_post.return_value.__aenter__.return_value.status = 200
            mock_post.return_value.__aenter__.return_value.json = AsyncMock(
                return_value=mock_response
            )
            
            client = OllamaClient()
            result = await client.generate_json("test prompt")
            
            assert result == {"test": "ollama"}
    
    @pytest.mark.asyncio
    async def test_api_error_handling(self):
        """Test Ollama API error handling"""
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_post.return_value.__aenter__.return_value.status = 500
            mock_post.return_value.__aenter__.return_value.text = AsyncMock(
                return_value="Internal Server Error"
            )
            
            client = OllamaClient()
            
            with pytest.raises(ProcessingError) as exc_info:
                await client.generate_json("test prompt")
            
            assert "Ollama API error 500" in str(exc_info.value)


class TestAnthropicClient:
    """Test Anthropic client implementation"""
    
    @pytest.mark.asyncio
    async def test_successful_api_call(self):
        """Test successful Anthropic API call"""
        mock_response = {
            "content": [
                {
                    "type": "text",
                    "text": '{"test": "anthropic"}'
                }
            ],
            "model": "claude-3-opus-20240229"
        }
        
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_post.return_value.__aenter__.return_value.status = 200
            mock_post.return_value.__aenter__.return_value.json = AsyncMock(
                return_value=mock_response
            )
            
            # Mock the API key
            with patch('infrastructure.llm.anthropic_client.settings.anthropic_api_key', 'test-key'):
                client = AnthropicClient()
                result = await client.generate_json("test prompt")
                
                assert result == {"test": "anthropic"}
    
    @pytest.mark.asyncio
    async def test_missing_api_key(self):
        """Test that missing API key raises error"""
        with patch('infrastructure.llm.anthropic_client.settings.anthropic_api_key', None):
            with pytest.raises(ValueError) as exc_info:
                AnthropicClient()
            
            assert "API key not configured" in str(exc_info.value)


class TestClientFactory:
    """Test LLM client factory"""
    
    def test_get_ollama_client(self):
        """Test getting Ollama client from factory"""
        with patch('infrastructure.llm.client_factory.settings.llm_provider', 'ollama'):
            client = get_llm_client()
            assert isinstance(client, OllamaClient)
    
    def test_get_anthropic_client(self):
        """Test getting Anthropic client from factory"""
        with patch('infrastructure.llm.client_factory.settings.llm_provider', 'anthropic'):
            with patch('infrastructure.llm.anthropic_client.settings.anthropic_api_key', 'test-key'):
                client = get_llm_client()
                assert isinstance(client, AnthropicClient)
    
    def test_openai_not_implemented(self):
        """Test that OpenAI raises NotImplementedError"""
        with patch('infrastructure.llm.client_factory.settings.llm_provider', 'openai'):
            with pytest.raises(NotImplementedError) as exc_info:
                get_llm_client()
            
            assert "OpenAI client not yet implemented" in str(exc_info.value)
    
    def test_unknown_provider(self):
        """Test that unknown provider raises ValueError"""
        with patch('infrastructure.llm.client_factory.settings.llm_provider', 'unknown'):
            with pytest.raises(ValueError) as exc_info:
                get_llm_client()
            
            assert "Unknown LLM provider" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])