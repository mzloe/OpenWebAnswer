"""
Real-time QA Pipeline - Phase 1.

Simple orchestration: search → fetch → generate answer
Vector store integration deferred to Phase 2.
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
from ingestion.cleaner import clean_text
from embedding.embedding_engine import EmbeddingEngine
from llm_interface.llm_engine import OpenAIEngine, AnthropicEngine, OllamaEngine

from backend.core.config import Settings

logger = logging.getLogger(__name__)


@dataclass
class RetrievedDocument:
    """Retrieved document with metadata."""
    url: str
    title: str
    snippet: str
    relevance_score: float = 0.5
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


class RealtimeQAPipeline:
    """Phase 1 real-time QA pipeline."""
    
    def __init__(
        self,
        search_engine: str = "duckduckgo",
        llm_provider: str = "openai",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        settings: Optional[Settings] = None,
        **kwargs
    ):
        """Initialize QA pipeline."""
        self.settings = settings or Settings()
        self.search_engine_name = search_engine
        self.llm_provider_name = llm_provider
        
        logger.info(f"Initializing QA pipeline: {search_engine}/{llm_provider}")
        
        try:
            self.search_engine = SearchEngine(primary_engine=search_engine)
            self.fetcher = HTTPFetcher()
            self.scraper = HTMLScraper()
            self.embedding_engine = EmbeddingEngine(
                model=embedding_model,
                device="cuda" if kwargs.get("use_gpu") else "cpu"
            )
            self.llm_engine = self._initialize_llm_engine(llm_provider)
            logger.info("QA pipeline ready")
        except Exception as e:
            logger.error(f"Pipeline init failed: {str(e)}", exc_info=True)
            raise
    
    def _initialize_llm_engine(self, provider: str):
        """Initialize LLM engine."""
        if provider.lower() == "openai":
            return OpenAIEngine(
                api_key=self.settings.openai_api_key,
                model=self.settings.openai_model
            )
        elif provider.lower() == "anthropic":
            return AnthropicEngine(
                api_key=self.settings.anthropic_api_key,
                model=self.settings.anthropic_model
            )
        elif provider.lower() == "ollama":
            return OllamaEngine(
                model=self.settings.ollama_model or "llama2"
            )
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")
    
    async def run(
        self,
        question: str,
        top_k: int = 3,
        mode: str = "realtime",
        stream: bool = False,
        **kwargs
    ) -> QAResult:
        """Execute the QA pipeline."""
        start_time = time.time()
        result_id = str(uuid.uuid4())[:12]
        
        try:
            logger.info(f"[{result_id}] Query: {question[:60]}...")
            
            # Step 1: Search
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
                    cache_hit=False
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
                    cache_hit=False
                )
            
            # Step 3: Generate answer
            answer = await self._generate_answer(question, documents)
            
            # Step 4: Prepare sources
            sources = [
                RetrievedDocument(
                    url=doc.get("url", ""),
                    title=doc.get("title", ""),
                    snippet=doc.get("snippet", "")[:300],
                    relevance_score=0.5,
                    metadata={}
                )
                for doc in documents[:top_k]
            ]
            
            response_time_ms = int((time.time() - start_time) * 1000)
            logger.info(f"[{result_id}] Complete in {response_time_ms}ms")
            
            return QAResult(
                id=result_id,
                question=question,
                answer=answer,
                sources=sources,
                response_time_ms=response_time_ms,
                mode=mode,
                cache_hit=False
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
                cache_hit=False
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
    
    async def _fetch_documents(self, search_results: list) -> list:
        """Fetch content from search results."""
        documents = []
        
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
                    continue
                
                cleaned = clean_text(text)
                
                result_title = result.title if hasattr(result, "title") else result.get("title", "")
                result_snippet = result.snippet if hasattr(result, "snippet") else result.get("snippet", "")
                
                documents.append({
                    "url": url,
                    "title": title or result_title or "",
                    "snippet": result_snippet or "",
                    "content": cleaned[:2000]
                })
                
            except Exception as e:
                logger.warning(f"Fetch failed for {result}: {str(e)}")
                continue
        
        logger.info(f"Fetched {len(documents)} documents")
        return documents
    
    async def _generate_answer(self, question: str, documents: list) -> str:
        """Generate answer using LLM."""
        try:
            if not documents:
                return "No source documents available."
            
            # Build context
            context_parts = []
            for doc in documents[:3]:
                title = doc.get("title", "Unknown")
                url = doc.get("url", "")
                content = doc.get("content", "")
                
                if content:
                    context_parts.append(f"# {title}\n{content}\nSource: {url}")
            
            context = "\n\n".join(context_parts)
            
            # Build prompt
            prompt = f"""Answer the following question based on the provided context.
Be concise and cite sources.

Question: {question}

Context:
{context}

Answer:"""
            
            logger.debug("Generating answer")
            
            # Call LLM
            if hasattr(self.llm_engine, "generate"):
                answer = self.llm_engine.generate(prompt)
            else:
                answer = str(self.llm_engine(prompt))
            
            return answer or "Could not generate answer."
            
        except Exception as e:
            logger.error(f"Generation failed: {str(e)}")
            return f"Error: {str(e)[:50]}"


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
