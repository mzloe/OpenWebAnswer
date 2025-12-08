# OpenWebAnswer

## Overview

**OpenWebAnswer** is an open-domain question-answering system that combines **real-time web search** with **persistent caching and indexing** for optimal performance and freshness.

### Key Features

- **Hybrid Architecture**: Real-time web search for fresh answers + persistent vector index for cached reuse
- **Multi-Engine Search**: Support for DuckDuckGo, Google, Bing, and Brave search engines
- **Smart Caching**: TTL-based cache with deduplication and similarity checking
- **Vector Embeddings**: Fast semantic search with local embeddings (Sentence Transformers)
- **LLM Integration**: Pluggable LLM backends (OpenAI, Anthropic, Ollama)
- **Production-Ready**: Background jobs, admin UI, monitoring, and analytics

---

## Architecture

### Hybrid Real-Time + Persistent Cache Design

```
User Query
    ↓
Query Analyzer (check cache viability)
    ↓
├─→ [Cache HIT] → Retrieve from index → Generate answer (fast)
│
└─→ [Cache MISS] → Web search → Fetch & scrape → Embed → Index → Generate answer
                    ↓
            (stored in persistent index for future reuse)
```

**Benefits:**

- **Freshness**: Real-time search for current information
- **Performance**: Sub-second retrieval for cached queries
- **Storage**: Efficient storage with deduplication and expiration
- **Scalability**: Background jobs for cleanup and refresh

---

## Project Structure

```
OpenWebAnswer/
├── search_fetch/           # Web search & page fetching
├── ingestion/              # Content parsing & chunking
├── embedding/              # Text embedding generation
├── indexer/                # Vector store management
├── cache/                  # Cache lifecycle & TTL management
├── retriever/              # Document retrieval & reranking
├── llm_interface/          # LLM integration (OpenAI, Anthropic, etc.)
├── backend/                # FastAPI backend
│   ├── api/                # REST API routes
│   ├── core/               # Config & logging
│   ├── database/           # SQLAlchemy ORM
│   ├── jobs/               # Background jobs (APScheduler)
│   └── utils/              # Utilities & helpers
├── frontend/               # React frontend
│   └── src/
│       ├── components/     # React components
│       ├── pages/          # Page components
│       ├── services/       # API client
│       ├── hooks/          # Custom hooks
│       └── styles/         # CSS styles
├── config/                 # Configuration files
├── storage/                # Data storage (vector DB, metadata, cache)
├── tests/                  # Test suites
│   ├── unit/               # Unit tests
│   ├── integration/        # Integration tests
│   └── e2e/                # End-to-end tests
└── docs/                   # Documentation
```

---

## Quick Start

### Prerequisites

- Python 3.9+ (for local development)
- Docker & Docker Compose (for containerized setup)
- Node.js 16+ (for frontend)
- Git

### Option 1: Local Development (Without Docker)

```bash
# Clone repository
git clone https://github.com/username/OpenWebAnswer.git
cd OpenWebAnswer

# Create Python virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your API keys
# For local dev, update: DATABASE_URL=sqlite:///./storage/metadata/openwebanswer.db

# Initialize database
cd backend
alembic upgrade head
cd ..

# Run backend (Terminal 1)
uvicorn backend.main:app --reload

# Run frontend (Terminal 2)
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000> to access the UI.

**Database Location (Local):** `./storage/metadata/openwebanswer.db`

### Option 2: Docker Containerized Setup (Recommended for Production)

#### Docker Prerequisites

- Docker installed (Docker Desktop or Docker Engine)
- Docker Compose installed

#### Docker Setup Steps

```bash
# Clone repository
git clone https://github.com/username/OpenWebAnswer.git
cd OpenWebAnswer

# Copy and customize environment file
cp .env.example .env
# Edit .env with your API keys and settings
# DATABASE_URL is already set for Docker: sqlite:////app/database/openwebanswer.db

# Build and start containers
docker-compose up --build

# On first run, initialize database (in new terminal)
docker-compose exec api alembic upgrade head

# Access the API
# Backend API: http://localhost:8000
# API Docs (Swagger): http://localhost:8000/docs

# View logs
docker-compose logs -f api

# Stop containers
docker-compose down

