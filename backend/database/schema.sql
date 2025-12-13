-- OpenWebAnswer Database Schema
-- SQLite schema for caching, analytics, and vector store metadata

-- Documents table: stores fetched documents from web search
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_url TEXT NOT NULL UNIQUE,
    content_hash TEXT NOT NULL UNIQUE,
    title TEXT,
    content TEXT NOT NULL,
    domain TEXT,
    quality_score REAL DEFAULT 0.5,
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Document Chunks table: stores text chunks created from documents
CREATE TABLE IF NOT EXISTS document_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    token_count INTEGER,
    embedding_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    UNIQUE(document_id, chunk_index)
);

-- Queries table: stores cached query responses
CREATE TABLE IF NOT EXISTS queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_text TEXT NOT NULL,
    query_hash TEXT NOT NULL UNIQUE,
    response_text TEXT NOT NULL,
    source_ids JSON,
    response_quality REAL DEFAULT 0.0,
    response_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Query Analytics table: tracks query performance and usage
CREATE TABLE IF NOT EXISTS query_analytics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_hash TEXT NOT NULL UNIQUE,
    search_count INTEGER DEFAULT 1,
    cache_hit_count INTEGER DEFAULT 0,
    avg_response_time REAL DEFAULT 0.0,
    success_rate REAL DEFAULT 1.0,
    last_queried TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (query_hash) REFERENCES queries(query_hash)
);

-- Followup Questions table: stores generated follow-up questions for queries
CREATE TABLE IF NOT EXISTS followup_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id INTEGER NOT NULL,
    followup_text TEXT NOT NULL,
    relevance_score REAL DEFAULT 0.5,
    user_clicked INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE CASCADE
);

-- Indexes for performance optimization
CREATE INDEX IF NOT EXISTS idx_documents_domain ON documents(domain);
CREATE INDEX IF NOT EXISTS idx_documents_expires_at ON documents(expires_at);
CREATE INDEX IF NOT EXISTS idx_documents_quality_score ON documents(quality_score DESC);
CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding_id ON document_chunks(embedding_id);
CREATE INDEX IF NOT EXISTS idx_queries_hash ON queries(query_hash);
CREATE INDEX IF NOT EXISTS idx_queries_expires_at ON queries(expires_at);
CREATE INDEX IF NOT EXISTS idx_query_analytics_hash ON query_analytics(query_hash);
CREATE INDEX IF NOT EXISTS idx_query_analytics_search_count ON query_analytics(search_count DESC);
CREATE INDEX IF NOT EXISTS idx_query_analytics_last_queried ON query_analytics(last_queried DESC);
CREATE INDEX IF NOT EXISTS idx_followup_questions_query_id ON followup_questions(query_id);
CREATE INDEX IF NOT EXISTS idx_followup_questions_user_clicked ON followup_questions(user_clicked);
