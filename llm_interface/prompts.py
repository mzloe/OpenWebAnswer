"""
Prompt Templates Module
=======================
Prompt engineering for question-answering tasks.

Provides:
- System prompt for QA task
- User prompt templates with context
- Context formatting utilities
- Few-shot examples
"""

from typing import List, Optional, Dict, Any


def get_system_prompt() -> str:
    """
    Get system prompt for QA task.
    
    Returns:
        System prompt string instructing LLM to act as QA assistant
    """
    return """You are a helpful question-answering assistant. Your role is to:
1. Answer user questions accurately and concisely
2. Use the provided context to ground your answers
3. Cite sources when referencing specific information
4. If the answer is not in the context, say so clearly
5. Provide comprehensive but readable responses
6. Structure complex answers with bullet points or numbered lists when appropriate"""


def get_user_prompt(
    question: str,
    context: Optional[str] = None,
    include_citation: bool = True
) -> str:
    """
    Format user prompt with question and optional context.
    
    Args:
        question: User question string
        context: Retrieved context documents (optional)
        include_citation: Whether to request citations
        
    Returns:
        Formatted prompt ready for LLM
        
    Raises:
        ValueError: If question is empty
    """
    if not question or not question.strip():
        raise ValueError("question cannot be empty")
    
    prompt = f"Question: {question}\n"
    
    if context:
        prompt += f"\nContext:\n{context}\n"
    
    if include_citation:
        prompt += "\nPlease provide citations for any information from the context."
    
    return prompt


def format_context(
    documents: List[Dict[str, Any]],
    include_source: bool = True
) -> str:
    """
    Format retrieved documents as context string.
    
    Args:
        documents: List of document dicts with 'snippet', 'title', 'url'
        include_source: Whether to include source URLs
        
    Returns:
        Formatted context string
        
    Raises:
        ValueError: If documents list is empty
    """
    if not documents:
        raise ValueError("documents list cannot be empty")
    
    if not isinstance(documents, list):
        raise ValueError("documents must be a list")
    
    context_parts = []
    
    for i, doc in enumerate(documents, 1):
        title = doc.get("title", "Untitled")
        snippet = doc.get("snippet", doc.get("text", ""))
        url = doc.get("url", "")
        
        # Format document
        doc_text = f"[{i}] {title}"
        if include_source and url:
            doc_text += f" ({url})"
        doc_text += f"\n{snippet}"
        
        context_parts.append(doc_text)
    
    return "\n\n".join(context_parts)


def format_context_with_score(
    documents: List[Dict[str, Any]],
    include_score: bool = True
) -> str:
    """
    Format context with relevance scores.
    
    Args:
        documents: List of document dicts with 'score', 'snippet', etc.
        include_score: Whether to include relevance scores
        
    Returns:
        Formatted context with scores
    """
    if not documents:
        return ""
    
    context_parts = []
    
    for i, doc in enumerate(documents, 1):
        title = doc.get("title", "Untitled")
        snippet = doc.get("snippet", "")
        score = doc.get("score", 0.0)
        
        doc_text = f"[{i}] {title}"
        if include_score:
            doc_text += f" (Relevance: {score:.2%})"
        doc_text += f"\n{snippet}"
        
        context_parts.append(doc_text)
    
    return "\n\n".join(context_parts)


def get_fewshot_examples() -> str:
    """
    Get few-shot examples for prompt engineering.
    
    Returns:
        Few-shot examples demonstrating expected output format
    """
    return """Example 1:
Question: What is Python?
Context: Python is a high-level programming language known for its simplicity.

Answer: Python is a high-level programming language designed for code readability and simplicity. 
It's widely used in web development, data science, and automation due to its extensive libraries and 
easy-to-learn syntax.

Example 2:
Question: How does caching improve performance?
Context: Caching stores frequently accessed data in memory, reducing database queries.

Answer: Caching improves performance by storing frequently accessed data in memory (such as RAM) 
rather than retrieving it from slower storage like databases or disk. This reduces latency and 
database load, resulting in faster response times and better overall system performance."""
