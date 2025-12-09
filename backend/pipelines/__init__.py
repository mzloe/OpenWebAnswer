"""
QA Pipeline Modules
===================
Orchestration and decision logic for different QA modes.

Modules:
- realtime_qa.py: Real-time QA with web search
- cached_qa.py: Cached-only QA (Phase 2)
- hybrid_qa.py: Intelligent decision between real-time/cached (Phase 2)
"""

from .realtime_qa import RealtimeQAPipeline, QAResult, RetrievedDocument

__all__ = [
    "RealtimeQAPipeline",
    "QAResult",
    "RetrievedDocument",
]
