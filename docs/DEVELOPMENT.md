# 🛠️ OpenWebAnswer - Development Guide

Complete guide for developers who want to contribute, extend, or understand the OpenWebAnswer codebase.

---

## 📁 Project Structure

```
OpenWebAnswer/
├── backend/                          # FastAPI backend application
│   ├── main.py                      # Application entry point
│   ├── __init__.py
│   ├── api/                         # REST API layer
│   │   ├── __init__.py
│   │   ├── dependencies.py          # FastAPI dependency injection
│   │   ├── schemas.py               # Pydantic request/response models
│   │   └── routes/                  # API route handlers
│   │       ├── __init__.py
│   │       ├── query.py             # POST /api/query
│   │       ├── health.py            # GET /api/health
│   │       └── analytics.py         # GET /api/analytics/*
│   │
│   ├── core/                        # Core application config
│   │   ├── __init__.py
│   │   ├── config.py                # Pydantic settings (env variables)
│   │   ├── constants.py             # Global constants
│   │   └── logging.py               # Logger configuration
│   │
│   ├── database/                    # Data persistence layer
│   │   ├── __init__.py
│   │   ├── db.py                    # SQLAlchemy setup, engine, sessions
│   │   ├── models.py                # SQLAlchemy ORM models
│   │   ├── schema.sql               # SQL schema (for reference)
│   │   ├── init_db.py               # Database initialization script
│   │   └── repositories/            # Repository pattern
│   │       ├── __init__.py
│   │       ├── document_repo.py     # Document CRUD operations
│   │       ├── chunk_repo.py        # Document chunk CRUD
│   │       ├── query_repo.py        # Query CRUD
│   │       ├── analytics_repo.py    # Analytics CRUD
│   │       └── followup_repo.py     # Followup question CRUD
│   │
│   ├── jobs/                        # Background scheduled jobs
│   │   ├── __init__.py
│   │   ├── scheduler.py             # APScheduler initialization
│   │   ├── cleanup_scheduler.py     # Cache/DB cleanup jobs
│   │   ├── cache_cleanup.py         # Query/document expiration
│   │   ├── cache_refresh.py         # Vector index refresh
│   │   └── index_maintenance.py     # FAISS index maintenance
│   │
│   ├── pipelines/                   # QA pipeline orchestration
│   │   ├── __init__.py
│   │   └── realtime_qa.py           # Main QA pipeline (search→embed→generate)
│   │
│   ├── analytics/                   # Analytics & tracking
│   │   ├── __init__.py
│   │   └── tracker.py               # Query tracking & metrics
│   │
│   └── utils/                       # Utility functions
│       ├── __init__.py
│       ├── decorators.py            # @timeit, @cached, etc.
│       ├── http_utils.py            # HTTP helpers
│       ├── text_utils.py            # Text processing
│       └── validators.py            # Input validation
│
├── cache/                           # Caching layer
│   ├── __init__.py
│   ├── cache_manager.py             # Main cache orchestration
│   ├── deduplication.py             # Content deduplication
│   ├── invalidation.py              # Cache invalidation logic
│   ├── models.py                    # Cache data structures
│   └── query_analyzer.py            # Query analysis for caching
│
├── embedding/                       # Embedding models & operations
│   ├── __init__.py
│   ├── embedding_engine.py          # Sentence Transformers wrapper
│   ├── cache_embeddings.py          # Embedding caching
│   └── models.py                    # Embedding models
│
├── indexer/                         # Vector store management
│   ├── __init__.py
│   ├── vector_store_manager.py      # FAISS wrapper & operations
│   ├── vector_store.py              # FAISS index persistence
│   └── vector_stores/               # Different vector store implementations
│       └── faiss_store.py           # FAISS-specific code
│
├── ingestion/                       # Document processing pipeline
│   ├── __init__.py
│   ├── parser.py                    # HTML/text parsing
│   ├── cleaner.py                   # Text cleaning
│   ├── chunker.py                   # Text chunking
│   └── models.py                    # Ingestion data models
│
├── llm_interface/                   # LLM interaction layer
│   ├── __init__.py
│   ├── llm_engine.py                # Multi-provider LLM interface
│   ├── followup_generator.py        # Follow-up question generation
│   ├── prompts.py                   # Prompt templates
│   └── models.py                    # LLM request/response models
│
├── search_fetch/                    # Web search & content fetching
│   ├── __init__.py
│   ├── search_engine.py             # Search engine abstraction
│   ├── fetcher.py                   # HTTP content fetcher
│   ├── scraper.py                   # HTML scraper
│   ├── source_scorer.py             # Source quality scoring
│   └── models.py                    # Search result models
│
├── retriever/                       # Document retrieval (RAG)
│   ├── __init__.py
│   ├── retriever.py                 # RAG retrieval logic
│   ├── reranker.py                  # Result reranking
│   └── models.py                    # Retrieval models
│
├── frontend/                        # React SPA
│   ├── src/
│   │   ├── App.jsx                 # Root component
│   │   ├── main.jsx                # Vite entry point
│   │   ├── components/             # React components
│   │   ├── pages/                  # Page components
│   │   ├── services/               # API client services
│   │   ├── hooks/                  # Custom React hooks
│   │   ├── utils/                  # Frontend utilities
│   │   └── styles/                 # CSS/styling
│   ├── package.json
│   ├── vite.config.js
│   └── index.html
│
├── tests/                           # Test suites
│   ├── conftest.py                 # Pytest configuration
│   ├── unit/                       # Unit tests
│   │   ├── test_cache_manager.py
│   │   ├── test_source_scorer.py
│   │   ├── test_embeddings.py
│   │   └── test_analytics.py
│   ├── integration/                # Integration tests
│   │   ├── test_full_pipeline.py
│   │   ├── test_db_operations.py
│   │   └── test_vector_store.py
│   └── e2e/                        # End-to-end tests
│       ├── test_full_qa_flow.py
│       └── test_cache_reuse.py
│
├── storage/                         # Runtime data storage
│   ├── vector_store/               # FAISS index
│   │   └── index.faiss
│   ├── metadata/                   # FAISS metadata
│   │   └── (JSON sidecar files)
│   └── archive/                    # Backups
│
├── database/                        # SQLite data
│   └── openwebanswer.db
│
├── logs/                            # Application logs
│   ├── backend.log
│   ├── queries.log
│   └── errors.log
│
├── config/                          # Configuration files
│   └── (environment-specific configs)
│
├── docs/                            # Generated documentation
│   └── README.md
│
├── .env                             # Environment variables (local)
├── .env.example                     # Environment template
├── requirements.txt                 # Python dependencies
├── setup.py                         # Python package setup
├── Dockerfile                       # Docker container definition
├── docker-compose.yml              # Docker Compose orchestration
│
├── README.md                        # Project overview
├── SETUP_WINDOWS.md                # Windows setup guide
├── ARCHITECTURE.md                 # System architecture
├── API.md                          # API documentation
├── DEVELOPMENT.md                  # This file
│
└── .github/                         # GitHub workflows & configs
    ├── workflows/
    │   └── ci.yml                 # CI/CD pipeline
    └── prompts/                    # Planning documents
```

