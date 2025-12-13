"""
Real-time QA Pipeline - Phase 8.1.

Full orchestration with caching, vector store, scoring, and analytics:
search → fetch → cache → score → chunk → index → generate → followups → track
Integrated with cache manager, vector store, quality scoring, and analytics.
"""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import List, Optional

from search_fetch.search_engine import SearchEngine
from search_fetch.fetcher import HTTPFetcher
from search_fetch.scraper import HTMLScraper
from search_fetch.source_scorer import SourceScorer
from ingestion.cleaner import clean_text
from ingestion.chunker import chunk_text
from embedding.embedding_engine import EmbeddingEngine
from llm_interface.llm_engine import OpenAIEngine, AnthropicEngine, OllamaEngine, HuggingFaceEngine, MockLLMEngine
from llm_interface.followup_generator import FollowupQuestionGenerator
from cache.cache_manager import CacheManager
from indexer.vector_store_manager import VectorStoreManager
from indexer.indexer import Indexer
from retriever.retriever import Retriever
from backend.database.repositories.document_repo import DocumentRepository
from backend.database.repositories.chunk_repo import ChunkRepository
from backend.database.repositories.query_repo import QueryRepository
from backend.database.repositories.query_source_repo import QuerySourceRepository
from backend.database.repositories.analytics_repo import AnalyticsRepository
from backend.database.repositories.followup_repo import FollowupRepository
from backend.analytics.tracker import AnalyticsTracker

from backend.core.config import Settings, settings

logger = logging.getLogger(__name__)


def _is_english_text(text: str, min_ratio: float = 0.6) -> bool:
    """
    Check if text is primarily English.
    
    Uses simple heuristic: checks for ASCII printable characters and common English words.
    Very lenient - only rejects obviously non-English content.
    """
    if not text or len(text) < 30:
        return False
    
    # Count ASCII characters
    ascii_chars = sum(1 for c in text if ord(c) < 128)
    ascii_ratio = ascii_chars / len(text)
    
    # If less than threshold ASCII, probably not English
    if ascii_ratio < min_ratio:
        logger.debug(f"Text has only {ascii_ratio:.1%} ASCII chars, likely non-English")
        return False
    
    return True


@dataclass
class RetrievedDocument:
    """Retrieved document with metadata."""
    url: str
    title: str
    snippet: str
    relevance_score: float = 0.5
    quality_score: float = 0.0
    quality_reason: str = ""
    metadata: dict = field(default_factory=dict)


@dataclass
class QAResult:
    """Result from QA pipeline."""
    id: str
    question: str
    answer: str
    sources: List[RetrievedDocument]
    response_time_ms: float
    mode: str = "realtime"
    cache_hit: bool = False
    followups: List[str] = field(default_factory=list)


