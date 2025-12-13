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
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> LLMResponse:
        """
        Generate answer using LLM.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context documents
            max_tokens: Maximum tokens in response (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency, 0-1 range)
            
        Returns:
            LLMResponse with generated text
        """
        pass
    
    @abstractmethod
    def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> Iterator[str]:
        """
        Stream answer generation.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency, 0-1 range)
            
        Yields:
            Text chunks as they're generated
        """
        pass
    
    def generate_with_context(
        self,
        question: str,
        documents: list,
        max_tokens: int = 1500,
        include_citations: bool = True
    ) -> LLMResponse:
        """
        Generate answer with retrieved documents as context.
        
        Args:
            question: User question
            documents: List of retrieved documents
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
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
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> LLMResponse:
        """
        Generate answer using OpenAI API.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency)
            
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
                top_p=0.95,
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
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> Iterator[str]:
        """
        Stream answer generation from OpenAI.
        
        Args:
            prompt: User question
            context: Retrieved context
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency)
            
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
                top_p=0.95,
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
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> LLMResponse:
        """
        Generate answer using Anthropic API.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency)
            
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
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> Iterator[str]:
        """
        Stream answer generation from Anthropic.
        
        Args:
            prompt: User question
            context: Retrieved context
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency)
            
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
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> LLMResponse:
        """
        Generate answer using Ollama local model.
        
        Args:
            prompt: User question/prompt
            context: Retrieved context
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency)
            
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
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> Iterator[str]:
        """
        Stream answer generation from Ollama.
        
        Args:
            prompt: User question
            context: Retrieved context
            max_tokens: Maximum tokens (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency)
            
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


class HuggingFaceEngine(LLMEngine):
    """Hugging Face LLM engine using transformers library."""
    
    def __init__(self, model: str = "google/flan-t5-base", use_gpu: bool = False):
        """Initialize Hugging Face engine."""
        try:
            from transformers import pipeline
        except ImportError:
            raise ImportError("transformers not installed. Install with: pip install transformers torch")
        
        self.model = model
        self.use_gpu = use_gpu
        import torch
        self.device = 0 if (use_gpu and torch.cuda.is_available()) else -1
        
        logger.info(f"Initializing Hugging Face engine with model: {model}")
        
        # Load QA pipeline for fallback (extractive answers)
        try:
            self.qa_pipeline = pipeline(
                "question-answering",
                model="deepset/roberta-base-squad2",
                device=self.device
            )
            logger.info(f"[OK] Hugging Face QA pipeline loaded: deepset/roberta-base-squad2")
        except Exception as e:
            logger.warning(f"Failed to load QA pipeline: {e}")
            self.qa_pipeline = None
        
        # Load text generation pipeline as PRIMARY for comprehensive answers
        # T5 models use "text2text-generation", GPT models use "text-generation"
        try:
            task = "text2text-generation" if "t5" in model.lower() else "text-generation"
            self.text_pipeline = pipeline(
                task,
                model=model,
                device=self.device
            )
            logger.info(f"[OK] Hugging Face {task} pipeline loaded: {model}")
        except Exception as e:
            logger.error(f"Failed to load text generation pipeline: {e}")
            self.text_pipeline = None
        
        # Ensure at least one pipeline loaded
        if not self.qa_pipeline and not self.text_pipeline:
            raise RuntimeError(f"Failed to load any LLM pipeline (QA or text generation)")
    
    def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> LLMResponse:
        """Generate comprehensive response using detailed system and user prompts per COMPLETE_OPTIMIZATION_PLAN.md Phase 5.1-5.2.
        
        Args:
            prompt: User question/prompt string
            context: Retrieved context documents as formatted string (from format_context())
            max_tokens: Maximum tokens to generate (1500 for comprehensive 300-500 word answers)
            temperature: Sampling temperature (0.3 for consistency, 0.0-1.0 range)
            
        Returns:
            LLMResponse with generated text using HuggingFace model
            
        Implementation:
            - Uses detailed system prompt emphasizing comprehensive, well-structured responses
            - Uses detailed user prompt with Question/Context/Task sections
            - Formats context with [Source N] citations for traceability
            - Targets 300-500 word comprehensive answers with proper structure
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        start_time = time.time()
        try:
            response_text = ""
            
            # Extract question from prompt
            question = prompt
            if "Question:" in prompt:
                question = prompt.split("Question:", 1)[1].strip()
                if "\n" in question:
                    question = question.split("\n")[0].strip()
            
            logger.debug(f"Generating answer for: {question[:60]}...")
            logger.debug(f"Context available: {len(context) if context else 0} chars")
            logger.debug(f"max_tokens={max_tokens}, temperature={temperature}")
            
            # ✅ Phase 5.1: Build comprehensive prompts using get_system_prompt() and get_user_prompt()
            system_prompt = get_system_prompt()  # Detailed 5-section system prompt
            user_prompt = get_user_prompt(question, context if context else None)  # Detailed user prompt with Question/Context/Task
            
            logger.info(f"Using detailed system and user prompts (Phase 5.1)")
            logger.debug(f"System prompt length: {len(system_prompt)} chars")
            logger.debug(f"User prompt length: {len(user_prompt)} chars")
            
            # PRIMARY: Use text generation for comprehensive, detailed answers
            if self.text_pipeline and user_prompt:
                try:
                    logger.info("Using TEXT GENERATION with detailed prompts for comprehensive answer")
                    
                    # T5 models (like flan-t5) have larger context windows (512 tokens by default)
                    # GPT-2 has 1024 max position embeddings
                    is_t5_model = "t5" in self.model.lower()
                    
                    if is_t5_model:
                        # T5 can handle more context (up to 512 tokens)
                        max_context_chars = 2500
                        # ✅ Phase 5.2: Use max_tokens parameter (default 1500 for 300-500 word answers)
                        max_new_tokens = min(max_tokens, 1500)
                    else:
                        # GPT-2 is smaller, be conservative
                        max_context_chars = 1800
                        max_new_tokens = min(max_tokens, 512)  # GPT-2 has smaller window
                    
                    # Combine system prompt with user prompt for T5
                    if is_t5_model:
                        # T5 works best with clear instructions
                        full_prompt = f"System Instructions:\n{system_prompt}\n\n{user_prompt}"
                    else:
                        # GPT-2: just user prompt (system prompt not needed)
                        full_prompt = user_prompt
                    
                    if len(full_prompt) > max_context_chars + 1000:
                        full_prompt = full_prompt[:max_context_chars + 1000]
                        logger.debug(f"Truncated prompt to {max_context_chars + 1000} chars")
                    
                    logger.debug(f"Full prompt length ≈ {len(full_prompt.split())} words, model: {self.model}")
                    
                    # Call pipeline with appropriate parameters
                    if is_t5_model:
                        # T5: Use max_new_tokens NOT max_length
                        outputs = self.text_pipeline(
                            full_prompt,
                            max_new_tokens=max_new_tokens,
                            do_sample=True,
                            temperature=temperature,  # ✅ Phase 5.2: Use provided temperature (0.3 by default)
                            top_p=0.95  # ✅ Phase 5.2: Added top_p for quality sampling
                        )
                    else:
                        # GPT-2: text-generation with sampling params
                        outputs = self.text_pipeline(
                            full_prompt,
                            max_new_tokens=max_new_tokens,
                            temperature=temperature,  # ✅ Phase 5.2: Use provided temperature
                            do_sample=True,
                            top_p=0.95,  # ✅ Phase 5.2: Added top_p
                            repetition_penalty=1.2,
                            truncation=True
                        )
                    
                    response_text = outputs[0]["generated_text"].strip()
                    
                    # Extract generated text after the prompt
                    if is_t5_model:
                        # T5 returns full text including prompt
                        # Try to extract after "## Your Task" section
                        if "Generate a thorough" in response_text:
                            response_text = response_text.split("Generate a thorough")[-1].strip()
                        # Fallback: extract after last "Answer:" marker
                        elif "Answer:" in response_text:
                            response_text = response_text.split("Answer:")[-1].strip()
                        logger.debug(f"T5 extracted output (first 100 chars): {response_text[:100]}...")
                    else:
                        # GPT-2 might include prompt
                        if "Generate a thorough" in response_text:
                            response_text = response_text.split("Generate a thorough")[-1].strip()
                        logger.debug(f"GPT-2 extracted output (first 100 chars): {response_text[:100]}...")
                    
                    # Ensure answer is meaningful
                    if not response_text or len(response_text) < 20:
                        logger.warning(f"Generated answer too short ({len(response_text)} chars): '{response_text}'")
                        response_text = ""
                    
                    logger.info(f"[OK] Text generation returned ({len(response_text)} chars) with {len(response_text.split())} words")
                    
                except Exception as e:
                    logger.error(f"Text generation failed: {type(e).__name__}: {str(e)}")
                    import traceback
                    logger.error(f"Traceback: {traceback.format_exc()}")
                    response_text = ""
            else:
                logger.warning(f"text_pipeline not available or no user prompt")
            
            # SECONDARY: If text generation didn't work, use QA as fallback (but it will be short)
            if (not response_text or len(response_text) < 20) and self.qa_pipeline and context:
                try:
                    logger.warning("Text generation failed or returned short answer, using QA pipeline as fallback")
                    result = self.qa_pipeline(question=question, context=context)
                    qa_answer = result.get("answer", "").strip()
                    
                    if qa_answer and len(qa_answer) > 20:
                        response_text = qa_answer
                        logger.info(f"QA fallback returned ({len(response_text)} chars): {response_text[:100]}...")
                    else:
                        logger.warning(f"QA fallback also returned too-short answer")
                        
                except Exception as e:
                    logger.debug(f"QA pipeline also failed: {e}")
            
            # FINAL FALLBACK: Only if all methods failed
            if not response_text or len(response_text) < 20:
                logger.error(f"All answer generation methods failed or returned short answers")
                response_text = f"I was unable to generate a comprehensive answer to your question about '{question}' at this time. The search results were retrieved but the language model could not form a complete response. Please try rephrasing your question or search for related topics."
            
            response_text = response_text.strip()
            elapsed_time = time.time() - start_time
            logger.info(f"Generated comprehensive answer in {elapsed_time:.2f}s ({len(response_text)} chars, {len(response_text.split())} words)")
            logger.debug(f"Full answer: {response_text[:200]}...")
            
            return LLMResponse(
                text=response_text,
                model=self.model,
                tokens_used=len(response_text.split()),
                tokens_prompt=len(user_prompt.split()),
                tokens_completion=len(response_text.split()),
                finish_reason="stop"
            )
        except Exception as e:
            logger.error(f"Hugging Face generation failed: {e}")
            return LLMResponse(
                text=f"I could not generate a response at this time. Please try again.",
                model=self.model,
                tokens_used=0,
                tokens_prompt=len(prompt.split()),
                tokens_completion=0,
                finish_reason="error"
            )
    
    def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 1500,
        temperature: float = 0.3
    ) -> Iterator[str]:
        """Stream response from Hugging Face model using detailed prompts (Phase 5.1-5.2).
        
        Args:
            prompt: User question/prompt
            context: Retrieved context documents
            max_tokens: Maximum tokens to generate (1500 for comprehensive answers)
            temperature: Sampling temperature (0.3 for consistency)
            
        Yields:
            Text chunks as they're generated
        """
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        try:
            response = self.generate(prompt, context, max_tokens, temperature)
            for word in response.text.split():
                yield word + " "
                time.sleep(0.01)
        except Exception as e:
            logger.error(f"Hugging Face streaming failed: {e}")
            raise


class MockLLMEngine(LLMEngine):
    """Mock LLM engine for testing without API costs."""
    
    def __init__(self, model: str = "mock"):
        self.model_name = model
        logger.info(f"MockLLMEngine initialized with model: {model}")
    
    def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> LLMResponse:
        """Generate mock response."""
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        response_text = f"Mock response to: {prompt[:50]}..."
        
        return LLMResponse(
            text=response_text,
            model=self.model_name,
            tokens_used=len(response_text.split()),
            tokens_prompt=len(prompt.split()),
            tokens_completion=len(response_text.split()),
            finish_reason="mock"
        )
    
    def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> Iterator[str]:
        """Stream mock responses."""
        if not prompt or not prompt.strip():
            raise ValueError("prompt cannot be empty")
        
        response = self.generate(prompt, context, max_tokens, temperature)
        for word in response.text.split():
            yield word + " "
            time.sleep(0.05)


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
    max_tokens=1500  # Comprehensive 300-500 word answers
)
print(response.text)

# Streaming
for chunk in engine.stream(prompt, context, max_tokens=1500):
    print(chunk, end="", flush=True)

# With context
response = engine.generate_with_context(
    question="What is Python?",
    documents=retrieved_documents,
    max_tokens=1500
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