---

## 🚀 Quick Start for Development

### 1. Set Up Development Environment

```bash
# Clone repository
git clone https://github.com/yourusername/OpenWebAnswer.git
cd OpenWebAnswer

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows

# Install dependencies (including dev)
pip install -r requirements.txt
pip install pytest pytest-cov black flake8 mypy  # Dev tools

# Copy environment template
copy .env.example .env
# Edit .env with your settings
```

### 2. Initialize Database

```bash
python -m backend.database.init_db
```

### 3. Run Backend

```bash
python -m uvicorn backend.main:app --port 8000 --reload
```

### 4. Run Frontend (in another terminal)

```bash
cd frontend
npm install
npm run dev
```

### 5. Run Tests

```bash
pytest tests/ -v
```

---

## 📝 Key Modules & Their Responsibilities

### Core Application (backend/main.py)

```python
# Entry point, creates FastAPI app with:
# - CORS middleware
# - Route registration
# - Lifespan context manager (startup/shutdown)
# - Custom OpenAPI schema
# - Error handlers
```

**Key Functions:**
- `lifespan(app)` - Startup/shutdown handler
- `custom_openapi()` - Custom API documentation

### API Layer (backend/api/)

**Purpose:** Handles HTTP request/response

```python
# routes/query.py - POST /api/query
async def execute_query(request: QueryRequest) -> QueryResponse:
    # 1. Validate input
    # 2. Call pipeline
    # 3. Format response
    # 4. Track analytics

# routes/analytics.py - GET /api/analytics/*
async def get_insights() -> Dict:
    # Return analytics insights

# routes/health.py - GET /api/health
async def health_check() -> Dict:
    # Return system health status
```

