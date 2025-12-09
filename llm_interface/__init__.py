"""
LLM Interface Module
====================
Integrates with language models for answer generation.

This module provides a unified interface for interacting with multiple LLM providers:
- OpenAI (GPT-3.5, GPT-4)
- Anthropic (Claude)
- Ollama (Local models)

Components:
- llm_engine.py: LLM API integration with provider abstraction
- prompts.py: Prompt templates and engineering functions
- models.py: Data models for LLM requests and responses

Quick Start:
    
    from llm_interface import OpenAIEngine, LLMResponse
    
    # Initialize engine
    engine = OpenAIEngine(api_key="sk-...")
    
    # Generate answer with context
    response = engine.generate_with_context(
        question="What is Python?",
        documents=[
            {"title": "...", "snippet": "...", "url": "..."},
        ]
    )
    
    print(response.text)  # Generated answer
    print(response.tokens_used)  # Token count
    
    # Stream response
    for chunk in engine.stream("What is Python?"):
        print(chunk, end="", flush=True)

Features:
- Multiple LLM provider support with unified interface
- Context injection for RAG workflows
- Streaming response support
- Prompt engineering with few-shot examples
- Token counting and cost estimation
- Comprehensive error handling and logging
- Type hints and full documentation

Supported Models:
- OpenAI: gpt-3.5-turbo, gpt-4, gpt-4-turbo
- Anthropic: claude-3-haiku, claude-3-sonnet, claude-3-opus
- Ollama: llama2, mistral, dolphin-mixtral, and more

Environment Variables:
- OPENAI_API_KEY: OpenAI API key
- ANTHROPIC_API_KEY: Anthropic API key
- OLLAMA_BASE_URL: Ollama server URL (default: http://localhost:11434)

Examples:
    
    # Using Anthropic (Claude)
    engine = AnthropicEngine(api_key="claude-key")
    response = engine.generate("What is machine learning?")
    
    # Using local Ollama
    engine = OllamaEngine(model="mistral")
    response = engine.generate("Explain quantum computing")
    
    # With streaming
    for chunk in engine.stream("Your question"):
        print(chunk, end="")
    
    # Generate with retrieved context
    response = engine.generate_with_context(
        question="What are the benefits?",
        documents=retrieved_docs,
        include_citations=True
    )
"""

from llm_interface.llm_engine import (
    LLMEngine,
    OpenAIEngine,
    AnthropicEngine,
    OllamaEngine
)
from llm_interface.models import (
    LLMResponse,
    LLMRequest,
    LLMMetadata
)
from llm_interface.prompts import (
    get_system_prompt,
    get_user_prompt,
    format_context,
    format_context_with_score,
    get_fewshot_examples
)

__all__ = [
    # Engines
    "LLMEngine",
    "OpenAIEngine",
    "AnthropicEngine",
    "OllamaEngine",
    # Models
    "LLMResponse",
    "LLMRequest",
    "LLMMetadata",
    # Prompt functions
    "get_system_prompt",
    "get_user_prompt",
    "format_context",
    "format_context_with_score",
    "get_fewshot_examples"
]

__version__ = "1.0.0"
__author__ = "OpenWebAnswer Team"
