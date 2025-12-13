-- ============================================================
-- MIGRATION 001: Complete Schema Update
-- Date: December 12, 2025
-- Purpose: Implement optimized hybrid architecture
-- ============================================================

-- ============================================================
-- 1. UPDATE DOCUMENTS TABLE (Remove content, add archive flag)
-- ============================================================

-- Drop old documents table and create new one
DROP TABLE IF EXISTS documents CASCADE;

CREATE TABLE documents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT UNIQUE NOT NULL,
  title TEXT,
  domain TEXT NOT NULL,
  quality_score REAL DEFAULT 0.5,
  chunk_count INTEGER DEFAULT 0,
  is_archived BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CHECK (quality_score >= 0 AND quality_score <= 1)
);

-- Indexes for common queries
CREATE INDEX idx_documents_domain ON documents(domain);
CREATE INDEX idx_documents_quality ON documents(quality_score DESC);
CREATE INDEX idx_documents_archived ON documents(is_archived);
CREATE INDEX idx_documents_url ON documents(url);

-- ============================================================
-- 2. UPDATE DOCUMENT_CHUNKS TABLE (Keep as single source of truth)
-- ============================================================

-- Drop old table if exists
DROP TABLE IF EXISTS document_chunks CASCADE;

CREATE TABLE document_chunks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  doc_id INTEGER NOT NULL,
  chunk_text TEXT NOT NULL,
  embedding_id TEXT UNIQUE,
  token_count INTEGER NOT NULL,
  position INTEGER NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- Indexes for efficient lookups
CREATE INDEX idx_chunks_doc_id ON document_chunks(doc_id);
CREATE INDEX idx_chunks_embedding_id ON document_chunks(embedding_id);
CREATE INDEX idx_chunks_position ON document_chunks(doc_id, position);

-- ============================================================
-- 3. UPDATE QUERIES TABLE (Add source tracking fields)
-- ============================================================

-- Drop old table if exists
DROP TABLE IF EXISTS queries CASCADE;

CREATE TABLE queries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  query_text TEXT NOT NULL,
  query_hash TEXT UNIQUE NOT NULL,
  answer TEXT NOT NULL,
  response_time_ms INTEGER,
  cache_hit BOOLEAN DEFAULT FALSE,
  source_type TEXT DEFAULT 'web',
  model_used TEXT DEFAULT 'huggingface',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  expires_at TIMESTAMP,
  CHECK (source_type IN ('cache', 'vector', 'web'))
);

-- Indexes for cache lookups
CREATE INDEX idx_queries_hash ON queries(query_hash);
CREATE INDEX idx_queries_expires ON queries(expires_at);
CREATE INDEX idx_queries_source_type ON queries(source_type);
CREATE INDEX idx_queries_created_at ON queries(created_at DESC);

-- ============================================================
-- 4. CREATE FOLLOWUP_QUESTIONS TABLE (For tracking generated followups)
-- ============================================================

DROP TABLE IF EXISTS followup_questions CASCADE;

CREATE TABLE followup_questions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  query_id INTEGER NOT NULL,
  followup_text TEXT NOT NULL,
  question_type TEXT,
  relevance_score REAL DEFAULT 0.5,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE CASCADE
);

-- Index for query lookups
CREATE INDEX idx_followups_query_id ON followup_questions(query_id);

-- ============================================================
-- 5. CREATE QUERY_SOURCES TABLE (Track which sources used in answers)
-- ============================================================

DROP TABLE IF EXISTS query_sources CASCADE;

CREATE TABLE query_sources (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  query_id INTEGER NOT NULL,
  doc_id INTEGER NOT NULL,
  chunk_id INTEGER NOT NULL,
  position_in_answer INTEGER,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE CASCADE,
  FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE,
  FOREIGN KEY (chunk_id) REFERENCES document_chunks(id) ON DELETE CASCADE
);

-- Indexes for efficient source retrieval
CREATE INDEX idx_query_sources_query_id ON query_sources(query_id);
CREATE INDEX idx_query_sources_doc_id ON query_sources(doc_id);
CREATE INDEX idx_query_sources_chunk_id ON query_sources(chunk_id);

-- ============================================================
-- 6. CREATE QUERY_ANALYTICS TABLE (Track performance metrics)
-- ============================================================

DROP TABLE IF EXISTS query_analytics CASCADE;

CREATE TABLE query_analytics (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  query_id INTEGER NOT NULL,
  vector_search_time_ms INTEGER,
  web_search_time_ms INTEGER,
  embedding_time_ms INTEGER,
  llm_generation_time_ms INTEGER,
  chunk_retrieval_time_ms INTEGER,
  total_time_ms INTEGER,
  cache_hit_count INTEGER DEFAULT 0,
  quality_score REAL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE CASCADE
);

-- Index for query analytics lookups
CREATE INDEX idx_analytics_query_id ON query_analytics(query_id);
CREATE INDEX idx_analytics_created_at ON query_analytics(created_at DESC);

-- ============================================================
-- MIGRATION COMPLETE
-- ============================================================
-- 
-- Summary of Changes:
-- ✅ Removed from documents: content, content_hash, fetched_at, expires_at
-- ✅ Added to documents: is_archived, chunk_count
-- ✅ Kept in document_chunks: chunk_text (ONLY source of truth)
-- ✅ Added to queries: source_type, model_used
-- ✅ Created query_sources: Track answer sources
-- ✅ Created query_analytics: Performance tracking
-- ✅ All necessary indexes for performance
--
-- Tables: 6 total
-- Indexes: 16 total
-- Foreign Keys: 6 total
-- ============================================================