### Database Layer (backend/database/)

**Purpose:** Data persistence with repositories pattern

```python
# models.py - SQLAlchemy ORM models
class Document(Base):
    # Represents fetched web documents
    
class DocumentChunk(Base):
    # Chunks of documents for embedding
    
class Query(Base):
    # Cached query responses
    
class QueryAnalytics(Base):
    # Analytics for each unique query
    
class FollowupQuestion(Base):
    # Generated follow-up questions

# repositories/ - CRUD operations
document_repo.create_document(url, content, ...)
document_repo.get_document_by_hash(hash)
query_repo.create_query(text, response, ...)
analytics_repo.create_or_update_analytics(query_hash, ...)
```

### Cache Layer (cache/)

**Purpose:** Query & document caching with deduplication

```python
class CacheManager:
    def get_cached_response(query_text) -> Dict | None
    def cache_response(query_text, response, sources)
    
    def get_cached_document(source_url) -> Document | None
    def cache_document(url, content, title, domain, quality_score)
    
    def cleanup_expired_documents()
    def cleanup_expired_queries()
```

### Embedding Layer (embedding/)

**Purpose:** Generate and manage vector embeddings

```python
class EmbeddingEngine:
    def embed_text(text: str) -> np.ndarray
    def embed_chunks(chunks: List[str]) -> List[np.ndarray]
    def get_embedding_dimension() -> int
```

### Vector Store (indexer/)

**Purpose:** FAISS index management

```python
class VectorStoreManager:
    def add_document_chunks(document_id, chunks, embeddings)
    def search_similar_chunks(query_embedding, top_k=5, threshold=0.85)
    def delete_document_vectors(document_id)
    def cleanup_expired_vectors(before_date)
    def get_index_stats() -> Dict
```

### Ingestion Pipeline (ingestion/)

**Purpose:** Process raw HTML/text into chunks

```python
# parser.py - Extract text from HTML
class HTMLParser:
    def parse(html: str) -> str

# cleaner.py - Clean and normalize text
class TextCleaner:
    def clean(text: str) -> str

# chunker.py - Split into chunks
class TextChunker:
    def chunk(text: str, size: int, mode: str) -> List[str]
```

### LLM Interface (llm_interface/)

**Purpose:** Multi-provider LLM access

```python
class LLMEngine:
    def generate_answer(question: str, context: str) -> str
    def generate_text(prompt: str) -> str

class FollowupGenerator:
    def generate_followups(question: str, answer: str) -> List[str]
```

### Search & Fetch (search_fetch/)

**Purpose:** Web search and content fetching

```python
class SearchEngine:
    def search(query: str) -> List[SearchResult]

class HTTPFetcher:
    def fetch(url: str) -> str

class SourceScorer:
    def score_source(url: str, content: str, title: str) -> float

class HTMLScraper:
    def scrape(html: str) -> str
```

### QA Pipeline (backend/pipelines/)

**Purpose:** Orchestrate entire QA flow

```python
class RealtimeQAPipeline:
    async def process(question: str, db_session: Session) -> QAResult:
        # 1. Check cache
        # 2. Search web
        # 3. Fetch documents
        # 4. Score sources
        # 5. Cache documents
        # 6. Create embeddings
        # 7. Vector search
        # 8. Generate answer
        # 9. Generate followups
        # 10. Cache response
        # 11. Track analytics
        return QAResult(...)
```

### Analytics (backend/analytics/)

**Purpose:** Track and analyze queries

```python
class AnalyticsTracker:
    def track_query(query_text, response_time_ms, source_count, cache_hit)
    def track_response_quality(query_hash, user_rating)
    def get_query_insights() -> Dict
```

---

## 🔄 Adding New Features

### Example 1: Add a New API Endpoint

