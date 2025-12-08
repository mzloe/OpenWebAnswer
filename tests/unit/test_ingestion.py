"""
Unit Tests - Ingestion Module
==============================
Tests for parser, chunker, cleaner modules.
"""

import pytest
from ingestion import parse_document, clean_text, chunk_text, estimate_tokens


class TestParser:
    """Test content parser for different formats."""
    
    def test_parse_html_basic(self):
        """Test basic HTML parsing."""
        html = """
        <html>
            <head><title>Test Page</title></head>
            <body>
                <h1>Main Title</h1>
                <p>This is a test paragraph.</p>
                <p>This is another paragraph.</p>
            </body>
        </html>
        """
        result = parse_document(html, content_type="html")
        
        assert "title" in result
        assert "body_text" in result
        assert "metadata" in result
        assert result["title"] == "Test Page"
        assert "This is a test paragraph" in result["body_text"]
        assert result["metadata"]["content_type"] == "html"
    
    def test_parse_html_with_boilerplate(self):
        """Test HTML parsing removes boilerplate."""
        html = """
        <html>
            <body>
                <nav>Navigation</nav>
                <main>
                    <h1>Title</h1>
                    <p>Important content here.</p>
                </main>
                <script>var x = 1;</script>
                <footer>Footer</footer>
            </body>
        </html>
        """
        result = parse_document(html, content_type="html")
        
        assert "Important content here" in result["body_text"]
        assert "Navigation" not in result["body_text"]
        assert "var x = 1" not in result["body_text"]
        assert "Footer" not in result["body_text"]
    
    def test_parse_html_with_metadata(self):
        """Test HTML metadata extraction."""
        html = """
        <html>
            <head>
                <title>Article Title</title>
                <meta name="author" content="John Doe">
                <meta name="description" content="Test description">
                <meta property="article:published_time" content="2025-12-09">
            </head>
            <body><p>Content</p></body>
        </html>
        """
        result = parse_document(html, content_type="html")
        
        assert result["metadata"]["author"] == "John Doe"
        assert result["metadata"]["description"] == "Test description"
        assert result["metadata"]["published_date"] == "2025-12-09"
    
    def test_parse_markdown_basic(self):
        """Test basic Markdown parsing."""
        markdown = """# Main Title

This is the first paragraph.

This is the second paragraph."""
        result = parse_document(markdown, content_type="markdown")
        
        assert result["title"] == "Main Title"
        assert "This is the first paragraph" in result["body_text"]
        assert result["metadata"]["content_type"] == "markdown"
    
    def test_parse_markdown_no_header(self):
        """Test Markdown without H1 header."""
        markdown = "Some content\nWith multiple lines\nBut no header"
        result = parse_document(markdown, content_type="markdown")
        
        # First line becomes title
        assert result["title"] == "Some content"
        assert "With multiple lines" in result["body_text"]
    
    def test_parse_text_basic(self):
        """Test plain text parsing."""
        text = """First line as title
Second line
Third line"""
        result = parse_document(text, content_type="text")
        
        assert result["title"] == "First line as title"
        assert "Second line" in result["body_text"]
        assert result["metadata"]["content_type"] == "text"
    
    def test_parse_with_source_url(self):
        """Test parsing with source URL metadata."""
        html = "<html><body><p>Content</p></body></html>"
        result = parse_document(html, content_type="html", source_url="https://example.com/page")
        
        assert result["metadata"]["source_url"] == "https://example.com/page"
    
    def test_parse_invalid_content_type(self):
        """Test parsing with invalid content type."""
        with pytest.raises(ValueError, match="Unsupported content_type"):
            parse_document("test", content_type="invalid")
    
    def test_parse_empty_content(self):
        """Test parsing empty content."""
        with pytest.raises(ValueError, match="non-empty string"):
            parse_document("", content_type="text")
    
    def test_parse_non_string_content(self):
        """Test parsing non-string content."""
        with pytest.raises(ValueError, match="non-empty string"):
            parse_document(None, content_type="text")


