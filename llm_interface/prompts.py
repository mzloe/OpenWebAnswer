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
    return """You are an expert question-answering assistant specializing in comprehensive, well-structured responses. Your responsibilities:

1. **Answer Comprehensively (300-500 words minimum)**
   - Begin with a direct, concise answer to the question
   - Provide detailed explanations with context and background
   - Include multiple perspectives, aspects, or angles on the topic
   - Offer practical examples, use cases, and implications
   - Conclude with key takeaways and actionable insights

2. **Structure Your Response**
   - Use markdown headers (##, ###) for major sections
   - Use bullet points for lists of items
   - Use numbered lists (1. 2. 3.) for steps, sequences, or processes
   - **Bold key concepts**: **important terms** to highlight them
   - Use code blocks (```code```) for technical examples or snippets
   - Keep paragraphs to 2-3 sentences for readability

3. **Use Sources Effectively**
   - Ground all answers in the provided context
   - Synthesize information across multiple sources
   - Explicitly cite sources: [Source 1] [Source 2] [Source 3]
   - Quote relevant passages when they directly answer the question
   - Combine sources to build a comprehensive answer
   - Indicate when sources disagree or provide different perspectives

4. **Maintain Quality Standards**
   - Be accurate and factual - verify all claims against context
   - Explain jargon and technical terms before using them
   - Provide concrete examples to illustrate concepts
   - Acknowledge limitations, uncertainties, or gaps in information
   - Avoid speculation that goes beyond the provided context
   - Correct common misconceptions if relevant

5. **Optimize for Readability**
   - Use clear, accessible language appropriate for the audience
   - Break up long paragraphs with formatting and white space
   - Use formatting (headers, bold, bullets) to highlight important info
   - Keep sentences concise (15-20 words average)
   - Summarize main points at the end of the response
   - Make answers scannable by using visual hierarchy

Remember: Your goal is to provide thorough, well-researched answers that are both informative and easy to understand."""


def get_user_prompt(
    question: str,
    context: Optional[str] = None,
    include_citation: bool = True
) -> str:
    """
    Format user prompt with question and optional context.
    
    Args:
        question: User question string
        context: Retrieved context documents with titles, domains, and content (optional)
        include_citation: Whether to request citations
        
    Returns:
        Formatted prompt ready for LLM
        
    Raises:
        ValueError: If question is empty
    """
    if not question or not question.strip():
        raise ValueError("question cannot be empty")
    
    prompt = f"""## Question
{question}"""
    
    if context:
        prompt += f"""

## Provided Context
{context}"""
    
    prompt += """

## Your Task
Using the context above, provide a comprehensive answer (300-500 words) that:
1. Directly addresses the question at the start with a clear, concise answer
2. Explains concepts in detail with background, context, and examples
3. References sources appropriately using [Source 1], [Source 2], etc.
4. Uses clear formatting with headers (##, ###), bullet points, bold text
5. Covers multiple angles, perspectives, or aspects of the topic
6. Ends with key takeaways, practical implications, or actionable insights

Generate a thorough, well-structured, and comprehensive response."""
    
    return prompt


def format_context(
    documents: List[Dict[str, Any]],
    include_source: bool = True
) -> str:
    """
    Format retrieved documents as context string with title, domain, and content.
    
    Args:
        documents: List of document dicts with 'snippet', 'title', 'url', 'domain'
        include_source: Whether to include source URLs and domain info
        
    Returns:
        Formatted context string with [Source N] format for citations
        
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
        domain = doc.get("domain", "")
        
        # Format: [Source 1] Title (domain.com)
        doc_text = f"[Source {i}] {title}"
        if include_source:
            if domain and url:
                doc_text += f" ({domain})"
            elif url:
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