1. **Create route handler** in `backend/api/routes/new_feature.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/new-feature", tags=["new_feature"])

@router.get("/data")
async def get_data():
    """Get new feature data."""
    return {"status": "success", "data": []}
```

2. **Register in main.py**:

```python
from backend.api.routes import new_feature
# ... in lifespan or app startup:
app.include_router(new_feature.router, prefix="/api")
```

3. **Test with**:

```bash
curl http://localhost:8000/api/new-feature/data
```

### Example 2: Add a New Database Model

1. **Create model** in `backend/database/models.py`:

```python
class NewEntity(Base):
    __tablename__ = "new_entities"
    
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.now)
```

2. **Create repository** in `backend/database/repositories/new_repo.py`:

```python
class NewRepository:
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, name: str) -> NewEntity:
        entity = NewEntity(name=name)
        self.session.add(entity)
        self.session.commit()
        return entity
    
    def get_by_id(self, id: int) -> NewEntity | None:
        return self.session.query(NewEntity).filter(NewEntity.id == id).first()
```

3. **Use in your code**:

```python
repo = NewRepository(db_session)
entity = repo.create("My Entity")
```

### Example 3: Add a New Scheduled Job

1. **Create job** in `backend/jobs/my_job.py`:

```python
import logging
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

def my_cleanup_job():
    """Run every day at 2 AM."""
    logger.info("Running my cleanup job...")
    # Do cleanup work
    logger.info("Cleanup job completed")
```

2. **Register in scheduler** in `backend/jobs/scheduler.py`:

```python
from backend.jobs.my_job import my_cleanup_job

def initialize_scheduler(cleanup_scheduler, enable_jobs=True):
    # ... existing code ...
    
    if enable_jobs:
        scheduler.add_job(
            my_cleanup_job,
            CronTrigger(hour=2, minute=0),  # Daily at 2 AM
            id="my_cleanup",
            name="My Cleanup Job"
        )
```

---

## 🧪 Testing Guide

### Unit Tests

Test individual functions in isolation:

```python
# tests/unit/test_cache_manager.py

import pytest
from cache.cache_manager import CacheManager
from backend.database.models import Query

def test_cache_response():
    """Test caching a query response."""
    cache = CacheManager(session=mock_session)
    
    result = cache.cache_response(
        query_text="What is Python?",
        response_text="Python is a language",
        source_ids=[1, 2, 3],
        response_time_ms=1000
    )
    
    assert result.query_hash is not None
    assert result.response_text == "Python is a language"

def test_cache_hit():
    """Test retrieving cached response."""
    cache = CacheManager(session=mock_session)
    
    # Cache a response
    cache.cache_response("What is Python?", "Python is...", [1], 1000)
    
    # Retrieve it
    cached = cache.get_cached_response("What is Python?")
    assert cached is not None
    assert cached["response_text"] == "Python is..."
```

### Integration Tests

Test multiple components together:

```python
# tests/integration/test_full_pipeline.py

@pytest.mark.asyncio
async def test_full_qa_flow():
    """Test complete QA pipeline."""
    pipeline = RealtimeQAPipeline()
    
    result = await pipeline.process(
        question="What is Python?",
        db_session=test_db_session
    )
    
    assert result.question == "What is Python?"
    assert len(result.answer) > 0
    assert len(result.followups) > 0
    assert len(result.sources) > 0
    assert result.response_time_ms > 0
```

### End-to-End Tests

Test via HTTP API:

```python
# tests/e2e/test_api.py

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_query_endpoint():
    """Test POST /api/query endpoint."""
    response = client.post(
        "/api/query",
        json={"query": "What is Python?"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "followups" in data
    assert "sources" in data
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/unit/test_cache_manager.py -v

# Run with coverage
pytest tests/ --cov=backend --cov=cache --cov=embedding -v

# Run tests matching pattern
pytest tests/ -k "cache" -v

# Run with markers
pytest tests/ -m "not slow" -v
```

### Test Configuration

```python
# tests/conftest.py - Shared fixtures

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def test_db_session():
    """Create in-memory SQLite database for tests."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()

@pytest.fixture
def mock_cache(test_db_session):
    """Create CacheManager instance for tests."""
    return CacheManager(session=test_db_session)
```