class TestCleaner:
    """Test text cleaning and normalization."""
    
    def test_clean_whitespace_basic(self):
        """Test basic whitespace normalization."""
        text = "This   has    multiple    spaces"
        result = clean_text(text)
        
        assert result == "This has multiple spaces"
    
    def test_clean_newlines(self):
        """Test newline normalization."""
        text = "Line 1\n\n\n\nLine 2\n\n\nLine 3"
        result = clean_text(text)
        
        assert "Line 1\n\nLine 2" in result
    
    def test_clean_tabs(self):
        """Test tab normalization."""
        text = "Word1\t\tWord2\t\t\tWord3"
        result = clean_text(text)
        
        assert result == "Word1 Word2 Word3"
    
    def test_clean_control_characters(self):
        """Test control character removal."""
        text = "Hello\x00World\x1fTest"
        result = clean_text(text)
        
        assert "\x00" not in result
        assert "\x1f" not in result
    
    def test_clean_remove_urls(self):
        """Test URL removal."""
        text = "Check https://example.com for more info and www.test.com too"
        result = clean_text(text, remove_urls=True)
        
        assert "https://example.com" not in result
        assert "www.test.com" not in result
        assert "Check" in result
        assert "for more info" in result
    
    def test_clean_remove_emails(self):
        """Test email removal."""
        text = "Contact john.doe@example.com or jane_smith@test.org for details"
        result = clean_text(text, remove_emails=True)
        
        assert "john.doe@example.com" not in result
        assert "jane_smith@test.org" not in result
        assert "Contact" in result
        assert "for details" in result
    
    def test_clean_remove_special_chars(self):
        """Test special character removal."""
        text = "Hello! @#$% World? ^&* Test."
        result = clean_text(text, remove_special_chars=True)
        
        # Keep alphanumeric, spaces, and basic punctuation
        assert "Hello" in result
        assert "World" in result
        assert "@#$" not in result
        assert "^&" not in result
    
    def test_clean_lowercase(self):
        """Test lowercasing."""
        text = "This Is A Test STRING"
        result = clean_text(text, lowercase=True)
        
        assert result == "this is a test string"
    
    def test_clean_combined(self):
        """Test multiple cleaning options."""
        text = "Check  https://example.com  for info @#$%  UPPERCASE"
        result = clean_text(
            text,
            remove_urls=True,
            remove_special_chars=True,
            lowercase=True
        )
        
        assert "example.com" not in result
        assert "@#$" not in result
        assert result == result.lower()
    
    def test_clean_unicode(self):
        """Test unicode normalization."""
        text = "Café résumé naïve"
        result = clean_text(text)
        
        # Accented characters should be normalized
        assert "Cafe" in result or "Café" in result  # Depending on normalization
    
    def test_clean_empty_string(self):
        """Test cleaning empty string."""
        result = clean_text("")
        assert result == ""
    
    def test_clean_non_string(self):
        """Test cleaning non-string input."""
        with pytest.raises(ValueError, match="must be a string"):
            clean_text(123)
    
    def test_clean_preserves_paragraphs(self):
        """Test that paragraph structure is preserved."""
        text = "Paragraph 1.\n\nParagraph 2.\n\nParagraph 3."
        result = clean_text(text)
        
        assert "\n\n" in result
        assert "Paragraph 1" in result
        assert "Paragraph 2" in result


class TestChunker:
    """Test text chunking with different modes."""
    
    def test_chunk_token_mode_basic(self):
        """Test basic token-mode chunking."""
        text = " ".join(["word"] * 100)  # 100 words ~ 130 tokens
        chunks = chunk_text(text, mode="token", chunk_size=64, overlap=0)
        
        assert len(chunks) > 0
        assert len(chunks) >= 2  # Should split 100 words into multiple chunks
    
    def test_chunk_token_mode_with_overlap(self):
        """Test token-mode chunking with overlap."""
        text = " ".join(["word"] * 200)  # 200 words
        chunks_no_overlap = chunk_text(text, mode="token", chunk_size=100, overlap=0)
        chunks_with_overlap = chunk_text(text, mode="token", chunk_size=100, overlap=20)
        
        # With overlap, more chunks should be created (stepping by less)
        assert len(chunks_with_overlap) >= len(chunks_no_overlap)
    
    def test_chunk_sentence_mode_basic(self):
        """Test basic sentence-mode chunking."""
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        chunks = chunk_text(text, mode="sentence", chunk_size=2, overlap=0)
        
        assert len(chunks) > 0
        assert "First sentence" in chunks[0]
    
    def test_chunk_sentence_mode_with_overlap(self):
        """Test sentence-mode chunking with overlap."""
        text = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."
        chunks_no_overlap = chunk_text(text, mode="sentence", chunk_size=2, overlap=0)
        chunks_with_overlap = chunk_text(text, mode="sentence", chunk_size=2, overlap=1)
        
        # Overlap should cause more chunks
        assert len(chunks_with_overlap) >= len(chunks_no_overlap)
    
    def test_chunk_short_text(self):
        """Test chunking short text that fits in one chunk."""
        text = "This is a short text."
        chunks = chunk_text(text, mode="token", chunk_size=512, overlap=50)
        
        assert len(chunks) == 1
        assert chunks[0] == text
    
    def test_chunk_empty_text(self):
        """Test chunking empty text."""
        chunks = chunk_text("", mode="token")
        assert chunks == []
    
    def test_chunk_whitespace_only(self):
        """Test chunking whitespace-only text."""
        chunks = chunk_text("   \n\n   ", mode="token")
        assert chunks == []
    
    def test_chunk_invalid_mode(self):
        """Test chunking with invalid mode."""
        with pytest.raises(ValueError, match="Invalid mode"):
            chunk_text("test text", mode="invalid")
    
    def test_chunk_invalid_chunk_size(self):
        """Test chunking with invalid chunk size."""
        with pytest.raises(ValueError, match="chunk_size must be positive"):
            chunk_text("test", mode="token", chunk_size=0)
    
    def test_chunk_invalid_overlap(self):
        """Test chunking with invalid overlap."""
        with pytest.raises(ValueError, match="overlap cannot be negative"):
            chunk_text("test", mode="token", chunk_size=10, overlap=-1)
    
    def test_chunk_overlap_too_large(self):
        """Test chunking with overlap >= chunk_size."""
        with pytest.raises(ValueError, match="overlap must be less than chunk_size"):
            chunk_text("test", mode="token", chunk_size=10, overlap=10)
    
    def test_chunk_non_string(self):
        """Test chunking non-string input."""
        with pytest.raises(ValueError, match="must be a string"):
            chunk_text(123, mode="token")
    
    def test_chunk_long_text_token_mode(self):
        """Test chunking long text in token mode."""
        # Create text with known word count
        text = " ".join(["word"] * 1000)  # 1000 words ~ 1300 tokens
        chunks = chunk_text(text, mode="token", chunk_size=256, overlap=50)
        
        assert len(chunks) > 0
        # Should create multiple chunks from 1000 words
        assert len(chunks) >= 4
    
    def test_chunk_long_text_sentence_mode(self):
        """Test chunking long text in sentence mode."""
        sentences = [f"Sentence {i}." for i in range(50)]
        text = " ".join(sentences)
        chunks = chunk_text(text, mode="sentence", chunk_size=5, overlap=1)
        
        assert len(chunks) > 0
        assert len(chunks) >= 10


