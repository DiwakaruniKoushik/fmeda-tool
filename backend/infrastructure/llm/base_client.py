"""
Abstract base class for LLM providers.
Handles retry logic, JSON parsing, and error handling.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import asyncio
import json
import logging
import re

logger = logging.getLogger(__name__)


class LLMClient(ABC):
    """Abstract base class for LLM providers"""
    
    def __init__(self, timeout: int = 60):
        """
        Initialize LLM client
        
        Args:
            timeout: Timeout in seconds for API calls
        """
        self.timeout = timeout
    
    @abstractmethod
    async def _call_api(self, prompt: str, **kwargs) -> str:
        """
        Provider-specific API call implementation.
        Must be implemented by each provider.
        
        Args:
            prompt: The prompt to send to the LLM
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Raw text response from the LLM
        """
        pass
    
    async def generate_json(
        self,
        prompt: str,
        max_retries: int = 2,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate JSON response with retry logic.
        
        Handles:
        - API timeouts with exponential backoff
        - JSON parsing errors with retry
        - Provider-specific errors
        
        Args:
            prompt: The prompt to send
            max_retries: Maximum number of retry attempts
            **kwargs: Additional parameters passed to _call_api
            
        Returns:
            Parsed JSON dictionary
            
        Raises:
            ProcessingError: If all retries fail
        """
        last_error = None
        
        for attempt in range(max_retries + 1):  # max_retries + initial attempt
            try:
                logger.debug(f"LLM attempt {attempt + 1}/{max_retries + 1}")
                
                # Call provider API with timeout
                response = await asyncio.wait_for(
                    self._call_api(prompt, **kwargs),
                    timeout=self.timeout
                )
                
                # Parse JSON from response
                parsed = self._parse_json_response(response)
                
                # Validate required fields exist
                self._validate_response(parsed)
                
                logger.debug(f"LLM call succeeded on attempt {attempt + 1}")
                return parsed
                
            except asyncio.TimeoutError:
                last_error = "LLM request timeout"
                logger.warning(f"Timeout on attempt {attempt + 1}/{max_retries + 1}")
                
            except json.JSONDecodeError as e:
                last_error = f"Invalid JSON: {str(e)}"
                logger.warning(
                    f"JSON parse error on attempt {attempt + 1}/{max_retries + 1}: {e}"
                )
                
            except ValueError as e:
                # Validation errors
                last_error = str(e)
                logger.warning(
                    f"Response validation error on attempt {attempt + 1}/{max_retries + 1}: {e}"
                )
                
            except Exception as e:
                last_error = str(e)
                logger.error(
                    f"Error on attempt {attempt + 1}/{max_retries + 1}: {e}",
                    exc_info=True
                )
            
            # Wait before retry (exponential backoff)
            if attempt < max_retries:
                wait_time = 2 ** attempt  # 1s, 2s, 4s, etc.
                logger.debug(f"Waiting {wait_time}s before retry...")
                await asyncio.sleep(wait_time)
        
        # All retries failed
        error_msg = f"LLM generation failed after {max_retries + 1} attempts: {last_error}"
        logger.error(error_msg)
        raise ProcessingError(error_msg)
    
    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """
        Parse JSON from LLM response, handling markdown code blocks.
        
        LLMs often wrap JSON in markdown code blocks like:
        ```json
        { "key": "value" }
        ```
        This method strips those wrappers before parsing.
    
        Args:
            response: Raw text response from LLM
            
        Returns:
            Parsed JSON dictionary
            
        Raises:
            json.JSONDecodeError: If response is not valid JSON
        """
        cleaned = response.strip()
        
        # Remove markdown code block wrappers
        # Pattern: ```json\n{...}\n``` or ```\n{...}\n```
        if cleaned.startswith("```"):
            # Remove opening ```json or ```
            cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned)
            # Remove closing ```
            cleaned = re.sub(r'\s*```$', '', cleaned)
            cleaned = cleaned.strip()
        
        # Parse JSON
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            # Log the problematic response for debugging
            logger.error(f"Failed to parse JSON. Response was:\n{response[:500]}...")
            raise

    def _validate_response(self, response: Dict[str, Any]) -> None:
        """
        Validate that response contains expected fields.
        Override in subclasses if specific validation needed.
        
        Args:
            response: Parsed JSON response
            
        Raises:
            ValueError: If required fields are missing
        """
        # Basic validation - just check it's a dict
        if not isinstance(response, dict):
            raise ValueError(f"Response must be a dictionary, got {type(response)}")


class ProcessingError(Exception):
    """Custom exception for LLM processing errors"""
    pass
