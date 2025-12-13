# 📊 Database Schema

Complete SQLite database schema, table relationships, and administration guide for OpenWebAnswer.

## Database Location

```
./storage/metadata/openwebanswer.db
```

Configure in `.env`:
```
DATABASE_URL=sqlite:///./storage/metadata/openwebanswer.db
```

---

## Core Tables

### 1. `documents` - Cached Web Documents (Metadata Only)

Stores fetched web document metadata. Full content moved to document_chunks.

```sql
CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE NOT NULL,             -- Original URL
    title TEXT,                            -- Document title
    domain TEXT,                           -- Extracted domain (e.g., wikipedia.org)
    quality_score REAL DEFAULT 0.5,       -- Quality score 0.0-1.0
    is_archived BOOLEAN DEFAULT 0,        -- Archive old documents
    chunk_count INTEGER DEFAULT 0,        -- Number of chunks
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_domain (domain),
    INDEX idx_quality_score (quality_score)
);
```

**Purpose**: Store document metadata, content is in document_chunks  
**TTL**: 30 days (via cleanup jobs)  
**Deduplication**: Via `url` UNIQUE constraint  
**Design**: 
- Documents table stores metadata only (URL, title, domain, quality score)
- Content is stored in document_chunks table for efficient chunking and retrieval
- Tracks chunk count for monitoring and analytics
- Archive flag enables soft deletes for document lifecycle management

---

### 2. `document_chunks` - Document Text Chunks (Single Source of Truth)

Splits documents into chunks for embedding and semantic search. Contains the actual chunk text.

```sql
CREATE TABLE document_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,              -- FK to documents
    chunk_text TEXT NOT NULL,             -- SINGLE SOURCE OF TRUTH for chunk content
    embedding_id TEXT UNIQUE,             -- Reference ID in FAISS index
    token_count INTEGER DEFAULT 0,        -- Tokens in this chunk
    position INTEGER NOT NULL,            -- Order in document (0-based)
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(doc_id) REFERENCES documents(id) ON DELETE CASCADE,
    INDEX idx_doc_id (doc_id),
    INDEX idx_embedding_id (embedding_id),
    INDEX idx_doc_position (doc_id, position)
);
```

**Purpose**: Store chunked text as single source of truth for chunk content  
**Chunk Size**: ~384-token chunks (configurable)  
**Embedding**: All-MiniLM-L6-v2 (384-dim), stored in FAISS, ID tracked here  
**Note**: This is the single source of truth for chunk_text storage

---

### 3. `queries` - Cached Query Responses          

Stores cached question-answer pairs with source and model tracking.

```sql
CREATE TABLE queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_text TEXT NOT NULL,             -- User's question
    query_hash TEXT UNIQUE NOT NULL,      -- SHA256(query) for fast lookup & deduplication
    answer TEXT NOT NULL,                 -- Generated answer text
    response_time_ms INTEGER,             -- Total response time
    source_type TEXT,                     -- cache|vector|web (tracking answer source)
    model_used TEXT,                      -- huggingface|openai|etc (which LLM was used)
    expires_at DATETIME,                  -- When cache expires (7 days default)
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_query_hash (query_hash),
    INDEX idx_source_type (source_type),
    INDEX idx_expires_at (expires_at)
);
```

**Purpose**: Cache question-answer pairs for instant retrieval  
**TTL**: 7 days (configurable)  
**Lookup**: Fast via `query_hash`  
**Design**: 
- `answer` field contains the generated response text
- `source_type` tracks whether answer came from cache, vector search, or web
- `model_used` tracks which LLM generated the answer
- `response_time_ms` records total response time
- Source mapping uses dedicated query_sources table for detailed tracking

---

### 4. `query_sources` - Query Source Tracking

Maps each query to specific source chunks used in generating the answer.

```sql
CREATE TABLE query_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id INTEGER NOT NULL,            -- FK to queries.id
    doc_id INTEGER NOT NULL,              -- FK to documents.id
    chunk_id INTEGER NOT NULL,            -- FK to document_chunks.id
    position_in_answer INTEGER DEFAULT 0, -- Order position in generated answer
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(query_id) REFERENCES queries(id) ON DELETE CASCADE,
    FOREIGN KEY(doc_id) REFERENCES documents(id),
    FOREIGN KEY(chunk_id) REFERENCES document_chunks(id),
    INDEX idx_query_id (query_id),
    INDEX idx_doc_id (doc_id),
    INDEX idx_chunk_id (chunk_id)
);
```

**Purpose**: Complete source attribution - track exactly which chunks were used in each answer  
**Design**: Enables verification that answers are properly sourced and traceable  
**Position**: Tracks order of sources in the generated answer

---

### 5. `query_analytics` - Query Performance Metrics

Detailed performance metrics per query execution with timing breakdowns.

