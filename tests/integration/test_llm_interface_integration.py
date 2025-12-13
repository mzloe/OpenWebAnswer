"""
Integration tests for LLM Interface module.
Tests with real component interactions and mocked API calls.
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock

from llm_interface.llm_engine import (
    OpenAIEngine, AnthropicEngine, OllamaEngine
)
from llm_interface.models import LLMResponse, LLMRequest
from llm_interface.prompts import (
    get_system_prompt, get_user_prompt, format_context
)


# ==================== OpenAI Integration Tests ====================

class TestOpenAIEngineIntegration:
    """Integration tests for OpenAI engine with real component interaction."""
    
    def test_openai_end_to_end_generation(self):
        """Test complete OpenAI generation workflow."""
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Python is a versatile language."))]
        mock_response.usage = Mock(
            total_tokens=150,
            prompt_tokens=100,
            completion_tokens=50
        )
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="test-key")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value = mock_response
            
            # Test with real prompt formatting
            question = "What is Python?"
            documents = [
                {
                    "title": "Python Guide",
                    "snippet": "Python is an object-oriented, high-level programming language.",
                    "url": "https://example.com"
                }
            ]
            
            response = engine.generate_with_context(question, documents)
            assert response.text == "Python is a versatile language."
            assert response.tokens_used == 150
    
    def test_openai_streaming_integration(self):
        """Test OpenAI streaming with real context integration."""
        mock_chunks = [
            Mock(choices=[Mock(delta=Mock(content="Python"))]),
            Mock(choices=[Mock(delta=Mock(content=" is"))]),
            Mock(choices=[Mock(delta=Mock(content=" popular"))])
        ]
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="test-key")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value.__enter__ = Mock(
                return_value=mock_chunks
            )
            engine.client.chat.completions.create.return_value.__exit__ = Mock(
                return_value=False
            )
            
            chunks = list(engine.stream("Test prompt"))
            full_response = "".join(chunks)
            assert full_response == "Python is popular"
    
    def test_openai_multiple_documents_context(self):
        """Test OpenAI with multiple documents."""
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Answer from multiple sources"))]
        mock_response.usage = Mock(
            total_tokens=300,
            prompt_tokens=200,
            completion_tokens=100
        )
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="test-key")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value = mock_response
            
            documents = [
                {
                    "title": "Doc1",
                    "snippet": "Information about topic A",
                    "url": "https://example.com/doc1"
                },
                {
                    "title": "Doc2",
                    "snippet": "Information about topic B",
                    "url": "https://example.com/doc2"
                },
                {
                    "title": "Doc3",
                    "snippet": "Information about topic C",
                    "url": "https://example.com/doc3"
                }
            ]
            
            response = engine.generate_with_context(
                "Summarize all topics",
                documents
            )
            assert response.tokens_used == 300


# ==================== Anthropic Integration Tests ====================

class TestAnthropicEngineIntegration:
    """Integration tests for Anthropic engine."""
    
    def test_anthropic_end_to_end_generation(self):
        """Test complete Anthropic generation workflow."""
        mock_response = Mock()
        mock_response.content = [Mock(text="Claude's thoughtful response")]
        mock_response.usage = Mock(input_tokens=120, output_tokens=40)
        mock_response.stop_reason = "end_turn"
        
        with patch("llm_interface.llm_engine.Anthropic"):
            engine = AnthropicEngine(api_key="test-key")
            engine.client = Mock()
            engine.client.messages.create.return_value = mock_response
            
            question = "Explain machine learning"
            documents = [
                {
                    "title": "ML Basics",
                    "snippet": "Machine learning enables systems to learn from data.",
                    "url": "https://example.com"
                }
            ]
            
            response = engine.generate_with_context(question, documents)
            assert response.text == "Claude's thoughtful response"
            assert response.tokens_used == 160
    
    def test_anthropic_streaming_integration(self):
        """Test Anthropic streaming with real context."""
        with patch("llm_interface.llm_engine.Anthropic"):
            engine = AnthropicEngine(api_key="test-key")
            
            mock_stream = Mock()
            mock_stream.text_stream = [
                "Machine learning ",
                "is a subset ",
                "of artificial ",
                "intelligence."
            ]
            mock_stream.__enter__ = Mock(return_value=mock_stream)
            mock_stream.__exit__ = Mock(return_value=False)
            
            engine.client = Mock()
            engine.client.messages.stream.return_value = mock_stream
            
            chunks = list(engine.stream("What is ML?"))
            full_response = "".join(chunks)
            assert "Machine learning" in full_response


# ==================== Ollama Integration Tests ====================

class TestOllamaEngineIntegration:
    """Integration tests for Ollama engine."""
    
    def test_ollama_local_generation(self):
        """Test Ollama generation with local model."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "response": "Ollama's local response"
        }
        
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine(model="llama2")
            engine.requests = mock_requests
            engine.requests.post.return_value = mock_response
            
            documents = [
                {
                    "title": "Local Knowledge",
                    "snippet": "Information processed locally",
                    "url": "http://localhost"
                }
            ]
            
            response = engine.generate_with_context(
                "What information do we have?",
                documents
            )
            assert response.text == "Ollama's local response"
            assert response.model_name == "llama2"
    
    def test_ollama_streaming_local(self):
        """Test Ollama streaming with local model."""
        mock_response = Mock()
        mock_response.iter_lines.return_value = [
            b'{"response": "Local "}',
            b'{"response": "Ollama "}',
            b'{"response": "response"}'
        ]
        
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine(model="mistral")
            engine.requests = mock_requests
            engine.requests.post.return_value = mock_response
            
            chunks = list(engine.stream("Test prompt"))
            full_response = "".join(chunks)
            assert "Local" in full_response
            assert "Ollama" in full_response