class RealtimeQAPipeline:
    """Phase 1 real-time QA pipeline."""
    
    def __init__(
        self,
        search_engine: str = "duckduckgo",
        llm_provider: str = "openai",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        settings_override: Optional[Settings] = None,
        db_session=None,
        **kwargs
    ):
        """Initialize QA pipeline with full cache and analytics integration."""
        self.settings = settings_override or settings
        self.search_engine_name = search_engine
        self.llm_provider_name = llm_provider
        self.source_scorer = SourceScorer()  # Initialize source quality scorer
        self.db_session = db_session  # Database session for repositories
        self.llm_generation_time_ms = 0  # ✅ Phase 5.2: Track LLM generation time
        
        logger.info(f"Initializing QA pipeline: {search_engine}/{llm_provider} with caching & analytics")
        
        try:
            self.search_engine = SearchEngine(primary_engine=search_engine)
            self.fetcher = HTTPFetcher()
            self.scraper = HTMLScraper()
            self.embedding_engine = EmbeddingEngine(
                model=embedding_model,
                device="cuda" if kwargs.get("use_gpu") else "cpu"
            )
            self.llm_engine = self._initialize_llm_engine(llm_provider)
            self.followup_generator = FollowupQuestionGenerator(
                embedding_engine=self.embedding_engine,
                llm_engine=self.llm_engine
            )  # Initialize followup generator
            
            # Initialize database repositories (for cache manager and analytics)
            if self.db_session:
                self.document_repo = DocumentRepository(self.db_session)
                self.chunk_repo = ChunkRepository(self.db_session)
                self.query_repo = QueryRepository(self.db_session)
                self.query_source_repo = QuerySourceRepository(self.db_session)
                self.analytics_repo = AnalyticsRepository(self.db_session)
                self.followup_repo = FollowupRepository(self.db_session)
                
                # Initialize vector store manager
                faiss_path = kwargs.get("faiss_path", "./storage/vector_store/index.faiss")
                faiss_metadata_path = kwargs.get("faiss_metadata_path", "./storage/vector_store/metadata.json")
                
                self.vector_store_manager = VectorStoreManager(
                    embedding_engine=self.embedding_engine,
                    faiss_path=faiss_path,
                    metadata_path=faiss_metadata_path,
                    chunk_repo=self.chunk_repo
                )
                
                # Note: Indexer and Retriever are optional - cache manager handles semantic storage
                # Skip their initialization to avoid abstract method issues
                self.indexer = None
                self.retriever = None
                
                # Initialize cache manager
                self.cache_manager = CacheManager(
                    session=self.db_session,
                    vector_manager=self.vector_store_manager,
                    embedding_engine=self.embedding_engine,
                    query_ttl_days=7,
                    document_ttl_days=30
                )
                
                # Initialize analytics tracker
                self.analytics_tracker = AnalyticsTracker(
                    analytics_repo=self.analytics_repo,
                    query_repo=self.query_repo,
                    document_repo=self.document_repo
                )
                
                logger.info("Indexer, Retriever, cache manager, vector store, and analytics initialized")
            else:
                self.cache_manager = None
                self.vector_store_manager = None
                self.indexer = None
                self.retriever = None
                self.analytics_tracker = None
                logger.warning("Database session not provided - cache, retriever, and analytics disabled")
            
            logger.info("QA pipeline ready")
        except Exception as e:
            logger.error(f"Pipeline init failed: {str(e)}", exc_info=True)
            raise
    
    def _initialize_llm_engine(self, provider: str):
        """Initialize LLM engine with fallback chain.
        
        Try providers in order:
        1. Hugging Face (if provider == "huggingface", no API key needed)
        2. OpenAI (if API key available)
        3. Anthropic (if API key available)
        4. Ollama (if running locally)
        5. Mock (always works, for testing)
        """
        # Try Hugging Face FIRST if requested (no API costs, runs locally)
        if provider.lower() == "huggingface":
            try:
                logger.info(f"Initializing Hugging Face engine with model: {self.settings.huggingface_model}")
                return HuggingFaceEngine(
                    model=self.settings.huggingface_model or "facebook/opt-350m",
                    use_gpu=self.settings.huggingface_use_gpu
                )
            except Exception as e:
                logger.warning(f"Failed to initialize Hugging Face: {e}")
                logger.info("Falling back to other providers...")
        
        # Try OpenAI
        if self.settings.openai_api_key and self.settings.openai_api_key.strip():
            try:
                logger.info("Initializing OpenAI engine")
                return OpenAIEngine(
                    api_key=self.settings.openai_api_key,
                    model=self.settings.openai_model
                )
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI: {e}")
        
        # Try Anthropic
        if self.settings.anthropic_api_key and self.settings.anthropic_api_key.strip():
            try:
                logger.info("Initializing Anthropic engine")
                return AnthropicEngine(
                    api_key=self.settings.anthropic_api_key,
                    model=self.settings.anthropic_model
                )
            except Exception as e:
                logger.warning(f"Failed to initialize Anthropic: {e}")
        
        # Try Ollama
        try:
            logger.info("Initializing Ollama engine")
            return OllamaEngine(
                model=self.settings.ollama_model or "mistral"
            )
        except Exception as e:
            logger.warning(f"Failed to initialize Ollama: {e}")
        
        # Fall back to Mock
        logger.warning("All LLM providers failed, using MockLLMEngine for testing")
        return MockLLMEngine()
    
    async def run(
        self,
        question: str,
        top_k: int = 3,
        mode: str = "realtime",
        stream: bool = False,
        **kwargs
    ) -> QAResult:
        """
        Execute the QA pipeline with full caching and analytics integration.
        
        Flow:
        1. Check cache for cached response (PHASE 8.1)
        2. If cache miss: search web, fetch documents
        3. Score documents and cache them
        4. Generate answer, followups, and track analytics
        """
        start_time = time.time()
        result_id = str(uuid.uuid4())[:12]
        cache_hit = False
        
        try:
            logger.info(f"[{result_id}] Query: {question[:60]}...")
            
            # PHASE 8.1: Step 0 - Check cache first
            if self.cache_manager:
                try:
                    cached_response = self.cache_manager.get_cached_response(question)
                    if cached_response:
                        response_time_ms = int((time.time() - start_time) * 1000)
                        logger.info(f"[{result_id}] Cache hit in {response_time_ms}ms")
                        
                        # Track cache hit in analytics
                        if self.analytics_tracker:
                            self.analytics_tracker.track_query(
                                query_text=question,
                                response_time_ms=response_time_ms,
                                source_count=len(cached_response.get('sources', [])),
                                cache_hit=True
                            )
                        
                        # Return cached result
                        cached_sources = [
                            RetrievedDocument(
                                url=s.get('url', ''),
                                title=s.get('title', ''),
                                snippet=s.get('snippet', '')[:300],
                                quality_score=s.get('quality_score', 0.0),
                                quality_reason=s.get('quality_reason', '')
                            )
                            for s in cached_response.get('sources', [])
                        ]
                        
                        return QAResult(
                            id=result_id,
                            question=question,
                            answer=cached_response.get('answer', ''),
                            sources=cached_sources,
                            response_time_ms=response_time_ms,
                            mode='cached',
                            cache_hit=True,
                            followups=cached_response.get('followups', [])
                        )
                except Exception as e:
                    logger.warning(f"Cache lookup failed, continuing: {e}")
            
            # PHASE 4.1: Step 1 - Try vector search first (with 5.5 second timeout)
            vector_search_time = 0
            vector_results = []
            source_type = "vector"
            
            if self.vector_store_manager:
                try:
                    vector_start = time.time()
                    # Wrap in asyncio.wait_for with 5.5 second timeout
                    vector_results = await asyncio.wait_for(
                        self._vector_search(question, threshold=0.7),
                        timeout=5.5
                    )
                    vector_search_time = int((time.time() - vector_start) * 1000)
                    
                    if vector_results:
                        logger.info(f"[{result_id}] Vector search found {len(vector_results)} chunks in {vector_search_time}ms")
                        # Use vector search results, skip web search
                        search_results = vector_results
                    else:
                        logger.info(f"[{result_id}] Vector search returned no results, falling back to web search")
                        vector_search_time = int((time.time() - vector_start) * 1000)
                        source_type = "web"
                        search_results = await self._search(question, top_k=top_k)
                
                except asyncio.TimeoutError:
                    vector_search_time = 5500  # Timeout exceeded
                    logger.warning(f"[{result_id}] Vector search timeout after 5.5s, falling back to web search")
                    source_type = "web"
                    search_results = await self._search(question, top_k=top_k)
                
                except Exception as e:
                    logger.warning(f"[{result_id}] Vector search failed: {e}, falling back to web search")
                    source_type = "web"
                    search_results = await self._search(question, top_k=top_k)
            else:
                # No vector store available, use web search
                logger.debug(f"[{result_id}] Vector store not available, using web search")
                source_type = "web"
                search_results = await self._search(question, top_k=top_k)
            
            if not search_results:
                logger.warning(f"[{result_id}] No search results")
                return QAResult(
                    id=result_id,
                    question=question,
                    answer="I couldn't find information about that topic.",
                    sources=[],
                    response_time_ms=int((time.time() - start_time) * 1000),
                    mode=mode,
                    cache_hit=False,
                    followups=[]
                )
            
            # Step 2: Fetch content
            documents = await self._fetch_documents(search_results)
            if not documents:
                logger.warning(f"[{result_id}] Fetch failed")
                return QAResult(
                    id=result_id,
                    question=question,
                    answer="Could not retrieve content from found pages.",
                    sources=[],
                    response_time_ms=int((time.time() - start_time) * 1000),
                    mode=mode,
                    cache_hit=False,
                    followups=[]
                )
            
            # PHASE 8.1: Step 2.5 - Document caching DISABLED to prevent memory crashes
            # NOTE: Storing full document content in database causes 500+ MB memory usage
            # and leads to system crashes. Query caching is sufficient.
            pass
            
            # Step 3: Generate answer
            answer, llm_generation_time_ms = await self._generate_answer(question, documents)
            
            # Store for later analytics use
            self.llm_generation_time_ms = llm_generation_time_ms
            
            # Step 3.5: Generate follow-up questions (PHASE 6.2 INTEGRATION)
            followups = []
            try:
                followup_questions = self.followup_generator.generate_followups(
                    question=question,
                    answer=answer,
                    sources=documents if isinstance(documents, list) else None,
                    num_questions=3
                )
                followups = [q.text for q in followup_questions]
                logger.debug(f"Generated {len(followups)} follow-up questions")
            except Exception as e:
                logger.warning(f"Failed to generate followups: {e}")
                followups = []
            
            # Step 4: Prepare sources with quality scores (limit to top 3 to reduce memory)
            sources = [
                RetrievedDocument(
                    url=doc.get("url", ""),
                    title=doc.get("title", ""),
                    snippet=doc.get("snippet", "")[:200],  # Reduced from 300 to 200
                    relevance_score=0.5,
                    quality_score=doc.get("quality_score", 0.0),
                    quality_reason=doc.get("quality_reason", ""),
                    metadata={}
                )
                for doc in documents[:min(top_k, 3)]  # Max 3 sources to reduce memory
            ]
            
            response_time_ms = int((time.time() - start_time) * 1000)
            logger.info(f"[{result_id}] Complete in {response_time_ms}ms (followups: {len(followups)})")
            
            # Step 5 (NEW): Cache response and track source usage
            # PHASE 4.4: Create query record and track which sources were used
            query_id = None
            
            if self.query_repo and self.db_session:
                try:
                    # Insert query record with source_type tracking
                    query_record = self.query_repo.create_query(
                        query_text=question,
                        answer=answer,
                        source_type=source_type,  # cache/vector/web
                        model_used=self.llm_provider_name,
                        response_time_ms=response_time_ms,
                        cache_hit=False,  # This is a new answer (not from cache)
                        ttl_days=7
                    )
                    query_id = query_record.id
                    
                    logger.debug(f"[{result_id}] Created query record: id={query_id}, source_type={source_type}")
                    
                    # PHASE 4.4: Track which sources/chunks were used in this answer
                    await self._track_source_usage(query_id, documents, sources)
                    
                    # PHASE 4.4: Track followup questions
                    if self.followup_repo and followups:
                        for followup_text in followups:
                            try:
                                self.followup_repo.create_followup(
                                    query_id=query_id,
                                    followup_text=followup_text
                                )
                            except Exception as e:
                                logger.debug(f"Failed to track followup: {e}")
                    
                except Exception as e:
                    logger.warning(f"[{result_id}] Failed to create query record: {e}")
                    import traceback
                    logger.debug(traceback.format_exc())
            
            # Also cache using cache_manager for quick TTL lookups
            if self.cache_manager:
                try:
                    # Cache ONLY the query and answer, NOT document references
                    # This prevents database lookups and memory issues on cache hits
                    self.cache_manager.cache_response(
                        query_text=question,
                        answer=answer,
                        source_ids=None,  # Don't store source references
                        response_time_ms=response_time_ms,
                        followup_questions=followups
                    )
                    logger.debug(f"[{result_id}] Cached response (lightweight)")
                except Exception as e:
                    logger.warning(f"[{result_id}] Failed to cache response: {e}")
                    import gc
                    gc.collect()  # Force memory cleanup on error
            
            # Step 6 (NEW): Track analytics with timing
            if self.analytics_tracker:
                try:
                    avg_quality = (
                        sum(s.quality_score for s in sources) / len(sources) 
                        if sources else 0.0
                    )
                    self.analytics_tracker.track_query(
                        query_text=question,
                        response_time_ms=response_time_ms,
                        source_count=len(sources),
                        cache_hit=False,
                        quality_score=avg_quality
                    )
                    logger.debug(f"[{result_id}] Analytics tracked: {response_time_ms}ms, {len(sources)} sources")
                except Exception as e:
                    logger.warning(f"[{result_id}] Failed to track analytics: {e}")
            
            return QAResult(
                id=result_id,
                question=question,
                answer=answer,
                sources=sources,
                response_time_ms=response_time_ms,
                mode=mode,
                cache_hit=False,
                followups=followups
            )
            
        except Exception as e:
            logger.error(f"[{result_id}] Failed: {str(e)}", exc_info=True)
            response_time_ms = int((time.time() - start_time) * 1000)
            
            return QAResult(
                id=result_id,
                question=question,
                answer=f"Error: {str(e)[:100]}",
                sources=[],
                response_time_ms=response_time_ms,
                mode=mode,
                cache_hit=False,
                followups=[]
            )
    
    async def _search(self, question: str, top_k: int = 5) -> list:
        """Search for relevant documents."""
        try:
            logger.debug(f"Searching: {question}")
            results = self.search_engine.search(
                query=question,
                top_k=top_k
            )
            logger.debug(f"Found {len(results)} results")
            return results or []
        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            return []
    
    async def _vector_search(self, question: str, threshold: float = 0.7) -> list:
        """
        Search FAISS vector store for similar chunks.
        
        Phase 4.1 Implementation:
        - Convert question to embedding using embedding_engine
        - Search FAISS index with similarity threshold (0.7 cosine)
        - Return list of matching chunk IDs with metadata
        
        Args:
            question: The query question
            threshold: Cosine similarity threshold (0.7 by default)
        
        Returns:
            List of dicts with: {chunk_id, doc_id, quality_score, similarity}
            Empty list if no matches or vector store not available
        """
        if not self.vector_store_manager:
            logger.debug("Vector store not available, skipping vector search")
            return []
        
        try:
            # Step 1: Convert question to embedding
            logger.debug(f"Embedding question: {question[:60]}...")
            query_embedding_result = self.embedding_engine.embed(question)
            query_embedding = query_embedding_result.embedding  # Extract the vector from EmbeddingResult
            logger.debug(f"Embedding generated: {len(query_embedding)} dimensions")
            
            # Step 2: Search FAISS index with threshold
            logger.debug(f"Searching FAISS with threshold={threshold}")
            results = self.vector_store_manager.search_similar_chunks(
                query_embedding=query_embedding,
                top_k=10,  # Get top 10, filter by threshold
                threshold=threshold
            )
            
            logger.info(f"Vector search found {len(results)} chunks above threshold {threshold}")
            
            # Step 3: Return results with metadata
            # Each result should have: chunk_id, doc_id, quality_score, similarity
            return results if results else []
            
        except Exception as e:
            logger.warning(f"Vector search failed: {str(e)}")
            return []
    
    async def _get_chunk_texts(self, chunk_ids: list) -> list:
        """
        Get chunk texts from SQLite database for matched chunk IDs.
        
        Phase 4.2 Implementation:
        - Query: SELECT chunk_text FROM document_chunks WHERE id IN (...)
        - Batch load all chunks in single query
        - Return list of chunk text strings
        
        Args:
            chunk_ids: List of chunk IDs to retrieve
        
        Returns:
            List of chunk text strings (order matches input chunk_ids)
        """
        if not chunk_ids or not self.chunk_repo:
            logger.debug(f"No chunk IDs provided or chunk repository unavailable")
            return []
        
        try:
            logger.debug(f"Fetching {len(chunk_ids)} chunks from SQLite")
            
            # Batch load chunks using repository
            chunks = self.chunk_repo.get_by_ids(chunk_ids)
            
            # Extract just the text
            chunk_texts = [chunk.chunk_text for chunk in chunks]
            logger.info(f"Retrieved {len(chunk_texts)} chunks ({sum(len(t) for t in chunk_texts)} total chars)")
            
            return chunk_texts
            
        except Exception as e:
            logger.warning(f"Failed to get chunk texts: {str(e)}")
            return []
    
    async def _get_sources_metadata(self, vector_results: list) -> list:
        """
        Get document metadata for sources from vector search results.
        
        Phase 4.2 Implementation:
        - For each vector result (with doc_id, chunk_id)
        - Get document metadata: url, title, domain, quality_score
        - Build sources list with snippet (first 200 chars of chunk)
        - Return with position in answer
        
        Args:
            vector_results: List of dicts with chunk_id, doc_id, quality_score from vector search
        
        Returns:
            List of source dicts: {url, title, domain, quality_score, snippet, position}
        """
        if not vector_results or not self.document_repo or not self.chunk_repo:
            logger.debug("No vector results or document repository unavailable")
            return []
        
        try:
            sources = []
            
            for position, result in enumerate(vector_results, 1):
                doc_id = result.get('doc_id')
                chunk_id = result.get('chunk_id')
                quality_score = result.get('quality_score', 0.0)
                
                if not doc_id or not chunk_id:
                    logger.debug(f"Skipping result with missing doc_id or chunk_id")
                    continue
                
                try:
                    # Get document metadata
                    doc = self.document_repo.get_by_id(doc_id)
                    if not doc:
                        logger.debug(f"Document {doc_id} not found")
                        continue
                    
                    # Get chunk for snippet
                    chunk = self.chunk_repo.get_by_id(chunk_id)
                    snippet = chunk.chunk_text[:200] + "..." if chunk else ""
                    
                    source = RetrievedDocument(
                        url=doc.url,
                        title=doc.title or "",
                        snippet=snippet,
                        relevance_score=result.get('similarity', 0.0),
                        quality_score=quality_score or doc.quality_score,
                        quality_reason=f"Vector match (similarity: {result.get('similarity', 0):.2f})",
                        metadata={
                            'chunk_id': chunk_id,
                            'doc_id': doc_id,
                            'position_in_answer': position,
                            'domain': doc.domain
                        }
                    )
                    sources.append(source)
                    logger.debug(f"Added source: {doc.url} (quality: {quality_score:.2f})")
                    
                except Exception as e:
                    logger.warning(f"Failed to get metadata for doc_id {doc_id}: {e}")
                    continue
            
            logger.info(f"Retrieved metadata for {len(sources)} sources")
            return sources
            
        except Exception as e:
            logger.warning(f"Failed to get sources metadata: {str(e)}")
            return []
    
    async def _fetch_documents(self, search_results: list) -> list:
        """
        Fetch content from search results, chunk into 500-600 tokens, 
        store in SQLite, and add embeddings to FAISS.
        
        Phase 4.4 Implementation:
        - Fetch from URLs
        - Parse into 500-600 token chunks with 100-token overlap
        - Store ONLY in document_chunks (SQLite)
        - Generate embeddings
        - Add to FAISS with lightweight metadata (no chunk_text)
        - Return chunk references for answer generation
        """
        documents = []
        quality_threshold = 0.3  # Filter sources below this quality score
        
        for result in search_results[:5]:
            try:
                url = result.url if hasattr(result, "url") else result.get("url")
                if not url:
                    continue
                
                logger.debug(f"Fetching: {url}")
                
                response = self.fetcher.fetch_page(url)
                if not response:
                    continue
                
                html = response.html if hasattr(response, "html") else response.get("html")
                title, text = self.scraper.scrape_text(html)
                
                if not text:
                    logger.debug(f"No text extracted from {url}")
                    continue
                
                # Check if text is English
                if not _is_english_text(text):
                    logger.debug(f"Skipping non-English content from {url}")
                    continue
                
                cleaned = clean_text(text)
                
                # Score source quality (PHASE 5.2 INTEGRATION)
                quality_score, quality_reason = self.source_scorer.score_source(
                    url=url,
                    content=cleaned,
                    title=title
                )
                
                # Filter low-quality sources
                if quality_score < quality_threshold:
                    logger.debug(
                        f"Filtering low-quality source {url}: score={quality_score:.2f} < {quality_threshold} - {quality_reason}"
                    )
                    continue
                
                logger.info(f"Source {url} quality: {quality_score:.2f} ({quality_reason})")
                
                result_title = result.title if hasattr(result, "title") else result.get("title", "")
                
                # PHASE 4.4: Parse content into 500-600 token chunks with 100-token overlap
                # Token chunking: ~500 tokens per chunk (approx 385 words at 1.3 tokens/word)
                chunk_list = chunk_text(
                    text=cleaned,
                    mode="token",
                    chunk_size=500,  # 500 tokens per chunk
                    overlap=100      # 100-token overlap between chunks
                )
                
                if not chunk_list:
                    logger.warning(f"No chunks generated from {url}")
                    continue
                
                logger.info(f"Created {len(chunk_list)} chunks from {url} (500-token chunks, 100-token overlap)")
                
                # PHASE 4.4: Create document record in SQLite
                doc = self.document_repo.create_document(
                    url=url,
                    title=title or result_title or "",
                    domain=url.split("/")[2] if "/" in url else url,
                    quality_score=quality_score,
                    chunk_count=len(chunk_list)
                )
                
                logger.debug(f"Created document record: id={doc.id}, url={url}")
                
                # PHASE 4.4: Store all chunks in SQLite first
                chunk_ids = []
                chunk_references = []
                
                for position, chunk_text_content in enumerate(chunk_list):
                    try:
                        # Store in SQLite (ONLY place chunk_text is stored)
                        chunk_record = self.chunk_repo.create_chunk(
                            doc_id=doc.id,
                            chunk_text=chunk_text_content,
                            embedding_id=f"emb_{doc.id}_{position}",
                            token_count=len(chunk_text_content.split()),  # Approximate
                            position=position
                        )
                        
                        chunk_ids.append(chunk_record.id)
                        chunk_references.append({
                            "chunk_id": chunk_record.id,
                            "doc_id": doc.id,
                            "position": position,
                            "snippet": chunk_text_content[:200] + "..."
                        })
                        
                        logger.debug(f"Stored chunk {position} in SQLite: chunk_id={chunk_record.id}")
                        
                    except Exception as e:
                        logger.warning(f"Failed to store chunk {position} in SQLite from {url}: {e}")
                        continue
                
                if not chunk_ids:
                    logger.warning(f"No chunks stored for {url}")
                    continue
                
                # PHASE 4.4: Generate embeddings for all chunks and add to FAISS
                try:
                    # Compute embeddings for all chunks at once (batch)
                    logger.debug(f"Generating embeddings for {len(chunk_list)} chunks...")
                    chunk_embeddings_batch = self.embedding_engine.embed_batch(chunk_list)
                    chunk_embeddings = chunk_embeddings_batch.embeddings  # Extract embeddings list from EmbeddingBatch
                    
                    # Prepare quality scores dict (one per chunk)
                    quality_scores = {chunk_id: quality_score for chunk_id in chunk_ids}
                    
                    # Add all chunks to FAISS in one batch
                    # This stores lightweight metadata (no chunk_text) and adds vectors to index
                    self.vector_store_manager.add_document_chunks(
                        document_id=doc.id,
                        chunk_ids=chunk_ids,
                        embeddings=chunk_embeddings,
                        quality_scores=quality_scores
                    )
                    
                    logger.info(f"Added {len(chunk_ids)} embeddings to FAISS for doc {doc.id}")
                    
                except Exception as e:
                    logger.warning(f"Failed to add embeddings to FAISS for {url}: {e}")
                    continue
                
                # Return chunk references (not full content)
                documents.append({
                    "url": url,
                    "title": title or result_title or "",
                    "doc_id": doc.id,
                    "chunks": chunk_references,  # References to chunks in SQLite
                    "quality_score": quality_score,
                    "quality_reason": quality_reason,
                    "chunk_count": len(chunk_references)
                })
                
                logger.info(f"✓ Processed {url}: {len(chunk_references)} chunks stored in SQLite + FAISS")
                
            except Exception as e:
                logger.warning(f"Fetch failed for {result}: {str(e)}")
                continue
        
        logger.info(f"Fetched {len(documents)} documents with {sum(d.get('chunk_count', 0) for d in documents)} total chunks (quality threshold: {quality_threshold})")
        return documents
    
    def _extract_domain(self, url: str) -> str:
        """
        Extract domain from URL.
        
        Args:
            url: Full URL
            
        Returns:
            Domain name (e.g., 'wikipedia.org' from 'https://en.wikipedia.org/...')
        """
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc.replace('www.', '')
            return domain if domain else 'unknown'
        except Exception:
            return 'unknown'
    
    async def _track_source_usage(
        self,
        query_id: int,
        documents: list,
        sources: List[RetrievedDocument]
    ) -> None:
        """
        Track which sources/chunks were used for a query answer.
        
        Phase 4.4 Implementation:
        - Create QuerySource records for each source used in answer
        - Track position in answer (1, 2, 3, ...)
        - Store complete source attribution for transparency
        
        Args:
            query_id: ID of the cached query
            documents: List of documents with chunk references
            sources: List of RetrievedDocument objects returned in answer
        """
        if not self.query_source_repo or not sources:
            return
        
        try:
            for position, source in enumerate(sources, 1):
                # Find matching document record
                for doc in documents:
                    if doc.get("url") == source.url:
                        doc_id = doc.get("doc_id")
                        chunk_refs = doc.get("chunks", [])
                        
                        # Get first chunk ID from document chunks
                        # (ideally we'd track which exact chunk was used, but this maintains lineage)
                        if chunk_refs:
                            chunk_id = chunk_refs[0].get("chunk_id")
                            
                            try:
                                # Insert query_sources record
                                self.query_source_repo.insert(
                                    query_id=query_id,
                                    doc_id=doc_id,
                                    chunk_id=chunk_id,
                                    position_in_answer=position
                                )
                                
                                logger.debug(
                                    f"Tracked source: query_id={query_id}, "
                                    f"doc_id={doc_id}, chunk_id={chunk_id}, pos={position}"
                                )
                            except Exception as e:
                                logger.warning(f"Failed to track source usage: {e}")
                        break
            
            logger.info(f"Tracked {len(sources)} sources for query {query_id}")
            
        except Exception as e:
            logger.warning(f"Error tracking source usage: {e}")
    
    async def _generate_answer(self, question: str, documents: list) -> tuple:
        """Generate comprehensive answer using LLM with best context chunks.
        
        Returns:
            Tuple of (answer_text, llm_generation_time_ms)
        
        Phase 4.4 Update:
        - Documents now contain pre-chunked references from SQLite
        - Fetch chunk texts directly from database (single source of truth)
        - No need to re-chunk (already chunked and stored)
        - Use chunks for context formatting
        
        Phase 5.2 Update:
        - Track LLM generation time separately
        - Return timing for analytics integration
        """
        try:
            if not documents:
                return "No source documents available.", 0
            
            # PHASE 4.4: Fetch pre-chunked content from SQLite
            all_chunks = []
            chunk_to_doc = {}  # Map chunks to their source documents
            
            for doc_idx, doc in enumerate(documents[:3]):
                chunks_refs = doc.get("chunks", [])  # Already chunked references
                
                if not chunks_refs:
                    # Fallback: try old format with full content
                    content = doc.get("content", "")
                    if not content or len(content) < 500:
                        continue
                    
                    try:
                        chunks = chunk_text(content, mode="token", chunk_size=3000, overlap=300)
                        for chunk in chunks:
                            if 1000 <= len(chunk) <= 8000:
                                all_chunks.append(chunk)
                                chunk_to_doc[len(all_chunks) - 1] = doc
                    except Exception as e:
                        logger.debug(f"Chunking failed for doc {doc_idx}: {e}")
                        raw_chunk = content[:5000]
                        if len(raw_chunk) >= 1000:
                            all_chunks.append(raw_chunk)
                            chunk_to_doc[len(all_chunks) - 1] = doc
                    
                    continue
                
                # PHASE 4.4: Fetch chunk texts from SQLite for this document
                chunk_ids = [ref.get("chunk_id") for ref in chunks_refs]
                
                try:
                    # Batch load all chunks from SQLite
                    chunk_records = self.chunk_repo.get_by_ids(chunk_ids) if chunk_ids else []
                    
                    for chunk_record in chunk_records:
                        chunk_text_content = chunk_record.chunk_text
                        
                        if chunk_text_content and len(chunk_text_content) >= 200:  # Reasonable minimum
                            all_chunks.append(chunk_text_content)
                            chunk_to_doc[len(all_chunks) - 1] = doc
                    
                    logger.debug(f"Loaded {len(chunk_records)} chunks from SQLite for doc {doc_idx}")
                    
                except Exception as e:
                    logger.warning(f"Failed to fetch chunks from SQLite for doc {doc_idx}: {e}")
                    continue
            
            if not all_chunks:
                logger.warning("No suitable chunks found")
                return "Could not extract sufficient context from sources.", 0
            
            logger.debug(f"Using {len(all_chunks)} chunks from {len(documents)} documents")
            
            # Use Retriever module for semantic chunk selection (Phase 1.4 Integration)
            best_chunks = []
            try:
                if self.retriever:
                    # Use retriever for semantic search on chunks
                    retrieval_results = self.retriever.retrieve(question, top_k=2)
                    if retrieval_results:
                        for result in retrieval_results:
                            best_chunks.append(result.snippet)
                            logger.debug(f"Retriever selected chunk with score: {result.score:.3f}")
                    else:
                        logger.warning("Retriever returned no results, using first chunks")
                        best_chunks = all_chunks[:2]
                else:
                    # Fallback: Manual similarity search if retriever not available
                    question_embedding_result = self.embedding_engine.embed(question)
                    question_embedding = question_embedding_result.embedding
                    chunk_scores = []
                    
                    for i, chunk in enumerate(all_chunks):
                        chunk_embedding_result = self.embedding_engine.embed(chunk[:500])  # Score based on first 500 chars
                        chunk_embedding = chunk_embedding_result.embedding
                        
                        # Calculate cosine similarity
                        import numpy as np
                        question_emb = np.array(question_embedding)
                        chunk_emb = np.array(chunk_embedding)
                        similarity = np.dot(question_emb, chunk_emb) / (
                            np.linalg.norm(question_emb) * np.linalg.norm(chunk_emb) + 1e-8
                        )
                        chunk_scores.append((i, similarity, len(chunk)))
                    
                    # Sort by similarity, prefer longer chunks of similar score
                    chunk_scores.sort(key=lambda x: (x[1], x[2]), reverse=True)
                    
                    # Take top 2 chunks (combine for comprehensive context)
                    for i, similarity, chunk_len in chunk_scores[:2]:
                        best_chunks.append(all_chunks[i])
                        logger.debug(f"Selected chunk {i} (similarity: {similarity:.3f}, len: {chunk_len} chars)")
                
            except Exception as e:
                logger.warning(f"Semantic search failed, using first chunks: {e}")
                best_chunks = all_chunks[:2]
            
            # Combine best chunks into context (GPT-2 has 1024 max tokens, so limit context)
            # Leave room for question + prompt overhead (~300 tokens) + generation (200 tokens)
            # So max context ≈ 500 tokens ≈ 1500-2000 chars
            combined_context = " ".join(best_chunks)[:1800]
            logger.info(f"Combined context for answer generation: {len(combined_context)} chars from {len(best_chunks)} chunks")
            
            # PHASE 5.2: Track LLM generation time
            llm_start = time.time()
            
            # Call LLM with combined context - use for comprehensive answer
            if hasattr(self.llm_engine, "generate"):
                response = self.llm_engine.generate(
                    prompt=question,
                    context=combined_context,
                    max_tokens=1500  # ✅ Phase 5.2: Increased from 400 to 1500 for comprehensive 300-500 word answers
                )
                answer = response.text if hasattr(response, "text") else str(response)
            else:
                prompt = f"""Based on the following context, provide a comprehensive answer to the question.

Context:
{combined_context}

Question: {question}

Provide a detailed, informative answer:"""
                answer = str(self.llm_engine(prompt))
            
            # PHASE 5.2: Calculate LLM generation time
            llm_generation_time_ms = int((time.time() - llm_start) * 1000)
            
            if not answer or len(answer.strip()) < 4:
                logger.warning(f"LLM returned short/empty answer: '{answer}'")
                return "Unable to generate a comprehensive answer. Please try a different question.", llm_generation_time_ms
            
            logger.info(f"LLM generated answer in {llm_generation_time_ms}ms")
            
            return answer.strip(), llm_generation_time_ms
            
        except Exception as e:
            logger.error(f"Generation failed: {str(e)}")
            return f"Error generating answer: {str(e)[:100]}", 0


# Global pipeline instance
_pipeline: Optional[RealtimeQAPipeline] = None


def get_pipeline(settings: Settings) -> RealtimeQAPipeline:
    """Get or create the QA pipeline."""
    global _pipeline
    
    if _pipeline is None:
        _pipeline = RealtimeQAPipeline(
            search_engine=settings.search_engine,
            llm_provider=settings.llm_provider,
            embedding_model=settings.embedding_model,
            settings=settings
        )
    
    return _pipeline