```sql
CREATE TABLE query_analytics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id INTEGER NOT NULL,            -- FK to queries.id 
    vector_search_time_ms INTEGER,        -- Time for FAISS search
    web_search_time_ms INTEGER,           -- Time for web search
    embedding_time_ms INTEGER,            -- Time for embedding generation
    llm_generation_time_ms INTEGER,       -- Time for LLM answer generation
    chunk_retrieval_time_ms INTEGER,      -- Time to fetch chunks from DB
    total_time_ms INTEGER,                -- Total response time
    cache_hit_count INTEGER DEFAULT 0,    -- Number of cache hits
    quality_score REAL DEFAULT 0.5,       -- Average quality score
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(query_id) REFERENCES queries(id) ON DELETE CASCADE,
    INDEX idx_query_id (query_id),
    INDEX idx_created_at (created_at)
);
```

**Purpose**: Detailed performance metrics for each query execution  
**Key Metrics**: Timing breakdowns for bottleneck identification  
**Tracking**: Uses `query_id` based tracking with per-execution timing detail

---

### 6. `followup_questions` - Related Questions

Stores AI-generated follow-up questions with question type classification.

```sql
CREATE TABLE followup_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id INTEGER NOT NULL,            -- FK to queries.id
    followup_text TEXT NOT NULL,          -- The follow-up question
    question_type TEXT,                   -- expansion|clarification|related|deeper          
    relevance_score REAL DEFAULT 0.8,     -- Relevance score 0.0-1.0
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(query_id) REFERENCES queries(id) ON DELETE CASCADE,
    INDEX idx_query_id (query_id),
    INDEX idx_question_type (question_type),
    INDEX idx_relevance_score (relevance_score)
);
```

**Purpose**: Store AI-generated follow-up questions for user exploration  
**Scoring**: Based on semantic relevance to original query  
**Addition**: `question_type` field for categorization (expansion, clarification, related, deeper)

## Schema Diagram          

```
┌──────────────────────────────┐
│      documents               │
├──────────────────────────────┤
│ id (PK)                      │
│ url (UNIQUE)                 │
│ title                        │
│ domain (Indexed)             │
│ quality_score                │
│ is_archived                  │
│ chunk_count                  │
└──────────────────────────────┘
          │
          │ 1:N          
          │
┌──────────────────────────────┐
│   document_chunks            │
├──────────────────────────────┤
│ id (PK)                      │
│ doc_id (FK)                  │
│ chunk_text (SINGLE SOURCE!)  │
│ embedding_id (→ FAISS)       │
│ token_count                  │
│ position                     │
└──────────────────────────────┘
          │
          │ 1:N
          │
┌──────────────────────────────┐
│    query_sources (NEW!)      │
│                              │
├──────────────────────────────┤
│ id (PK)                      │
│ query_id (FK) ─────┐         │
│ doc_id (FK) ───┐   │         │
│ chunk_id (FK) ─┼─┐ │         │
│ position_in_ans│ │ │         │
└──────────────────────────────┘
                  │ │ │
                  │ │ └──────────────┐
                  │ └────────────────┼──┐
                  │                 │  │
┌──────────────────────────────┐    │  │
│       queries                │    │  │
├──────────────────────────────┤    │  │
│ id (PK) ◄─────────────────────    │  │
│ query_text                   │    │  │
│ query_hash (UNIQUE)          │    │  │
│ answer (renamed)             │    │  │
│ response_time_ms             │    │  │
│ source_type                  │    │  │
│ model_used                   │    │  │
│ expires_at                   │    │  │
└──────────────────────────────┘    │  │
          │                         │  │
          │ 1:N                     │  │
          │                         │  │
┌──────────────────────────────┐    │  │
│   query_analytics            │    │  │
│                              │    │  │
├──────────────────────────────┤    │  │
│ id (PK)                      │    │  │
│ query_id (FK) ◄──────────────┘    │  │
│ vector_search_time_ms        │    │  │
│ web_search_time_ms           │    │  │
│ embedding_time_ms            │    │  │
│ llm_generation_time_ms       │    │  │
│ chunk_retrieval_time_ms      │    │  │
│ total_time_ms                │    │  │
└──────────────────────────────┘    │  │
          │                         │  │
          │ 1:N                     │  │
          │                         │  │
┌──────────────────────────────┐    │  │
│  followup_questions          │    │  │
│                              │    │  │
├──────────────────────────────┤    │  │
│ id (PK)                      │    │  │
│ query_id (FK) ◄──────────────┴────┘  │
│ followup_text                │       │
│ question_type                │       │
│ relevance_score              │       │
└──────────────────────────────┘       │
                                       │
                                       │ FKs point to actual source chunks
                                       │
                           ┌───────────┘
                           │
                  (via query_sources)
```