# Persist database even after containers stop
# Database is stored at: ./database/openwebanswer.db (on host)
# Vector store at: ./storage/vector_store/ (on host)
# Metadata at: ./storage/metadata/ (on host)
```

#### Docker Volume Mounts

The `docker-compose.yml` maps these host directories to container paths:

| Host Directory | Container Path | Purpose |
|---|---|---|
| `./database/` | `/app/database/` | SQLite database file |
| `./storage/` | `/app/storage/` | Vector store, metadata, archives |
| `./logs/` | `/app/logs/` | Application logs |

**Important:** The database file persists on your host even if the container stops or restarts. To reset the database, delete `./database/openwebanswer.db` and restart containers.

#### Docker Usage

```bash
# View running containers
docker-compose ps

# View container logs
docker-compose logs -f api

# Execute command in running container
docker-compose exec api python -c "from backend.core.config import settings; print(settings.database_url)"

# Stop and remove containers (data persisted)
docker-compose down

# Full cleanup (removes containers and volumes)
docker-compose down -v

# Rebuild image after code changes
docker-compose up --build

# Run a single command in container
docker-compose run --rm api python -c "import backend; print('Backend imported successfully')"
```

#### Environment Variables in Docker

All settings from `.env` file are automatically loaded into the container via `docker-compose.yml`. The database URL defaults to:

```bash
DATABASE_URL=sqlite:////app/database/openwebanswer.db
```

This uses a 4-slash path (`////app/`) to specify an absolute path inside the container.

---

## Configuration

### Environment Variables

See `.env.example` for all available settings:

- `SEARCH_ENGINE`: duckduckgo | google | bing | brave
- `LLM_PROVIDER`: openai | anthropic | ollama
- `EMBEDDING_MODEL`: sentence-transformers model or API
- `VECTOR_STORE_TYPE`: faiss | weaviate | pinecone
- `CACHE_DEFAULT_TTL_SECONDS`: Default cache lifetime (7 days)
- `SIMILARITY_THRESHOLD`: Deduplication threshold (0.85)

### Cache Policy

See `config/cache_policy.yml` for cache expiration rules by content type:

- **News**: 2 hours
- **Static docs**: 30 days
- **Academic papers**: 7 days
- **Social media**: 6 hours

---

## Development

### Running Tests

```bash
# Unit tests
pytest tests/unit -v --cov

# Integration tests
pytest tests/integration -v

# E2E tests
pytest tests/e2e -v

# Full test suite with coverage
pytest --cov=backend --cov=search_fetch --cov=ingestion tests/
```

### Code Quality

```bash
# Format code
black . --line-length=100

# Lint
flake8 . --max-line-length=100

# Type checking
mypy backend/
```

---

## API Endpoints

### Query

- `POST /query`: Submit a question
  - Request: `{ "query": "...", "mode": "realtime|cached|hybrid" }`
  - Response: `{ "answer": "...", "sources": [...], "cache_hit": bool }`

### Cache Management

- `GET /cache/status`: Cache statistics
- `DELETE /cache/{url}`: Invalidate specific cache entry
- `POST /cache/refresh`: Trigger background refresh

### History

- `GET /history`: Recent queries
- `GET /history/{id}`: Query details

### Admin

- `GET /admin/stats`: Cache and index statistics
- `POST /admin/cleanup`: Trigger cache cleanup

---

## Roadmap

### Phase 1: Real-Time QA (Week 1-2)

- [ ] Web search integration
- [ ] Page fetching & scraping
- [ ] Text embedding & indexing
- [ ] Document retrieval & answer generation
- [ ] Basic API & frontend

### Phase 2: Persistent Cache (Week 3-4)

- [ ] Database setup (metadata store)
- [ ] Cache manager & TTL logic
- [ ] Hybrid pipeline & decision logic
- [ ] Background cleanup/refresh jobs
- [ ] Cache management UI

### Phase 3: Advanced Features (Week 5-6)

- [ ] Cross-encoder reranking
- [ ] User preferences & sessions
- [ ] Query history & analytics
- [ ] Streaming LLM responses
- [ ] Docker deployment

---

## Contributing

See `CONTRIBUTING.md` for guidelines.

---

## License

MIT License - see `LICENSE` file

---

## Contact

For questions or issues, please open a GitHub issue or contact the maintainers.
