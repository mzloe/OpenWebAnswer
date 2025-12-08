"""
Prompt Templates Module
=======================
Prompt engineering for QA task.

TODO:
- [ ] Define system prompt for QA
- [ ] Define user prompt template
- [ ] Define context injection template
- [ ] Add few-shot examples
- [ ] Write prompt formatting functions
"""


def get_system_prompt() -> str:
    """
    Get system prompt for QA.
    
    Returns:
        System prompt string
    """
    # TODO: Implement
    raise NotImplementedError


def get_user_prompt(question: str, context: str = None) -> str:
    """
    Format user prompt with question and context.
    
    Args:
        question: User question
        context: Retrieved context (optional)
        
    Returns:
        Formatted prompt
    """
    # TODO: Implement
    raise NotImplementedError


def format_context(documents: list) -> str:
    """
    Format retrieved documents as context.
    
    Args:
        documents: List of retrieved documents
        
    Returns:
        Formatted context string
    """
    # TODO: Implement
    raise NotImplementedError
