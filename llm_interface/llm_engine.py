"""
LLM Engine Module
=================
Integration with OpenAI, Anthropic, and Ollama LLMs for answer generation.

Provides:
- LLMEngine: Base abstract class for LLM engines
- OpenAIEngine: OpenAI API integration (GPT-3.5, GPT-4)
- AnthropicEngine: Anthropic API integration (Claude)
- OllamaEngine: Local Ollama model integration
"""

import logging
import time
from abc import ABC, abstractmethod
from typing import Optional, Iterator, Dict, Any
import os

from llm_interface.models import LLMResponse, LLMRequest, LLMMetadata
from llm_interface.prompts import get_system_prompt, get_user_prompt, format_context

logger = logging.getLogger(__name__)


class LLMEngine(ABC):
    """Abstract base class for LLM engines."""
    
    def __init__(self, model_name: str):
        """
        Initialize LLM engine.
        
        Args:
            model_name: Model name or identifier
            
        Raises:
            ValueError: If model_name is empty
        """
        if not model_name or not model_name.strip():
            logger.error("model_name cannot be empty")
            raise ValueError("model_name cannot be empty")
        
        self.model_name = model_name
        logger.info(f"Initialized LLM engine with model: {model_name}")
    
    @abstractmethod
    def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> LLMResponse:
        """
        Generate answer using LLM.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context documents
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature (0-1)
            
        Returns:
            LLMResponse with generated text
        """
        pass
    
    @abstractmethod
    def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> Iterator[str]:
        """
        Stream answer generation.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens
            temperature: Sampling temperature
            
        Yields:
            Text chunks as they're generated
        """
        pass
    
    def generate_with_context(
        self,
        question: str,
        documents: list,
        max_tokens: int = 500,
        include_citations: bool = True
    ) -> LLMResponse:
        """
        Generate answer with retrieved documents as context.
        
        Args:
            question: User question
            documents: List of retrieved documents
            max_tokens: Maximum tokens
            include_citations: Whether to request citations
            
        Returns:
            LLMResponse with generated answer
        """
        if not question or not question.strip():
            logger.error("question cannot be empty")
            raise ValueError("question cannot be empty")
        
        try:
            logger.debug(f"Generating answer for: {question}")
            
            # Format context
            context = format_context(documents) if documents else None
            
            # Format prompt
            prompt = get_user_prompt(question, context, include_citation=include_citations)
            
            # Generate
            response = self.generate(prompt, context, max_tokens)
            
            logger.info(f"Generated answer using {self.model_name}")
            return response
            
        except Exception as e:
            logger.error(f"Failed to generate answer: {e}")
            raise


class OpenAIEngine(LLMEngine):
    """OpenAI API LLM engine."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-3.5-turbo",
        base_url: str = "https://api.openai.com/v1"
    ):
        """
        Initialize OpenAI engine.
        
        Args:
            api_key: OpenAI API key (or from OPENAI_API_KEY env var)
            model: Model name (gpt-3.5-turbo, gpt-4, etc.)
            base_url: API base URL
            
        Raises:
            ValueError: If API key not provided
            ImportError: If openai package not installed
        """
        super().__init__(model)
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            logger.error("OpenAI API key not provided")
            raise ValueError(
                "OpenAI API key required. Provide via api_key parameter "
                "or OPENAI_API_KEY environment variable"
            )
        
        try:
            import openai
            openai.api_key = self.api_key
            self.client = openai.OpenAI(api_key=self.api_key)
        except ImportError:
            logger.error("openai package not installed")
            raise ImportError("openai required: pip install openai")
        
        self.base_url = base_url
        logger.info(f"OpenAI engine initialized with model: {model}")
    
    def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> LLMResponse:
        """
        Generate answer using OpenAI API.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens
            temperature: Sampling temperature
            
        Returns:
            LLMResponse with generated text
        """
        if not prompt or not prompt.strip():
            logger.error("prompt cannot be empty")
            raise ValueError("prompt cannot be empty")
        
        try:
            start_time = time.time()
            logger.debug(f"Calling OpenAI API with model {self.model_name}")
            
            system_prompt = get_system_prompt()
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                stream=False
            )
            
            elapsed = time.time() - start_time
            
            # Extract response
            generated_text = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            
            logger.info(
                f"Generated response in {elapsed:.3f}s using {tokens_used} tokens"
            )
            
            return LLMResponse(
                text=generated_text,
                model=self.model_name,
                tokens_used=tokens_used,
                tokens_prompt=response.usage.prompt_tokens,
                tokens_completion=response.usage.completion_tokens,
                finish_reason=response.choices[0].finish_reason
            )
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise
    
    def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> Iterator[str]:
        """
        Stream answer generation from OpenAI.
        
        Args:
            prompt: User question
            context: Retrieved context
            max_tokens: Maximum tokens
            temperature: Sampling temperature
            
        Yields:
            Text chunks as generated
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        try:
            logger.debug(f"Streaming from OpenAI with model {self.model_name}")
            
            system_prompt = get_system_prompt()
            
            with self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                stream=True
            ) as response:
                for chunk in response:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            
            logger.debug("Streaming completed")
            
        except Exception as e:
            logger.error(f"OpenAI streaming failed: {e}")
            raise


