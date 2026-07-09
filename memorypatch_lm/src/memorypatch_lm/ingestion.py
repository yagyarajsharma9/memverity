from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .knowledge import KnowledgeClaim, KnowledgeMemoryManager
from .llm_backend import LLMAnalyzer
from .memory import MemoryStore
from .schema import MemoryStatus
from .sources import Document, Source, collect_sources


@dataclass
class IngestionAudit:
    documents_processed: int = 0
    claims_extracted: int = 0
    report: dict[str, Any] = field(default_factory=dict)
    active_memory: list[dict] = field(default_factory=list)
    archived_memory: list[dict] = field(default_factory=list)
    rejected_memory: list[dict] = field(default_factory=list)
    pending_memory: list[dict] = field(default_factory=list)
    per_document: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "documents_processed": self.documents_processed,
            "claims_extracted": self.claims_extracted,
            "report": self.report,
            "active_memory": self.active_memory,
            "archived_memory": self.archived_memory,
            "rejected_memory": self.rejected_memory,
            "pending_memory": self.pending_memory,
            "per_document_audit": self.per_document,
        }


class IngestionPipeline:
    """Free, offline learning pipeline (NEXT_STEPS.md Task 3).

    Flow:
        sources -> documents -> local LLM extracts KnowledgeClaims
               -> KnowledgeMemoryManager cross-source verification
               -> permanent memory + audit trail.

    No network, no paid API. Web search can be added later as a Source backend;
    everything downstream is model-independent and unchanged.
    """

    def __init__(self, analyzer: LLMAnalyzer, store: MemoryStore | None = None) -> None:
        self.analyzer = analyzer
        self.store = store or MemoryStore()
        self.manager = KnowledgeMemoryManager(self.store)

    def run(self, sources: list[Source], max_claims: int = 8) -> IngestionAudit:
        docs = collect_sources(sources)
        audit = IngestionAudit(documents_processed=len(docs))

        extracted: list[KnowledgeClaim] = []
        for doc in docs:
            claims = self.analyzer.extract_knowledge_claims(
                text=doc.text,
                source_name=doc.source_name,
                source_url=doc.source_url,
                source_type=doc.source_type,
                max_claims=max_claims,
            )
            extracted.extend(claims)
            audit.per_document.append({
                "source_name": doc.source_name,
                "source_url": doc.source_url,
                "source_type": doc.source_type,
                "text_chars": len(doc.text),
                "claims_extracted": [
                    {
                        "key": c.key,
                        "value": c.value,
                        "content": c.content,
                        "confidence": c.confidence,
                    }
                    for c in claims
                ],
            })

        audit.claims_extracted = len(extracted)
        report = self.manager.ingest_claims(extracted)
        audit.report = report.to_dict()
        audit.active_memory = [
            m for m in self.store.to_dicts() if m["status"] == MemoryStatus.ACTIVE.value
        ]
        audit.archived_memory = [
            m for m in self.store.to_dicts() if m["status"] == MemoryStatus.ARCHIVED.value
        ]
        audit.rejected_memory = [
            m for m in self.store.to_dicts() if m["status"] == MemoryStatus.REJECTED.value
        ]
        audit.pending_memory = [
            m for m in self.store.to_dicts() if m["status"] == MemoryStatus.PENDING.value
        ]
        return audit


def build_pipeline_from_args(args, store=None) -> IngestionPipeline:
    from .llm_backend import LLMConfig, TransformersBackend

    analyzer = LLMAnalyzer(TransformersBackend(LLMConfig(
        model_name=args.model_name,
        max_new_tokens=args.max_new_tokens,
        local_files_only=args.local_files_only,
        force_cpu=args.force_cpu,
    )))
    return IngestionPipeline(analyzer, store=store)
