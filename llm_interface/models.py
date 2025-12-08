"""
LLM Data Models
===============
Dataclasses for LLM responses.

TODO:
- [ ] Define LLMResponse dataclass
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class LLMResponse:
    """Response from LLM."""
    
    text: str
    """Generated answer text"""
    
    model: str
    """Model used"""
    
    tokens_used: int = 0
    """Tokens used in generation"""
    
    is_streaming: bool = False
    """Whether response was streamed"""
    
    # TODO: Add more fields