class AnthropicEngine(LLMEngine):
    """Anthropic API LLM engine (Claude)."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-3-sonnet-20240229"
    ):
        """
        Initialize Anthropic engine.
        
        Args:
            api_key: Anthropic API key (or from ANTHROPIC_API_KEY env var)
            model: Model name (claude-3-sonnet, claude-3-opus, etc.)
            
        Raises:
            ValueError: If API key not provided
            ImportError: If anthropic package not installed
        """
        super().__init__(model)
        
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            logger.error("Anthropic API key not provided")
            raise ValueError(
                "Anthropic API key required. Provide via api_key parameter "
                "or ANTHROPIC_API_KEY environment variable"
            )
        
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=self.api_key)
        except ImportError:
            logger.error("anthropic package not installed")
            raise ImportError("anthropic required: pip install anthropic")
        
        logger.info(f"Anthropic engine initialized with model: {model}")
    
    def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> LLMResponse:
        """
        Generate answer using Anthropic API.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens
            temperature: Sampling temperature
            
        Returns:
            LLMResponse with generated text
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        try:
            start_time = time.time()
            logger.debug(f"Calling Anthropic API with model {self.model_name}")
            
            system_prompt = get_system_prompt()
            
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature
            )
            
            elapsed = time.time() - start_time
            
            # Extract response
            generated_text = response.content[0].text
            tokens_used = response.usage.input_tokens + response.usage.output_tokens
            
            logger.info(
                f"Generated response in {elapsed:.3f}s using {tokens_used} tokens"
            )
            
            return LLMResponse(
                text=generated_text,
                model=self.model_name,
                tokens_used=tokens_used,
                tokens_prompt=response.usage.input_tokens,
                tokens_completion=response.usage.output_tokens,
                finish_reason=response.stop_reason
            )
            
        except Exception as e:
            logger.error(f"Anthropic API call failed: {e}")
            raise
    
    def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> Iterator[str]:
        """
        Stream answer generation from Anthropic.
        
        Args:
            prompt: User question
            context: Retrieved context
            max_tokens: Maximum tokens
            temperature: Sampling temperature
            
        Yields:
            Text chunks as generated
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        try:
            logger.debug(f"Streaming from Anthropic with model {self.model_name}")
            
            system_prompt = get_system_prompt()
            
            with self.client.messages.stream(
                model=self.model_name,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature
            ) as stream:
                for text in stream.text_stream:
                    yield text
            
            logger.debug("Streaming completed")
            
        except Exception as e:
            logger.error(f"Anthropic streaming failed: {e}")
            raise


class OllamaEngine(LLMEngine):
    """Ollama local LLM engine."""
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama2"
    ):
        """
        Initialize Ollama engine.
        
        Args:
            base_url: Ollama API base URL
            model: Model name available in Ollama
            
        Raises:
            ImportError: If requests package not installed
        """
        super().__init__(model)
        
        try:
            import requests
            self.requests = requests
        except ImportError:
            logger.error("requests package not installed")
            raise ImportError("requests required: pip install requests")
        
        self.base_url = base_url.rstrip("/")
        logger.info(f"Ollama engine initialized with model {model} at {base_url}")
    
    def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> LLMResponse:
        """
        Generate answer using Ollama local model.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens
            temperature: Sampling temperature
            
        Returns:
            LLMResponse with generated text
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        try:
            start_time = time.time()
            logger.debug(f"Calling Ollama with model {self.model_name}")
            
            response = self.requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                },
                timeout=300
            )
            
            response.raise_for_status()
            data = response.json()
            
            elapsed = time.time() - start_time
            generated_text = data.get("response", "")
            
            logger.info(f"Generated response in {elapsed:.3f}s")
            
            return LLMResponse(
                text=generated_text,
                model=self.model_name,
                finish_reason="stop"
            )
            
        except Exception as e:
            logger.error(f"Ollama call failed: {e}")
            raise
    
    def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> Iterator[str]:
        """
        Stream answer generation from Ollama.
        
        Args:
            prompt: User question
            context: Retrieved context
            max_tokens: Maximum tokens
            temperature: Sampling temperature
            
        Yields:
            Text chunks as generated
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        try:
            logger.debug(f"Streaming from Ollama with model {self.model_name}")
            
            response = self.requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": True,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                },
                stream=True,
                timeout=300
            )
            
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    import json
                    data = json.loads(line)
                    if "response" in data:
                        yield data["response"]
            
            logger.debug("Streaming completed")
            
        except Exception as e:
            logger.error(f"Ollama streaming failed: {e}")
            raise


# Demo script
if __name__ == "__main__":
    import sys
    from llm_interface.prompts import format_context
    
    try:
        print("\n" + "="*70)
        print("LLM ENGINE DEMO")
        print("="*70)
        
        # Demo with mock data (no actual API calls)
        print("\n[Step 1] Testing prompt formatting...")
        
        documents = [
            {
                "title": "Python Guide",
                "snippet": "Python is a high-level programming language",
                "url": "https://example.com/python"
            },
            {
                "title": "JavaScript Guide",
                "snippet": "JavaScript runs in web browsers",
                "url": "https://example.com/js"
            }
        ]
        
        context = format_context(documents)
        print("✅ Context formatted successfully")
        print(f"Context:\n{context}\n")
        
        # Demonstrate prompt creation
        print("[Step 2] Creating prompts...")
        system = get_system_prompt()
        user = get_user_prompt("What is Python?", context)
        print("✅ Prompts created")
        
        # Show available engines
        print("\n[Step 3] Available LLM Engines...")
        engines = [
            "OpenAIEngine (requires OPENAI_API_KEY)",
            "AnthropicEngine (requires ANTHROPIC_API_KEY)",
            "OllamaEngine (requires local Ollama running)"
        ]
        for engine in engines:
            print(f"  • {engine}")
        
        print("\n[Step 4] LLMEngine hierarchy...")
        print("  LLMEngine (abstract base)")
        print("  ├── OpenAIEngine")
        print("  ├── AnthropicEngine")
        print("  └── OllamaEngine")
        
        print("\n[Step 5] Example usage...")
        example_code = '''
# Using OpenAI
engine = OpenAIEngine(api_key="sk-...")
response = engine.generate(
    prompt="What is Python?",
    context=retrieved_context,
    max_tokens=500
)
print(response.text)

# Streaming
for chunk in engine.stream(prompt, context):
    print(chunk, end="", flush=True)

# With context
response = engine.generate_with_context(
    question="What is Python?",
    documents=retrieved_documents
)
        '''
        print(example_code)
        
        print("\n" + "="*70)
        print("✅ LLM Engine initialization demo completed!")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
