"""
Unit tests for LLM Interface module.
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from llm_interface.llm_engine import (
    LLMEngine, OpenAIEngine, AnthropicEngine, OllamaEngine
)
from llm_interface.models import LLMResponse, LLMRequest, LLMMetadata
from llm_interface.prompts import (
    get_system_prompt, get_user_prompt, format_context,
    format_context_with_score, get_fewshot_examples
)


# ==================== LLMEngine Base Class Tests ====================

class TestLLMEngineInitialization:
    """Test LLMEngine base class initialization."""
    
    def test_cannot_instantiate_abstract_class(self):
        """Test that LLMEngine cannot be instantiated directly."""
        with pytest.raises(TypeError):
            LLMEngine("test-model")
    
    def test_subclass_must_implement_generate(self):
        """Test that subclass must implement generate."""
        class IncompleteLLMEngine(LLMEngine):
            def stream(self, *args, **kwargs):
                return iter([])
        
        with pytest.raises(TypeError):
            IncompleteLLMEngine("test")
    
    def test_subclass_must_implement_stream(self):
        """Test that subclass must implement stream."""
        class IncompleteLLMEngine(LLMEngine):
            def generate(self, *args, **kwargs):
                return LLMResponse(text="test")
        
        with pytest.raises(TypeError):
            IncompleteLLMEngine("test")


class TestLLMEngineGenerateWithContext:
    """Test generate_with_context method."""
    
    def test_generate_with_context_valid(self):
        """Test generate_with_context with valid inputs."""
        class MockEngine(LLMEngine):
            def generate(self, *args, **kwargs):
                return LLMResponse(text="Answer based on context")
            def stream(self, *args, **kwargs):
                return iter(["Answer"])
        
        engine = MockEngine("mock-model")
        docs = [
            {"title": "Doc1", "snippet": "Content 1", "url": "http://test.com"},
            {"title": "Doc2", "snippet": "Content 2", "url": "http://test.com"}
        ]
        
        response = engine.generate_with_context("What is this?", docs)
        assert isinstance(response, LLMResponse)
        assert response.text == "Answer based on context"
    
    def test_generate_with_context_empty_question(self):
        """Test generate_with_context with empty question."""
        class MockEngine(LLMEngine):
            def generate(self, *args, **kwargs):
                return LLMResponse(text="")
            def stream(self, *args, **kwargs):
                return iter([])
        
        engine = MockEngine("mock")
        with pytest.raises(ValueError):
            engine.generate_with_context("", [])
    
    def test_generate_with_context_no_documents(self):
        """Test generate_with_context with no documents."""
        class MockEngine(LLMEngine):
            def generate(self, *args, **kwargs):
                return LLMResponse(text="Answer without context")
            def stream(self, *args, **kwargs):
                return iter([])
        
        engine = MockEngine("mock")
        response = engine.generate_with_context("Question?", [])
        assert response.text == "Answer without context"


# ==================== OpenAIEngine Tests ====================

class TestOpenAIEngineInitialization:
    """Test OpenAIEngine initialization."""
    
    def test_openai_init_with_api_key(self):
        """Test OpenAI initialization with provided API key."""
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="sk-test123")
            assert engine.model_name == "gpt-3.5-turbo"
            assert engine.api_key == "sk-test123"
    
    def test_openai_init_missing_api_key(self):
        """Test OpenAI initialization fails without API key."""
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(ValueError, match="API key required"):
                OpenAIEngine(api_key=None)
    
    def test_openai_init_from_env_var(self):
        """Test OpenAI initialization from environment variable."""
        with patch("os.getenv", return_value="sk-env-key"):
            with patch("llm_interface.llm_engine.openai"):
                engine = OpenAIEngine()
                assert engine.api_key == "sk-env-key"
    
    def test_openai_init_custom_model(self):
        """Test OpenAI initialization with custom model."""
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="sk-test", model="gpt-4")
            assert engine.model_name == "gpt-4"
    
    def test_openai_import_error(self):
        """Test OpenAI initialization with missing package."""
        with patch("llm_interface.llm_engine.openai", side_effect=ImportError):
            with pytest.raises(ImportError, match="openai required"):
                OpenAIEngine(api_key="sk-test")


class TestOpenAIEngineGenerate:
    """Test OpenAI generate method."""
    
    def test_openai_generate_success(self):
        """Test successful OpenAI generation."""
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Generated answer"))]
        mock_response.usage = Mock(
            total_tokens=100,
            prompt_tokens=50,
            completion_tokens=50
        )
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="sk-test")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value = mock_response
            
            response = engine.generate("test prompt")
            assert response.text == "Generated answer"
            assert response.tokens_used == 100
    
    def test_openai_generate_empty_prompt(self):
        """Test OpenAI generate with empty prompt."""
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="sk-test")
            with pytest.raises(ValueError):
                engine.generate("")
    
    def test_openai_generate_with_context(self):
        """Test OpenAI generate with context."""
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Answer with context"))]
        mock_response.usage = Mock(
            total_tokens=200,
            prompt_tokens=100,
            completion_tokens=100
        )
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="sk-test")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value = mock_response
            
            response = engine.generate("prompt", context="some context")
            assert response.tokens_used == 200


class TestOpenAIEngineStream:
    """Test OpenAI stream method."""
    
    def test_openai_stream_success(self):
        """Test successful OpenAI streaming."""
        mock_chunks = [
            Mock(choices=[Mock(delta=Mock(content="Hello"))]),
            Mock(choices=[Mock(delta=Mock(content=" world"))]),
            Mock(choices=[Mock(delta=Mock(content="!"))]),
        ]
        
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="sk-test")
            engine.client = Mock()
            engine.client.chat.completions.create.return_value.__enter__ = Mock(
                return_value=mock_chunks
            )
            engine.client.chat.completions.create.return_value.__exit__ = Mock(
                return_value=False
            )
            
            chunks = list(engine.stream("test"))
            assert chunks == ["Hello", " world", "!"]
    
    def test_openai_stream_empty_prompt(self):
        """Test OpenAI stream with empty prompt."""
        with patch("llm_interface.llm_engine.openai"):
            engine = OpenAIEngine(api_key="sk-test")
            with pytest.raises(ValueError):
                engine.stream("")


# ==================== AnthropicEngine Tests ====================

class TestAnthropicEngineInitialization:
    """Test AnthropicEngine initialization."""
    
    def test_anthropic_init_with_api_key(self):
        """Test Anthropic initialization with provided API key."""
        with patch("llm_interface.llm_engine.Anthropic"):
            engine = AnthropicEngine(api_key="claude-key-test")
            assert engine.model_name == "claude-3-sonnet-20240229"
            assert engine.api_key == "claude-key-test"
    
    def test_anthropic_init_missing_api_key(self):
        """Test Anthropic initialization fails without API key."""
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(ValueError, match="API key required"):
                AnthropicEngine(api_key=None)
    
    def test_anthropic_init_from_env_var(self):
        """Test Anthropic initialization from environment variable."""
        with patch("os.getenv", return_value="claude-env-key"):
            with patch("llm_interface.llm_engine.Anthropic"):
                engine = AnthropicEngine()
                assert engine.api_key == "claude-env-key"
    
    def test_anthropic_init_custom_model(self):
        """Test Anthropic initialization with custom model."""
        with patch("llm_interface.llm_engine.Anthropic"):
            engine = AnthropicEngine(api_key="key", model="claude-3-opus-20240229")
            assert engine.model_name == "claude-3-opus-20240229"


class TestAnthropicEngineGenerate:
    """Test Anthropic generate method."""
    
    def test_anthropic_generate_success(self):
        """Test successful Anthropic generation."""
        mock_response = Mock()
        mock_response.content = [Mock(text="Generated by Claude")]
        mock_response.usage = Mock(input_tokens=50, output_tokens=30)
        mock_response.stop_reason = "end_turn"
        
        with patch("llm_interface.llm_engine.Anthropic"):
            engine = AnthropicEngine(api_key="test")
            engine.client = Mock()
            engine.client.messages.create.return_value = mock_response
            
            response = engine.generate("test prompt")
            assert response.text == "Generated by Claude"
            assert response.tokens_used == 80
    
    def test_anthropic_generate_empty_prompt(self):
        """Test Anthropic generate with empty prompt."""
        with patch("llm_interface.llm_engine.Anthropic"):
            engine = AnthropicEngine(api_key="test")
            with pytest.raises(ValueError):
                engine.generate("")


class TestAnthropicEngineStream:
    """Test Anthropic stream method."""
    
    def test_anthropic_stream_success(self):
        """Test successful Anthropic streaming."""
        with patch("llm_interface.llm_engine.Anthropic"):
            engine = AnthropicEngine(api_key="test")
            
            mock_stream = Mock()
            mock_stream.text_stream = ["Hello", " from", " Claude"]
            mock_stream.__enter__ = Mock(return_value=mock_stream)
            mock_stream.__exit__ = Mock(return_value=False)
            
            engine.client = Mock()
            engine.client.messages.stream.return_value = mock_stream
            
            chunks = list(engine.stream("test"))
            assert chunks == ["Hello", " from", " Claude"]


# ==================== OllamaEngine Tests ====================

class TestOllamaEngineInitialization:
    """Test OllamaEngine initialization."""
    
    def test_ollama_init_default(self):
        """Test Ollama initialization with defaults."""
        with patch("llm_interface.llm_engine.requests"):
            engine = OllamaEngine()
            assert engine.model_name == "llama2"
            assert engine.base_url == "http://localhost:11434"
    
    def test_ollama_init_custom_url(self):
        """Test Ollama initialization with custom URL."""
        with patch("llm_interface.llm_engine.requests"):
            engine = OllamaEngine(
                base_url="http://remote:11434",
                model="mistral"
            )
            assert engine.base_url == "http://remote:11434"
            assert engine.model_name == "mistral"
    
    def test_ollama_init_strip_trailing_slash(self):
        """Test Ollama strips trailing slash from base URL."""
        with patch("llm_interface.llm_engine.requests"):
            engine = OllamaEngine(base_url="http://localhost:11434/")
            assert engine.base_url == "http://localhost:11434"
    
    def test_ollama_import_error(self):
        """Test Ollama initialization with missing requests package."""
        with patch("llm_interface.llm_engine.requests", side_effect=ImportError):
            with pytest.raises(ImportError, match="requests required"):
                OllamaEngine()


class TestOllamaEngineGenerate:
    """Test Ollama generate method."""
    
    def test_ollama_generate_success(self):
        """Test successful Ollama generation."""
        mock_response = Mock()
        mock_response.json.return_value = {"response": "Generated by Ollama"}
        
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine()
            engine.requests = mock_requests
            engine.requests.post.return_value = mock_response
            
            response = engine.generate("test prompt")
            assert response.text == "Generated by Ollama"
            assert response.model_name == "llama2"
    
    def test_ollama_generate_empty_prompt(self):
        """Test Ollama generate with empty prompt."""
        with patch("llm_interface.llm_engine.requests"):
            engine = OllamaEngine()
            with pytest.raises(ValueError):
                engine.generate("")
    
    def test_ollama_generate_api_error(self):
        """Test Ollama generate with API error."""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = Exception("API Error")
        
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine()
            engine.requests = mock_requests
            engine.requests.post.return_value = mock_response
            
            with pytest.raises(Exception):
                engine.generate("test")


class TestOllamaEngineStream:
    """Test Ollama stream method."""
    
    def test_ollama_stream_success(self):
        """Test successful Ollama streaming."""
        mock_response = Mock()
        mock_response.iter_lines.return_value = [
            b'{"response": "Hello"}',
            b'{"response": " world"}',
            b'{"response": "!"}'
        ]
        
        with patch("llm_interface.llm_engine.requests") as mock_requests:
            engine = OllamaEngine()
            engine.requests = mock_requests
            engine.requests.post.return_value = mock_response
            
            chunks = list(engine.stream("test"))
            assert chunks == ["Hello", " world", "!"]


# ==================== LLMResponse Tests ====================

class TestLLMResponse:
    """Test LLMResponse dataclass."""
    
    def test_llm_response_creation(self):
        """Test LLMResponse creation with all fields."""
        response = LLMResponse(
            text="Test answer",
            model="gpt-4",
            tokens_used=100
        )
        assert response.text == "Test answer"
        assert response.model == "gpt-4"
        assert response.tokens_used == 100
        assert response.is_streaming is False
    
    def test_llm_response_with_metadata(self):
        """Test LLMResponse with all metadata."""
        response = LLMResponse(
            text="Answer",
            model="gpt-3.5-turbo",
            tokens_used=150,
            tokens_prompt=100,
            tokens_completion=50,
            finish_reason="stop"
        )
        assert response.tokens_prompt == 100
        assert response.tokens_completion == 50
        assert response.finish_reason == "stop"
    
    def test_llm_response_empty_text(self):
        """Test LLMResponse with empty text."""
        response = LLMResponse(text="", model="test")
        assert response.text == ""


# ==================== Prompt Functions Tests ====================

class TestPromptFunctions:
    """Test prompt formatting functions."""
    
    def test_get_system_prompt(self):
        """Test system prompt generation."""
        prompt = get_system_prompt()
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "answer" in prompt.lower() or "question" in prompt.lower()
    
    def test_get_user_prompt(self):
        """Test user prompt generation."""
        prompt = get_user_prompt("What is Python?")
        assert isinstance(prompt, str)
        assert "Python" in prompt
    
    def test_format_context(self):
        """Test context formatting."""
        docs = [
            {"title": "Doc1", "snippet": "Content1"},
            {"title": "Doc2", "snippet": "Content2"}
        ]
        context = format_context(docs)
        assert "Doc1" in context
        assert "Content1" in context
    
    def test_format_context_empty(self):
        """Test format_context with empty list."""
        context = format_context([])
        assert context == "" or context is None or isinstance(context, str)
    
    def test_get_fewshot_examples(self):
        """Test few-shot examples generation."""
        examples = get_fewshot_examples()
        assert isinstance(examples, str)
        assert len(examples) > 0


# ==================== Integration Tests ====================

class TestMultipleEngines:
    """Test compatibility across multiple engines."""
    
    def test_all_engines_inherit_from_llm_engine(self):
        """Test that all engine classes inherit from LLMEngine."""
        assert issubclass(OpenAIEngine, LLMEngine)
        assert issubclass(AnthropicEngine, LLMEngine)
        assert issubclass(OllamaEngine, LLMEngine)
    
    def test_all_engines_implement_generate(self):
        """Test that all engines implement generate method."""
        for engine_class in [OpenAIEngine, AnthropicEngine, OllamaEngine]:
            assert hasattr(engine_class, "generate")
            assert callable(getattr(engine_class, "generate"))
    
    def test_all_engines_implement_stream(self):
        """Test that all engines implement stream method."""
        for engine_class in [OpenAIEngine, AnthropicEngine, OllamaEngine]:
            assert hasattr(engine_class, "stream")
            assert callable(getattr(engine_class, "stream"))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