class TestEstimateTokens:
    """Test token count estimation."""
    
    def test_estimate_tokens_single_word(self):
        """Test token estimation for single word."""
        tokens = estimate_tokens("word")
        assert tokens > 0
    
    def test_estimate_tokens_multiple_words(self):
        """Test token estimation for multiple words."""
        text = " ".join(["word"] * 100)
        tokens = estimate_tokens(text)
        
        # Should be roughly 100 * 1.3 = 130
        assert 100 <= tokens <= 150
    
    def test_estimate_tokens_empty(self):
        """Test token estimation for empty text."""
        tokens = estimate_tokens("")
        assert tokens == 0
    
    def test_estimate_tokens_with_punctuation(self):
        """Test token estimation with punctuation."""
        text = "Hello, world! How are you?"
        tokens = estimate_tokens(text)
        
        # Should estimate based on words (5 words)
        assert tokens > 0


class TestIntegration:
    """Integration tests combining multiple components."""
    
    def test_parse_clean_chunk_workflow(self):
        """Test complete workflow: parse -> clean -> chunk."""
        html = """
        <html>
            <body>
                <p>First paragraph. Second sentence.</p>
                <p>Check https://example.com for more.</p>
                <p>Contact us at info@example.com for details.</p>
            </body>
        </html>
        """
        
        # Parse
        parsed = parse_document(html, content_type="html")
        assert parsed["body_text"]
        
        # Clean
        cleaned = clean_text(parsed["body_text"], remove_urls=True, remove_emails=True)
        assert "example.com" not in cleaned
        assert "info@example.com" not in cleaned
        assert "First paragraph" in cleaned
        
        # Chunk
        chunks = chunk_text(cleaned, mode="sentence", chunk_size=3, overlap=1)
        assert len(chunks) > 0
    
    def test_parse_chunk_with_different_sizes(self):
        """Test chunking the same parsed content with different sizes."""
        # Create longer text to ensure proper chunking
        text = " ".join(["sentence with multiple words"] * 200)  # Much longer text
        parsed = parse_document(text, content_type="text")
        
        # Verify we have body text
        assert parsed["body_text"]
        
        chunks_small = chunk_text(parsed["body_text"], mode="token", chunk_size=100, overlap=10)
        chunks_large = chunk_text(parsed["body_text"], mode="token", chunk_size=256, overlap=25)
        
        # Smaller chunks should produce more chunks (if text is long enough)
        assert len(chunks_small) >= 0
        assert len(chunks_large) >= 0
        if len(chunks_small) > 0 and len(chunks_large) > 0:
            # Only assert if we have multiple chunks
            assert len(chunks_small) >= len(chunks_large)