**Key Relationships**:
1. `documents` → `document_chunks` (1:N) - Metadata to text chunks
2. `queries` → `query_sources` (1:N) - Answer to specific source chunks
3. `query_sources` → `documents` (N:1) - Back reference to source documents
4. `query_sources` → `document_chunks` (N:1) - Specific chunks used
5. `queries` → `query_analytics` (1:N) - One query, multiple execution metrics
6. `queries` → `followup_questions` (1:N) - Answer suggestions

---

## Indexes          

Optimized indexes for fast queries:

```sql
-- Document lookups (Phase 7: removed content_hash index)
CREATE INDEX idx_documents_domain ON documents(domain);
CREATE INDEX idx_documents_quality ON documents(quality_score);

-- Chunk lookups
CREATE INDEX idx_chunks_doc_id ON document_chunks(doc_id);
CREATE INDEX idx_chunks_embedding_id ON document_chunks(embedding_id);
CREATE INDEX idx_chunks_position ON document_chunks(doc_id, position);

-- Query lookups (CRITICAL for performance)
CREATE INDEX idx_queries_hash ON queries(query_hash);
CREATE INDEX idx_queries_source_type ON queries(source_type);  -- Phase 7
CREATE INDEX idx_queries_expires ON queries(expires_at);

-- Query sources lookup (NEW)
CREATE INDEX idx_query_sources_query ON query_sources(query_id);
CREATE INDEX idx_query_sources_doc ON query_sources(doc_id);
CREATE INDEX idx_query_sources_chunk ON query_sources(chunk_id);

-- Analytics queries (changed from query_hash to query_id)
CREATE INDEX idx_analytics_query ON query_analytics(query_id);
CREATE INDEX idx_analytics_created ON query_analytics(created_at DESC);

-- Followup lookups
CREATE INDEX idx_followups_query ON followup_questions(query_id);
CREATE INDEX idx_followups_type ON followup_questions(question_type);  
CREATE INDEX idx_followups_relevance ON followup_questions(relevance_score);
```

---

## Initialization

The database is automatically initialized on first run:

```bash
python -m backend.database.init_db
```

This creates all tables, indexes, and enables foreign keys.

---

## Maintenance

### Backup

```bash
# Simple backup
cp ./storage/metadata/openwebanswer.db ./backup/openwebanswer_$(date +%Y%m%d).db

# With compression
tar czf backup/db_backup_$(date +%Y%m%d).tar.gz ./storage/metadata/openwebanswer.db
```

### Cleanup Expired Records

```sql
-- Delete expired documents (> 30 days)
DELETE FROM documents WHERE expires_at < DATETIME('now');

-- Delete expired queries (> 7 days)
DELETE FROM queries WHERE expires_at < DATETIME('now');
```

### Optimize (Reduce Size)

```sql
VACUUM;
ANALYZE;
```

---

## Queries for Analytics

### Cache Hit Rate

```sql
SELECT 
    SUM(cache_hit_count) as total_cache_hits,
    SUM(search_count) as total_queries,
    ROUND(100.0 * SUM(cache_hit_count) / SUM(search_count), 2) as cache_hit_rate
FROM query_analytics;
```

### Most Popular Queries

```sql
SELECT 
    q.query_text,
    qa.search_count,
    qa.cache_hit_count,
    ROUND(100.0 * qa.cache_hit_count / qa.search_count, 2) as hit_rate,
    ROUND(qa.avg_response_time_ms) as avg_response_ms
FROM queries q
JOIN query_analytics qa ON q.query_hash = qa.query_hash
ORDER BY qa.search_count DESC
LIMIT 10;
```

### Slowest Queries

```sql
SELECT 
    q.query_text,
    qa.avg_response_time_ms,
    qa.search_count,
    qa.cache_hit_count
FROM queries q
JOIN query_analytics qa ON q.query_hash = qa.query_hash
ORDER BY qa.avg_response_time_ms DESC
LIMIT 10;
```

---

## Performance Optimization

### Enable Query Optimization

```sql
-- For better performance on larger databases
PRAGMA query_only = FALSE;
PRAGMA synchronous = NORMAL;  -- vs FULL (safer but slower)
PRAGMA cache_size = 10000;    -- More memory for caching
PRAGMA temp_store = MEMORY;   -- Faster sorting/grouping
```

### Monitor Database Size

```bash
# Check database file size
ls -lh ./storage/metadata/openwebanswer.db

# Monitor growth
du -sh ./storage/metadata/
```

---

## Troubleshooting

### "database is locked"

**Cause**: Multiple processes accessing database simultaneously  
**Solution**: 
- Close other Python/editor processes
- Increase timeout in config: `SQLALCHEMY_POOL_TIMEOUT=20`

### "no such table"

**Cause**: Database not initialized  
**Solution**: Run `python -m backend.database.init_db`

### Slow queries

**Cause**: Missing indexes or too much data  
**Solution**: 
- Run `VACUUM` and `ANALYZE`
- Check `PRAGMA stats`
- Archive old records

---

**Last Updated**: December 13, 2025 
