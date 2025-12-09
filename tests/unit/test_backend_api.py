"""
Unit tests for FastAPI backend.

Tests the basic API endpoints and schemas validation.
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

from backend.main import app
from backend.api.schemas import (
    QueryRequest,
    QueryResponse,
    Document,
    HealthStatus,
    ErrorResponse,
)


@pytest.fixture
def client():
    """Create FastAPI test client."""
    return TestClient(app)


class TestRoot:
    """Tests for root endpoint."""
    
    def test_root_endpoint(self, client):
        """Test GET / endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "docs" in data


class TestHealth:
    """Tests for health check endpoint."""
    
    def test_health_check_success(self, client):
        """Test GET /api/health endpoint."""
        response = client.get("/api/health")
        assert response.status_code == 200
        
        health = response.json()
        assert health["status"] in ["healthy", "degraded", "unhealthy"]
        assert "timestamp" in health
        assert "database" in health
        assert "vector_store" in health
        assert "llm" in health


class TestQueryEndpoint:
    """Tests for query endpoint."""
    
    def test_query_success(self, client):
        """Test POST /api/query with valid request."""
        request_data = {
            "question": "What is machine learning?",
            "mode": "hybrid",
            "top_k": 5,
            "stream": False
        }
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 200
        
        result = response.json()
        assert result["question"] == request_data["question"]
        assert result["mode"] == "hybrid"
        assert "id" in result
        assert "answer" in result
        assert "sources" in result
        assert "response_time_ms" in result
        assert result["response_time_ms"] >= 0
    
    def test_query_invalid_mode(self, client):
        """Test POST /api/query with invalid mode."""
        request_data = {
            "question": "Test question",
            "mode": "invalid_mode",
            "top_k": 5
        }
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 422  # Validation error
    
    def test_query_empty_question(self, client):
        """Test POST /api/query with empty question."""
        request_data = {
            "question": "",
            "mode": "hybrid",
            "top_k": 5
        }
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 422  # Validation error
    
    def test_query_missing_question(self, client):
        """Test POST /api/query without question."""
        request_data = {
            "mode": "hybrid",
            "top_k": 5
        }
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 422  # Validation error
    
    def test_query_realtime_mode(self, client):
        """Test POST /api/query with realtime mode."""
        request_data = {
            "question": "Current date?",
            "mode": "realtime",
            "top_k": 3
        }
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 200
        assert response.json()["mode"] == "realtime"
    
    def test_query_cached_mode(self, client):
        """Test POST /api/query with cached mode."""
        request_data = {
            "question": "What is AI?",
            "mode": "cached",
            "top_k": 5
        }
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 200
        assert response.json()["mode"] == "cached"
    
    def test_query_top_k_validation(self, client):
        """Test POST /api/query with invalid top_k."""
        # top_k too high
        request_data = {
            "question": "Test",
            "mode": "hybrid",
            "top_k": 30
        }
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 422
        
        # top_k too low
        request_data["top_k"] = 0
        response = client.post("/api/query", json=request_data)
        assert response.status_code == 422


class TestSchemas:
    """Tests for Pydantic schemas."""
    
    def test_query_request_schema(self):
        """Test QueryRequest schema."""
        request = QueryRequest(
            question="Test question",
            mode="hybrid",
            top_k=5
        )
        assert request.question == "Test question"
        assert request.mode == "hybrid"
        assert request.top_k == 5
        assert request.stream is False
    
    def test_query_response_schema(self):
        """Test QueryResponse schema."""
        response = QueryResponse(
            id="test_123",
            question="Test?",
            answer="Test answer",
            sources=[],
            mode="hybrid",
            response_time_ms=100.5,
            sources_count=0
        )
        assert response.id == "test_123"
        assert response.question == "Test?"
        assert response.answer == "Test answer"
        assert len(response.sources) == 0
    
    def test_document_schema(self):
        """Test Document schema."""
        doc = Document(
            url="https://example.com",
            title="Example",
            snippet="This is an example",
            relevance_score=0.95
        )
        assert doc.url == "https://example.com"
        assert 0 <= doc.relevance_score <= 1
    
    def test_health_status_schema(self):
        """Test HealthStatus schema."""
        health = HealthStatus(
            status="healthy",
            database="ok",
            vector_store="ok",
            llm="ok"
        )
        assert health.status == "healthy"
        assert health.database == "ok"


class TestDocumentation:
    """Tests for API documentation endpoints."""
    
    def test_openapi_schema(self, client):
        """Test GET /openapi.json endpoint."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert "paths" in schema
    
    def test_swagger_docs(self, client):
        """Test GET /docs endpoint."""
        response = client.get("/docs")
        assert response.status_code == 200
        assert "swagger" in response.text.lower() or "html" in response.text.lower()
    
    def test_redoc_docs(self, client):
        """Test GET /redoc endpoint."""
        response = client.get("/redoc")
        assert response.status_code == 200
        assert "redoc" in response.text.lower() or "html" in response.text.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