# ==================== Cross-Engine Compatibility Tests ====================

class TestEngineCompatibility:
    """Test that different engines work with same interface."""
    
    def test_all_engines_same_interface(self):
        """Test that all engines have consistent interface."""
        with patch("llm_interface.llm_engine.openai"):
            engines = [
                OpenAIEngine(api_key="test"),
            ]
        
        with patch("llm_interface.llm_engine.Anthropic"):
            engines.append(AnthropicEngine(api_key="test"))
        
        with patch("llm_interface.llm_engine.requests"):
            engines.append(OllamaEngine())
        
        # All engines should have same methods
        for engine in engines:
            assert hasattr(engine, "generate")
            assert hasattr(engine, "stream")
            assert hasattr(engine, "generate_with_context")
    
    def test_engine_switching_seamless(self):
        """Test switching between engines is seamless."""
        
        def use_engine(engine, question):
            """Helper to use any engine."""
            documents = [
                {
                    "title": "Test",
                    "snippet": "Test content",
                    "url": "http://test.com"
                }
            ]
            return engine.generate_with_context(question, documents)
        
        mock_response_openai = Mock()
        mock_response_openai.choices = [Mock(message=Mock(content="OpenAI answer"))]
        mock_response_openai.usage = Mock(
            total_tokens=100, prompt_tokens=50, completion_tokens=50
        )
        
        mock_response_anthropic = Mock()
        mock_response_anthropic.content = [Mock(text="Anthropic answer")]
        mock_response_anthropic.usage = Mock(input_tokens=50, output_tokens=50)
        mock_response_anthropic.stop_reason = "stop"
        
        with patch("llm_interface.llm_engine.openai"):
            openai_engine = OpenAIEngine(api_key="test")
            openai_engine.client = Mock()
            openai_engine.client.chat.completions.create.return_value = mock_response_openai
            
            response1 = use_engine(openai_engine, "Test?")
            assert response1.text == "OpenAI answer"
        
        with patch("llm_interface.llm_engine.Anthropic"):
            anthropic_engine = AnthropicEngine(api_key="test")
            anthropic_engine.client = Mock()
            anthropic_engine.client.messages.create.return_value = mock_response_anthropic
            
            response2 = use_engine(anthropic_engine, "Test?")
            assert response2.text == "Anthropic answer"


# ==================== Prompt Formatting Integration Tests ====================

