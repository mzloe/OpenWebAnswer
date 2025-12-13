"""
Followup Questions Generator Module

Generates relevant follow-up questions based on the original question and generated answer.
Uses instruction-fine-tuned models to create contextually relevant questions that:
- Expand on the original topic
- Explore related concepts
- Clarify complex aspects
- Build on the answer provided

The generated questions help users:
1. Explore related topics
2. Deepen understanding
3. Follow natural learning paths
4. Discover related information
"""

import logging
import re
from typing import List, Optional, Tuple
from dataclasses import dataclass

from embedding.embedding_engine import EmbeddingEngine
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class GeneratedQuestion:
    """A generated follow-up question with metadata."""
    text: str
    relevance_score: float
    category: str  # 'expansion', 'clarification', 'related', 'deeper'
    source_section: str = ""  # Which part of the answer it relates to


class FollowupQuestionGenerator:
    """
    Generates follow-up questions for QA responses.
    
    Uses a rule-based approach combined with embedding similarity to create:
    - Natural language questions
    - Contextually relevant to the answer
    - Well-balanced between different question types
    - Filtered for quality and relevance
    """
    
    # Question templates for different categories
    EXPANSION_TEMPLATES = [
        "How does {concept} apply to {related_concept}?",
        "What are some examples of {concept}?",
        "Can you provide more details about {concept}?",
        "What are the main applications of {concept}?",
    ]
    
    CLARIFICATION_TEMPLATES = [
        "What exactly is meant by {term}?",
        "Can you explain the difference between {term1} and {term2}?",
        "Why is {concept} important?",
        "How does {concept} work in detail?",
    ]
    
    RELATED_TEMPLATES = [
        "What is the relationship between {topic1} and {topic2}?",
        "How does {related_topic} relate to {main_topic}?",
        "Are there any {related_concept} involved in {main_topic}?",
        "What about {alternative_concept} in this context?",
    ]
    
    DEEPER_TEMPLATES = [
        "What are the advanced concepts related to {topic}?",
        "How do experts approach {topic}?",
        "What are the cutting-edge developments in {topic}?",
        "What are the best practices for {topic}?",
    ]
    
    # Generic follow-up patterns to avoid
    GENERIC_PATTERNS = [
        r"^what is",
        r"^tell me about",
        r"^explain",
        r"^how do i",
        r"^can you help",
        r"^what do you think",
        r"^do you know about",
        r"^is there anything else",
    ]
    
    # Concepts to frequently ask about (for related questions)
    COMMON_CONCEPTS = {
        'python': ['django', 'flask', 'fastapi', 'numpy', 'pandas', 'machine learning'],
        'javascript': ['react', 'vue', 'angular', 'node.js', 'typescript', 'web development'],
        'database': ['sql', 'nosql', 'indexes', 'transactions', 'performance', 'backup'],
        'api': ['rest', 'graphql', 'authentication', 'rate limiting', 'versioning', 'caching'],
        'security': ['encryption', 'hashing', 'authentication', 'authorization', 'ssl', 'tokens'],
        'cloud': ['aws', 'gcp', 'azure', 'docker', 'kubernetes', 'deployment', 'scaling'],
    }
    
    def __init__(self, embedding_engine: Optional[EmbeddingEngine] = None, llm_engine=None):
        """
        Initialize the generator.
        
        Args:
            embedding_engine: Optional embedding engine for relevance scoring
            llm_engine: Optional LLM engine for advanced generation (not required)
        """
        self.embedding_engine = embedding_engine
        self.llm_engine = llm_engine
        self.logger = logging.getLogger(__name__)
        self.logger.info("FollowupQuestionGenerator initialized")
    
    def generate_followups(
        self,
        question: str,
        answer: str,
        sources: Optional[List[dict]] = None,
        num_questions: int = 3
    ) -> List[GeneratedQuestion]:
        """
        Generate follow-up questions based on the original question and answer.
        
        Phase 6 (COMPLETE_OPTIMIZATION_PLAN.md):
        - Extract NEW concepts from answer that aren't in question
        - Use 6 diverse question templates
        - Apply smart deduplication (<80% word overlap)
        - Filter by semantic relevance (0.3-0.95 sweet spot)
        
        Args:
            question: Original question
            answer: Generated answer
            sources: Optional list of source documents
            num_questions: Number of follow-up questions to generate (default 3)
            
        Returns:
            List of GeneratedQuestion objects
        """
        try:
            if not question or not answer:
                return []
            
            # PHASE 6.1: Extract NEW concepts from answer (not in question)
            question_concepts = self._extract_concepts(question)
            answer_concepts = self._extract_concepts(answer)
            
            # Find concepts that are NEW to the answer (not in original question)
            new_concepts = [c for c in answer_concepts if c not in question_concepts]
            
            # Get key terms from answer
            answer_terms = self._extract_key_terms(answer)
            
            logger.debug(f"Question concepts: {question_concepts[:5]}")
            logger.debug(f"New answer concepts: {new_concepts[:5]}")
            
            # Generate candidates from different sources
            candidates = []
            
            # PHASE 6.2: Use new, diverse question templates (6 types)
            # 1. Expansion questions (ask about applications/examples of new concepts)
            candidates.extend(self._generate_expansion_questions(new_concepts, answer_concepts))
            
            # 2. Deepening questions (ask about relationships between concepts)
            candidates.extend(self._generate_deepening_questions(new_concepts))
            
            # 3. Practical questions (ask about real-world use)
            candidates.extend(self._generate_practical_questions(new_concepts))
            
            # 4. Comparison questions (compare with related concepts)
            candidates.extend(self._generate_comparison_questions(new_concepts))
            
            # 5. Advanced questions (ask for deeper technical knowledge)
            candidates.extend(self._generate_advanced_questions(new_concepts))
            
            # 6. Troubleshooting questions (common problems)
            candidates.extend(self._generate_troubleshooting_questions(new_concepts))
            
            if not candidates:
                logger.warning("No follow-up question candidates generated")
                return []
            
            # PHASE 6.3: Smart deduplication (<80% word overlap)
            # PHASE 6.4: Semantic filtering (0.3-0.95 sweet spot)
            scored_questions = self._score_and_filter_followups(
                candidates=candidates,
                original_question=question,
                answer=answer
            )
            
            # Return top N
            result = scored_questions[:num_questions]
            
            logger.info(f"Generated {len(result)} high-quality follow-up questions from {len(candidates)} candidates")
            
            return result
            
        except Exception as e:
            logger.error(f"Error generating followups: {str(e)}")
            return []
    
    def _extract_concepts(self, text: str) -> List[str]:
        """
        Extract key concepts from text using simple NLP heuristics.
        
        Args:
            text: Text to extract concepts from
            
        Returns:
            List of concept strings
        """
        concepts = []
        
        try:
            # Remove common words
            stop_words = {
                'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
                'is', 'have', 'has', 'do', 'does', 'did', 'will', 'would', 'could',
                'should', 'may', 'might', 'must', 'can', 'that', 'this', 'these', 'those',
                'what', 'which', 'who', 'when', 'where', 'why', 'how'
            }
            
            # Split into words and clean
            words = re.findall(r'\b[a-zA-Z]+(?:[-_][a-zA-Z]+)?\b', text.lower())
            
            # Filter
            concepts = [
                word for word in words
                if word not in stop_words and len(word) > 3
            ]
            
            # Get unique and sort by frequency
            from collections import Counter
            concept_freq = Counter(concepts)
            concepts = [c for c, _ in concept_freq.most_common(10)]
            
        except Exception as e:
            self.logger.warning(f"Error extracting concepts: {e}")
            concepts = []
        
        return concepts
    
    def _extract_key_terms(self, text: str, num_terms: int = 5) -> List[str]:
        """
        Extract key terms (often technical) from text.
        
        Args:
            text: Text to extract from
            num_terms: Number of terms to extract
            
        Returns:
            List of key term strings
        """
        terms = []
        
        try:
            # Look for:
            # 1. Capitalized words (proper nouns, technical terms)
            # 2. Words in backticks or code formatting
            # 3. Hyphenated words
            
            # Capitalized words (but not sentence starts)
            capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
            terms.extend(capitalized)
            
            # Code-like terms (words with underscores, camelCase)
            code_terms = re.findall(r'\b[a-z]+[_][a-z_]+\b|\b[a-z]+[A-Z][a-zA-Z]*\b', text)
            terms.extend(code_terms)
            
            # Remove duplicates, keep order
            seen = set()
            unique_terms = []
            for t in terms:
                if t.lower() not in seen:
                    unique_terms.append(t)
                    seen.add(t.lower())
            
            terms = unique_terms[:num_terms]
            
        except Exception as e:
            self.logger.warning(f"Error extracting key terms: {e}")
        
        return terms
    
    def _generate_expansion_questions(self, question_concepts: List[str], answer_concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate expansion questions about related aspects."""
        questions = []
        
        try:
            # For each main concept, ask about applications, examples, etc.
            for concept in question_concepts[:2]:
                for template in self.EXPANSION_TEMPLATES:
                    try:
                        # Find a related concept from answer
                        related = answer_concepts[0] if answer_concepts else "implementation"
                        
                        # Format template
                        q_text = template.format(
                            concept=concept,
                            related_concept=related
                        )
                        
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.7,
                            category='expansion'
                        ))
                        break  # Only first template per concept
                    except (KeyError, IndexError):
                        continue
        
        except Exception as e:
            self.logger.warning(f"Error generating expansion questions: {e}")
        
        return questions
    
    def _generate_clarification_questions(self, terms: List[str]) -> List[GeneratedQuestion]:
        """Generate clarification questions about complex terms."""
        questions = []
        
        try:
            for term in terms[:2]:
                for template in self.CLARIFICATION_TEMPLATES:
                    try:
                        q_text = template.format(term=term)
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.65,
                            category='clarification'
                        ))
                        break
                    except KeyError:
                        continue
        
        except Exception as e:
            self.logger.warning(f"Error generating clarification questions: {e}")
        
        return questions
    
    def _generate_related_questions(self, question_concepts: List[str], answer_concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate questions about related topics."""
        questions = []
        
        try:
            for concept in question_concepts[:1]:
                # Find related concepts for this topic
                related_topics = self._find_related_concepts(concept)
                
                for related in related_topics[:2]:
                    template = self.RELATED_TEMPLATES[0]
                    try:
                        q_text = template.format(
                            topic1=concept,
                            topic2=related,
                            main_topic=concept,
                            related_topic=related
                        )
                        
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.6,
                            category='related'
                        ))
                    except KeyError:
                        continue
        
        except Exception as e:
            self.logger.warning(f"Error generating related questions: {e}")
        
        return questions
    
    def _generate_deeper_questions(self, concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate advanced/deeper questions."""
        questions = []
        
        try:
            for concept in concepts[:1]:
                for template in self.DEEPER_TEMPLATES:
                    try:
                        q_text = template.format(
                            topic=concept,
                            concept=concept
                        )
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.55,
                            category='deeper'
                        ))
                        break
                    except KeyError:
                        continue
        
        except Exception as e:
            self.logger.warning(f"Error generating deeper questions: {e}")
        
        return questions
    
    def _find_related_concepts(self, concept: str) -> List[str]:
        """Find conceptually related topics."""
        concept_lower = concept.lower()
        
        # Check known concept maps
        for key, related_list in self.COMMON_CONCEPTS.items():
            if key in concept_lower or concept_lower in key:
                return related_list
        
        # Default related concepts
        return ['advanced techniques', 'best practices', 'common mistakes', 'real-world examples']
    
    # PHASE 6.2: New question type methods for 6 diverse template types
    
    def _generate_deepening_questions(self, concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate deepening questions about relationships between concepts."""
        questions = []
        templates = [
            "How does {concept1} relate to {concept2}?",
            "What's the relationship between {concept1} and {concept2}?",
            "How are {concept1} and {concept2} connected?",
        ]
        
        try:
            for i, concept1 in enumerate(concepts[:2]):
                if i + 1 < len(concepts):
                    concept2 = concepts[i + 1]
                else:
                    related = self._find_related_concepts(concept1)
                    concept2 = related[0] if related else "implementation"
                
                for template in templates:
                    try:
                        q_text = template.format(concept1=concept1, concept2=concept2)
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.72,
                            category='deepening'
                        ))
                        break
                    except (KeyError, IndexError):
                        continue
        except Exception as e:
            logger.warning(f"Error generating deepening questions: {e}")
        
        return questions
    
    def _generate_practical_questions(self, concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate practical/real-world use questions."""
        questions = []
        templates = [
            "How do you use {concept} in real-world scenarios?",
            "What are the practical applications of {concept}?",
            "How would you apply {concept} in practice?",
            "What are the best practices for {concept}?",
        ]
        
        try:
            for concept in concepts[:2]:
                for template in templates:
                    try:
                        q_text = template.format(concept=concept)
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.75,
                            category='practical'
                        ))
                        break
                    except KeyError:
                        continue
        except Exception as e:
            logger.warning(f"Error generating practical questions: {e}")
        
        return questions
    
    def _generate_comparison_questions(self, concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate comparison questions."""
        questions = []
        templates = [
            "How does {concept1} compare to {concept2}?",
            "What's the key difference between {concept1} and {concept2}?",
            "When would you use {concept1} instead of {concept2}?",
        ]
        
        try:
            for i, concept1 in enumerate(concepts[:2]):
                related = self._find_related_concepts(concept1)
                concept2 = related[0] if related else "alternatives"
                
                for template in templates:
                    try:
                        q_text = template.format(concept1=concept1, concept2=concept2)
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.70,
                            category='comparison'
                        ))
                        break
                    except KeyError:
                        continue
        except Exception as e:
            logger.warning(f"Error generating comparison questions: {e}")
        
        return questions
    
    def _generate_advanced_questions(self, concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate advanced/expert-level questions."""
        questions = []
        templates = [
            "What are advanced techniques in {concept}?",
            "What do experts need to know about {concept}?",
            "What are the cutting-edge developments in {concept}?",
            "What are the performance considerations for {concept}?",
        ]
        
        try:
            for concept in concepts[:2]:
                for template in templates:
                    try:
                        q_text = template.format(concept=concept)
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.68,
                            category='advanced'
                        ))
                        break
                    except KeyError:
                        continue
        except Exception as e:
            logger.warning(f"Error generating advanced questions: {e}")
        
        return questions
    
    def _generate_troubleshooting_questions(self, concepts: List[str]) -> List[GeneratedQuestion]:
        """Generate troubleshooting/problem questions."""
        questions = []
        templates = [
            "What are common problems with {concept}?",
            "How do you troubleshoot {concept} issues?",
            "What are common pitfalls when using {concept}?",
            "How can you optimize {concept} for better performance?",
        ]
        
        try:
            for concept in concepts[:2]:
                for template in templates:
                    try:
                        q_text = template.format(concept=concept)
                        questions.append(GeneratedQuestion(
                            text=q_text,
                            relevance_score=0.69,
                            category='troubleshooting'
                        ))
                        break
                    except KeyError:
                        continue
        except Exception as e:
            logger.warning(f"Error generating troubleshooting questions: {e}")
        
        return questions
    
    def _score_followups(
        self,
        candidates: List[GeneratedQuestion],
        original_question: str,
        answer: str
    ) -> List[GeneratedQuestion]:
        """
        Score follow-up questions for quality and relevance.
        
        Uses embedding similarity if available, otherwise uses heuristics.
        """
        try:
            scored = []
            
            for candidate in candidates:
                base_score = candidate.relevance_score
                
                # Boost score based on heuristics
                # 1. Length check (not too short, not too long)
                q_len = len(candidate.text.split())
                if 5 <= q_len <= 15:
                    base_score += 0.1
                else:
                    base_score -= 0.05
                
                # 2. Question mark check
                if candidate.text.strip().endswith('?'):
                    base_score += 0.05
                
                # 3. Generic pattern check (penalize generic)
                is_generic = any(
                    re.match(pattern, candidate.text.lower())
                    for pattern in self.GENERIC_PATTERNS
                )
                if is_generic:
                    base_score -= 0.15
                
                # 4. Similarity to original (penalize duplicates)
                if self.embedding_engine:
                    try:
                        q_emb = self.embedding_engine.embed(candidate.text).embedding
                        orig_emb = self.embedding_engine.embed(original_question).embedding
                        
                        q_arr = np.array(q_emb)
                        orig_arr = np.array(orig_emb)
                        
                        similarity = np.dot(q_arr, orig_arr) / (
                            np.linalg.norm(q_arr) * np.linalg.norm(orig_arr) + 1e-8
                        )
                        
                        # Penalize if too similar to original
                        if similarity > 0.7:
                            base_score -= 0.2
                        elif similarity < 0.3:
                            base_score += 0.1
                        
                    except Exception as e:
                        logger.debug(f"Similarity scoring failed: {e}")
                
                # Final score
                candidate.relevance_score = min(1.0, max(0.0, base_score))
                scored.append(candidate)
            
            # Sort by relevance score
            scored.sort(key=lambda x: x.relevance_score, reverse=True)
            
            return scored
            
        except Exception as e:
            logger.warning(f"Error scoring followups: {e}")
            return candidates
    
    def _score_and_filter_followups(
        self,
        candidates: List[GeneratedQuestion],
        original_question: str,
        answer: str
    ) -> List[GeneratedQuestion]:
        """
        PHASE 6.3 & 6.4: Smart deduplication and semantic filtering.
        
        Rules:
        - PHASE 6.3 Dedup: <80% word overlap with original question
        - No duplicates among candidates
        - Length 20-100 characters
        - PHASE 6.4 Semantic: Relevance 0.3-0.95 sweet spot (not <0.3, not >0.95)
        
        Returns top questions by semantic relevance score.
        """
        if not candidates:
            return []
        
        try:
            filtered = []
            seen_normalized = set()
            question_words = set(original_question.lower().split())
            
            for candidate in candidates:
                q_text = candidate.text
                q_words = set(q_text.lower().split())
                
                # PHASE 6.3 Rule 1: <80% word overlap with original question
                if question_words:
                    overlap_count = len(question_words & q_words)
                    overlap_ratio = overlap_count / len(question_words) if question_words else 0
                    
                    if overlap_ratio > 0.8:
                        logger.debug(f"Skipping: too similar to original question (overlap: {overlap_ratio:.1%})")
                        continue
                
                # PHASE 6.3 Rule 2: No duplicates among candidates
                normalized = q_text.lower().strip('?').strip()
                if normalized in seen_normalized:
                    logger.debug(f"Skipping: duplicate of existing question")
                    continue
                
                # PHASE 6.3 Rule 3: Reasonable length (20-100 chars)
                if not (20 < len(q_text) < 100):
                    logger.debug(f"Skipping: length {len(q_text)} not in range 20-100")
                    continue
                
                # PHASE 6.4: Semantic filtering with sweet spot 0.3-0.95
                if self.embedding_engine:
                    try:
                        followup_emb = self.embedding_engine.embed(q_text).embedding
                        answer_emb = self.embedding_engine.embed(answer[:500]).embedding  # Score on first 500 chars
                        
                        followup_arr = np.array(followup_emb)
                        answer_arr = np.array(answer_emb)
                        
                        similarity = np.dot(followup_arr, answer_arr) / (
                            np.linalg.norm(followup_arr) * np.linalg.norm(answer_arr) + 1e-8
                        )
                        
                        # PHASE 6.4: Sweet spot: 0.3 < similarity < 0.95
                        # < 0.3: too different, not interesting
                        # > 0.95: too similar, basically same question
                        if similarity < 0.3 or similarity > 0.95:
                            logger.debug(f"Skipping: semantic relevance {similarity:.2f} outside sweet spot 0.3-0.95")
                            candidate.relevance_score = 0  # Mark for filtering
                            continue
                        
                        # Update relevance score to semantic similarity (Phase 6.4)
                        candidate.relevance_score = similarity
                    
                    except Exception as e:
                        logger.debug(f"Semantic filtering failed for '{q_text[:40]}': {e}")
                        # Fallback to default score
                        pass
                
                # Made it through all filters
                filtered.append(candidate)
                seen_normalized.add(normalized)
                logger.debug(f"Accepted: '{q_text[:50]}...' with score {candidate.relevance_score:.2f}")
            
            # PHASE 6.4: Sort by semantic relevance score (high to low)
            filtered.sort(key=lambda x: x.relevance_score, reverse=True)
            
            logger.info(f"Filtered {len(candidates)} candidates → {len(filtered)} high-quality questions")
            
            return filtered
        
        except Exception as e:
            logger.error(f"Error in score_and_filter: {e}")
            return candidates
    
    def _filter_followups(self, questions: List[GeneratedQuestion], min_score: float = 0.4) -> List[GeneratedQuestion]:
        """
        Filter and deduplicate follow-up questions.
        
        Args:
            questions: List of questions to filter
            min_score: Minimum relevance score threshold
            
        Returns:
            Filtered and deduplicated list
        """
        filtered = []
        seen_texts = set()
        
        for q in questions:
            # Skip low-scoring questions
            if q.relevance_score < min_score:
                continue
            
            # Skip duplicates (normalize text)
            normalized = q.text.lower().strip('?').strip()
            if normalized in seen_texts:
                continue
            
            # Skip very short questions
            if len(q.text.split()) < 4:
                continue
            
            filtered.append(q)
            seen_texts.add(normalized)
        
        return filtered
    
    def score_followup_relevance(
        self,
        original_question: str,
        followup_question: str,
        answer: str
    ) -> float:
        """
        Score how relevant a follow-up question is to the context.
        
        Args:
            original_question: Original user question
            followup_question: The follow-up question
            answer: The generated answer
            
        Returns:
            Relevance score 0.0-1.0
        """
        try:
            if not self.embedding_engine:
                # Fallback: simple heuristic
                return min(1.0, len(followup_question.split()) / 20.0)
            
            # Use embedding similarity
            followup_emb = self.embedding_engine.embed(followup_question).embedding
            answer_emb = self.embedding_engine.embed(answer[:500]).embedding
            
            followup_arr = np.array(followup_emb)
            answer_arr = np.array(answer_emb)
            
            similarity = np.dot(followup_arr, answer_arr) / (
                np.linalg.norm(followup_arr) * np.linalg.norm(answer_arr) + 1e-8
            )
            
            return max(0.0, min(1.0, similarity))
            
        except Exception as e:
            self.logger.warning(f"Error scoring relevance: {e}")
            return 0.5


# Convenience function
def generate_followups(
    question: str,
    answer: str,
    embedding_engine: Optional[EmbeddingEngine] = None,
    num_questions: int = 3
) -> List[str]:
    """
    Convenience function to generate follow-up questions.
    
    Args:
        question: Original question
        answer: Generated answer
        embedding_engine: Optional embedding engine for better scoring
        num_questions: Number of questions to generate
        
    Returns:
        List of follow-up question strings
    """
    generator = FollowupQuestionGenerator(embedding_engine=embedding_engine)
    generated = generator.generate_followups(
        question=question,
        answer=answer,
        num_questions=num_questions
    )
    return [q.text for q in generated]
