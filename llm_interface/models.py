"""
LLM Data Models
===============
Dataclasses for LLM responses and related metadata.

Provides:
- LLMResponse: Response from LLM generation
- LLMRequest: Request to LLM
- LLMMetadata: Metadata about LLM operations
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class LLMResponse:
    """Response from LLM generation."""
    
    text: str
    """Generated answer text"""
    
    model: str
    """Model used for generation"""
    
    tokens_used: int = 0
    """Number of tokens used"""
    
    tokens_prompt: int = 0
    """Tokens in prompt"""
    
    tokens_completion: int = 0
    """Tokens in completion"""
    
    is_streaming: bool = False
    """Whether response was streamed"""
    
    finish_reason: str = "stop"
    """Why generation stopped (stop, max_tokens, etc.)"""
    
    generated_at: datetime = field(default_factory=datetime.utcnow)
    """When response was generated"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """Additional metadata"""


@dataclass
class LLMRequest:
    """Request to LLM for generation."""
    
    prompt: str
    """Full prompt/instruction"""
    
    model: str
    """Model to use"""
    
    max_tokens: int = 500
    """Maximum tokens to generate"""
    
    temperature: float = 0.7
    """Temperature for sampling (0-1)"""
    
    top_p: float = 1.0
    """Top-p for nucleus sampling"""
    
    stream: bool = False
    """Whether to stream response"""
    
    system_prompt: Optional[str] = None
    """System prompt for multi-turn"""
    
    context: Optional[str] = None
    """Retrieved context for RAG"""


@dataclass
class LLMMetadata:
    """Metadata about LLM operations."""
    
    model: str
    """Model name"""
    
    status: str
    """Operation status (success/failure)"""
    
    processing_time: float = 0.0
    """Time taken in seconds"""
    
    tokens_used: int = 0
    """Total tokens consumed"""
    
    cost_estimate: float = 0.0
    """Estimated cost (if available)"""
    
    error_message: Optional[str] = None
    """Error message if failed"""
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    """When operation occurred"""