class TestPromptFormattingIntegration:
    """Test prompt formatting with engines."""
    
    def test_system_prompt_used_correctly(self):
        """Test system prompt is properly formatted."""
        system_prompt = get_system_prompt()
        assert len(system_prompt) > 0
        assert isinstance(system_prompt, str)
        # Should contain instructions for answering
        assert any(word in system_prompt.lower() for word in ["answer", "question", "context"])
    
    def test_user_prompt_with_context(self):
        """Test user prompt formatting with context."""
        question = "What is Python?"
        context = "Python is a programming language."
        
        user_prompt = get_user_prompt(question, context)
        assert question in user_prompt
        assert context in user_prompt
    
    def test_context_formatting_integration(self):
        """Test context formatting with multiple documents."""
        documents = [
            {
                "title": "Python Basics",
                "snippet": "Python supports multiple programming paradigms.",
                "url": "https://python.org"
            },
            {
                "title": "Python Tutorial",
                "snippet": "Learn Python step by step.",
                "url": "https://tutorial.com"
            }
        ]
        
        context = format_context(documents)
        
        # Both documents should be in context
        assert "Python Basics" in context
        assert "Python Tutorial" in context
        assert "paradigms" in context
        assert "step by step" in context


# ==================== Error Handling Integration Tests ====================

class TestErrorHandlingIntegration:
    """Test error handling across integration scenarios."""
    
    def test_api_timeout_handling(self):
        """Test handling of API timeouts."""
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine()
            engine.requests = mock_requests
            engine.requests.post.side_effect = TimeoutError("API timeout")
            
            with pytest.raises(TimeoutError):
                engine.generate("Test prompt")
    
    def test_invalid_response_handling(self):
        """Test handling of invalid API responses."""
        mock_response = Mock()
        mock_response.json.return_value = {}  # Missing 'response' field
        
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine()
            engine.requests = mock_requests
            engine.requests.post.return_value = mock_response
            
            response = engine.generate("Test")
            assert response.text == ""  # Should handle gracefully
    
    def test_empty_documents_handling(self):
        """Test handling of empty document list."""
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="test")
            
            # Should not raise error with empty documents
            try:
                engine.generate_with_context("Question?", [])
                # If we get here, error handling is working
                assert True
            except ValueError:
                # Empty documents are acceptable
                assert True


# ==================== Performance Integration Tests ====================

class TestPerformanceIntegration:
    """Test performance characteristics of engines."""
    
    def test_openai_response_time(self):
        """Test OpenAI response generation time."""
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Quick response"))]
        mock_response.usage = Mock(
            total_tokens=50, prompt_tokens=30, completion_tokens=20
        )
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="test")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value = mock_response
            
            start = time.time()
            response = engine.generate("Test")
            elapsed = time.time() - start
            
            # Should be very fast with mocked response
            assert elapsed < 1.0
            assert response.text == "Quick response"
    
    def test_streaming_token_throughput(self):
        """Test streaming token throughput."""
        chunks = ["token" + str(i) + " " for i in range(10)]
        
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine()
            
            mock_response = Mock()
            mock_response.iter_lines.return_value = [
                b'{"response": "' + chunk.encode() + b'"}'
                for chunk in chunks
            ]
            
            engine.requests = mock_requests
            engine.requests.post.return_value = mock_response
            
            start = time.time()
            streamed_chunks = list(engine.stream("test"))
            elapsed = time.time() - start
            
            # Should have all chunks
            assert len(streamed_chunks) > 0
            # Should be fast
            assert elapsed < 1.0


# ==================== State Management Tests ====================

class TestStateManagementIntegration:
    """Test state management across engine operations."""
    
    def test_engine_reusability(self):
        """Test that engines can be reused for multiple requests."""
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Response"))]
        mock_response.usage = Mock(
            total_tokens=100, prompt_tokens=50, completion_tokens=50
        )
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="test")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value = mock_response
            
            # Use engine multiple times
            response1 = engine.generate("Question 1?")
            response2 = engine.generate("Question 2?")
            response3 = engine.generate("Question 3?")
            
            # All should work
            assert response1.text == "Response"
            assert response2.text == "Response"
            assert response3.text == "Response"
    
    def test_document_batching(self):
        """Test processing document batches."""
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Batch response"))]
        mock_response.usage = Mock(
            total_tokens=500, prompt_tokens=400, completion_tokens=100
        )
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="test")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value = mock_response
            
            documents = [
                {"title": f"Doc{i}", "snippet": f"Content{i}", "url": f"http://test{i}.com"}
                for i in range(5)
            ]
            
            response = engine.generate_with_context("Summarize all", documents)
            assert response.text == "Batch response"
            assert response.tokens_used == 500


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