---

## 📚 Database Migrations

### Adding a New Column

1. **Update model** in `backend/database/models.py`:

```python
class Query(Base):
    # ... existing columns ...
    user_rating = Column(Integer, default=0)  # New column
```

2. **Update schema** in `backend/database/schema.sql`:

```sql
ALTER TABLE queries ADD COLUMN user_rating INTEGER DEFAULT 0;
```

3. **Update repository** in `backend/database/repositories/query_repo.py`:

```python
def update_user_rating(self, query_id: int, rating: int) -> bool:
    query = self.session.query(Query).filter(Query.id == query_id).first()
    if query:
        query.user_rating = rating
        self.session.commit()
        return True
    return False
```

### Creating a New Table

1. **Add model** in `backend/database/models.py`
2. **Update database initialization** in `backend/database/init_db.py`
3. **Create SQL in `schema.sql`**

---

## 🔧 Code Standards

### Code Style

Follow PEP 8 with:
- Line length: 100 characters max
- Use type hints: `def func(x: int) -> str:`
- Use docstrings: """Description of function."""

```python
# Format code with Black
black backend/ cache/ embedding/ ingestion/ indexer/ llm_interface/ search_fetch/

# Check with Flake8
flake8 backend/ --max-line-length=100

# Type checking with mypy
mypy backend/ --ignore-missing-imports
```

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/my-feature

# Make changes and test
pytest tests/

# Commit with clear message
git commit -m "Add new feature: description"

# Push to origin
git push origin feature/my-feature

# Create Pull Request on GitHub
# After review and approval, merge to main
```

### Commit Message Format

```
[TYPE] Brief description under 50 chars

Longer explanation if needed, wrapped at 72 characters.
Explain what and why, not how.

Fixes #123
```

Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`

---

## 📊 Debugging Tips

### Enable Debug Logging

```python
# In .env
LOG_LEVEL=DEBUG

# Or in code
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Use FastAPI Interactive Docs

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### Debug Database Queries

```python
# In backend/database/db.py
import logging
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
```

### Profile Performance

```python
# Use @timeit decorator
from backend.utils.decorators import timeit

@timeit
def my_function():
    # Function will log execution time
    pass
```

### Inspect Vector Store

```python
# Check FAISS index stats
from indexer.vector_store_manager import VectorStoreManager
manager = VectorStoreManager(...)
stats = manager.get_index_stats()
print(stats)  # Shows total vectors, dimensions, etc.
```

---

## 🚀 Performance Optimization

### Optimize Queries

Use indexes in database:

```python
# In models.py
class Query(Base):
    query_hash = Column(String, unique=True, index=True)  # ← Index
    created_at = Column(DateTime, index=True)  # ← Index
```

### Cache Frequently Used Data

```python
# Use Python's functools.lru_cache
from functools import lru_cache

@lru_cache(maxsize=128)
def get_config_value(key: str) -> str:
    return settings.get(key)
```

### Batch Operations

```python
# Instead of:
for doc_id in doc_ids:
    repo.update_quality_score(doc_id, score)

# Do:
repo.batch_update_quality_scores(doc_ids, scores)  # Single transaction
```

---

## 📞 Getting Help

- **Issues:** GitHub Issues
- **Discussions:** GitHub Discussions
- **Email:** Contact developer
- **Documentation:** Check ARCHITECTURE.md, API.md

---

## 🎓 Learning Resources

### Key Concepts

- **Vector Embeddings:** https://huggingface.co/tasks/sentence-similarity
- **FAISS:** https://github.com/facebookresearch/faiss/wiki
- **FastAPI:** https://fastapi.tiangolo.com/
- **SQLAlchemy:** https://docs.sqlalchemy.org/
- **APScheduler:** https://apscheduler.readthedocs.io/

### Recommended Reading

1. **RAG (Retrieval-Augmented Generation)**
   - https://arxiv.org/abs/2005.11401

2. **Vector Database Selection**
   - https://www.datastax.com/blog/vector-databases

3. **Prompt Engineering**
   - https://platform.openai.com/docs/guides/prompt-engineering

---

**Last Updated:** December 13, 2025 (Phase 7: Final Verification)
**Maintainers:** OpenWebAnswer Team
