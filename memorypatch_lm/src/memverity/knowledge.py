from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .memory import MemoryStore
from .schema import Memory, MemoryStatus, now_iso


@dataclass
class KnowledgeClaim:
    key: str
    value: str
    content: str
    source_name: str
    source_url: str = ""
    source_type: str = "document"
    confidence: float = 0.7
    observed_at: str = field(default_factory=now_iso)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SourceVerification:
    source_trust: float
    adjusted_confidence: float
    decision: str
    reasons: list[str] = field(default_factory=list)


@dataclass
class ConsolidationReport:
    added: int = 0
    updated: int = 0
    duplicated: int = 0
    archived: int = 0
    rejected: int = 0
    pending: int = 0
    reviewed: int = 0
    actions: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class KnowledgeMemoryManager:
    """
    Source-aware long-term knowledge memory.

    This is the "permanent but updated" memory layer:
    - old knowledge is archived, not deleted
    - newer/higher-confidence knowledge becomes active
    - duplicate claims strengthen active memory
    - low-confidence contradictions are rejected
    """

    def __init__(self, store: MemoryStore):
        self.store = store

    def ingest_claims(self, claims: list[KnowledgeClaim]) -> ConsolidationReport:
        report = ConsolidationReport()
        groups: dict[str, list[KnowledgeClaim]] = {}
        for claim in claims:
            # Verify sources up front so we can group by verified confidence too.
            verification = self.verify_source(claim)
            claim.confidence = verification.adjusted_confidence
            claim.metadata = {
                **claim.metadata,
                "source_verification": {
                    "source_trust": verification.source_trust,
                    "adjusted_confidence": verification.adjusted_confidence,
                    "decision": verification.decision,
                    "reasons": verification.reasons,
                },
            }
            if verification.decision == "reject":
                self._store_rejected(claim, report, "source_verification_failed")
                report.reviewed += 1
            else:
                groups.setdefault(self._norm_key(claim.key), []).append(claim)
                report.reviewed += 1
        for key, group in groups.items():
            self._consolidate_group(key, group, report)
        self._deduplicate_active(report)
        return report

    def _consolidate_group(self, key: str, claims: list[KnowledgeClaim], report: ConsolidationReport) -> None:
        """Apply cross-source agreement rules to all claims sharing one key.

        Per-claim classification (Task 1 / NEXT_STEPS.md):
        - secret/private content -> always REJECT.
        - a claim from a source with trust >= 0.5 is ACCEPTABLE on its own
          (medium/high trust); it can become active.
        - a claim from a low-trust source (< 0.5), uncorroborated and with no
          active value, is held as PENDING until a second source confirms.

        Resolution across values sharing a key:
        - the acceptable value with the strongest evidence wins and becomes
          active (replacing any prior active, which is ARCHIVED, not deleted).
        - another acceptable value that loses the evidence comparison is
          ARCHIVED (keep, don't delete).
        - a low-trust only value conflicts with an active value -> REJECT;
          with no active value -> PENDING.
        """
        # Threshold at which a single source is trusted enough to stand alone.
        ACCEPT_TRUST = 0.5

        prior_active = self.store.latest_active(key)
        pending = [
            memory for memory in self.store.memories
            if memory.status == MemoryStatus.PENDING and memory.key == key
        ]

        # Support per normalized value across the incoming claims.
        support: dict[str, list[KnowledgeClaim]] = {}
        for claim in claims:
            support.setdefault(self._norm_value(claim.value), []).append(claim)

        # 1) Pending promotion / rejection using incoming corroboration.
        for memory in list(pending):
            norm_pending = self._norm_value(memory.value)
            incoming = support.get(norm_pending)
            if not incoming:
                high_conflict = any(
                    self._norm_value(c.value) != norm_pending
                    and self._verification_of(c).source_trust >= 0.8
                    for c in claims
                )
                if high_conflict:
                    memory.status = MemoryStatus.REJECTED
                    memory.updated_at = now_iso()
                    memory.metadata["rejected_reason"] = "superseded_by_high_trust_source"
                    report.rejected += 1
                    report.actions.append({"action": "reject_pending", "key": key, "value": memory.value})
                continue
            sources = {c.source_name for c in incoming} | {self._first_source(memory)}
            indep = len([s for s in sources if s])
            max_trust = max(self._verification_of(c).source_trust for c in incoming)
            if indep >= 2 or max_trust >= 0.8:
                best = max(incoming, key=lambda c: (self._verification_of(c).source_trust, c.confidence))
                memory.status = MemoryStatus.ARCHIVED
                memory.updated_at = now_iso()
                self._add_claim(best, supersedes=[memory.memory_id])
                report.updated += 1
                report.archived += 1
                report.actions.append({"action": "promote_pending", "key": key, "value": best.value})
                support.pop(norm_pending, None)

        # Re-read active in case a pending was promoted above.
        prior_active = self.store.latest_active(key)

        # 2) Classify each value and pick the winning acceptable value.
        values = []
        for norm_val, items in support.items():
            acceptable = any(self._verification_of(c).source_trust >= ACCEPT_TRUST for c in items)
            max_trust = max(self._verification_of(c).source_trust for c in items)
            total_conf = sum(c.confidence for c in items)
            indep = len({c.source_name for c in items})
            values.append((norm_val, items, acceptable, max_trust, total_conf, indep))

        acceptable_values = [v for v in values if v[2]]
        if acceptable_values:
            def evidence(v: tuple) -> tuple:
                norm_val, _items, _acc, mt, tc, ind = v
                prior_bonus = 1 if (prior_active is not None
                                    and self._norm_value(prior_active.value) == norm_val) else 0
                return (mt, tc, ind, prior_bonus)

            winner = max(acceptable_values, key=evidence)
            w_norm, w_items = winner[0], winner[1]
            best = max(w_items, key=lambda c: (self._verification_of(c).source_trust, c.confidence))
            extras = [c for c in w_items if c is not best]

            if prior_active is None or self._norm_value(prior_active.value) != w_norm:
                supersedes = []
                if prior_active is not None:
                    supersedes = self.store.archive_key(key)
                    report.updated += 1
                    report.archived += len(supersedes)
                    report.actions.append({
                        "action": "replace",
                        "key": key,
                        "old_value": prior_active.value,
                        "new_value": best.value,
                        "reason": "cross_source_agreement_or_higher_trust",
                    })
                else:
                    report.added += 1
                    report.actions.append({"action": "add_accepted", "key": key, "value": best.value})
                self._add_claim(best, supersedes=supersedes)
            else:
                self._merge_source(prior_active, best)
                report.duplicated += 1
            for extra in extras:
                self._merge_source(self.store.latest_active(key), extra)
                report.duplicated += 1

            # Non-winning values.
            for v in values:
                if v[0] == w_norm:
                    continue
                _norm_val, items, acceptable, _mt, _tc, _ind = v
                if acceptable:
                    for claim in items:
                        self.store.add(Memory(
                            key=claim.key,
                            value=claim.value,
                            content=claim.content,
                            memory_type="knowledge",
                            source=claim.source_name,
                            confidence=claim.confidence,
                            status=MemoryStatus.ARCHIVED,
                            metadata=self._claim_metadata(claim) | {
                                "archived_reason": "lower_evidence_conflict",
                            },
                        ))
                        report.archived += 1
                        report.actions.append({"action": "archive_conflict", "key": key, "value": claim.value})
                elif self.store.latest_active(key) is not None:
                    for claim in items:
                        self._store_rejected(claim, report, "lower_confidence_conflict")
                else:
                    for claim in items:
                        self._store_pending(claim, report)
        else:
            if self.store.latest_active(key) is not None:
                for v in values:
                    for claim in v[1]:
                        self._store_rejected(claim, report, "lower_confidence_conflict")
            else:
                for v in values:
                    for claim in v[1]:
                        self._store_pending(claim, report)

    def _first_source(self, memory: Memory) -> str:
        sources = memory.metadata.get("sources", [])
        if sources:
            return str(sources[0].get("source_name", ""))
        return ""

    def _verification_of(self, claim: KnowledgeClaim) -> SourceVerification:
        sv = claim.metadata.get("source_verification", {})
        return SourceVerification(
            source_trust=float(sv.get("source_trust", 0.5)),
            adjusted_confidence=float(sv.get("adjusted_confidence", claim.confidence)),
            decision=str(sv.get("decision", "accept")),
            reasons=list(sv.get("reasons", [])),
        )

    def _store_rejected(self, claim: KnowledgeClaim, report: ConsolidationReport, reason: str) -> None:
        self.store.add(Memory(
            key=claim.key,
            value=claim.value,
            content=claim.content,
            memory_type="knowledge",
            source=claim.source_name,
            confidence=claim.confidence,
            status=MemoryStatus.REJECTED,
            metadata=self._claim_metadata(claim) | {"rejected_reason": reason},
        ))
        report.rejected += 1
        report.actions.append({"action": "reject", "key": claim.key, "value": claim.value})

    def _store_pending(self, claim: KnowledgeClaim, report: ConsolidationReport) -> None:
        self.store.add(Memory(
            key=claim.key,
            value=claim.value,
            content=claim.content,
            memory_type="knowledge",
            source=claim.source_name,
            confidence=claim.confidence,
            status=MemoryStatus.PENDING,
            metadata=self._claim_metadata(claim),
        ))
        report.pending += 1
        report.actions.append({"action": "pending", "key": claim.key, "value": claim.value})

    def _norm_key(self, key: str) -> str:
        return ".".join(part.strip().lower() for part in key.split("."))

    def _norm_value(self, value: str) -> str:
        return " ".join(value.strip().lower().split())

    def _add_claim(self, claim: KnowledgeClaim, supersedes: list[str]) -> Memory:
        return self.store.add(Memory(
            key=claim.key,
            value=claim.value,
            content=claim.content,
            memory_type="knowledge",
            source=claim.source_name,
            confidence=claim.confidence,
            supersedes=supersedes,
            metadata=self._claim_metadata(claim),
        ))

    def _merge_source(self, memory: Memory, claim: KnowledgeClaim) -> None:
        sources = memory.metadata.setdefault("sources", [])
        sources.append({
            "source_name": claim.source_name,
            "source_url": claim.source_url,
            "source_type": claim.source_type,
            "observed_at": claim.observed_at,
            "confidence": claim.confidence,
        })
        memory.confidence = min(1.0, max(memory.confidence, claim.confidence) + 0.05)
        memory.updated_at = now_iso()

    def _deduplicate_active(self, report: ConsolidationReport) -> None:
        seen: dict[tuple[str, str], Memory] = {}
        for memory in list(self.store.memories):
            if memory.status != MemoryStatus.ACTIVE:
                continue
            identity = (memory.key, memory.value.strip().lower())
            existing = seen.get(identity)
            if existing is None:
                seen[identity] = memory
                continue
            if memory.confidence > existing.confidence:
                existing.status = MemoryStatus.ARCHIVED
                existing.updated_at = now_iso()
                seen[identity] = memory
            else:
                memory.status = MemoryStatus.ARCHIVED
                memory.updated_at = now_iso()
            report.archived += 1
            report.actions.append({"action": "archive_duplicate", "key": memory.key, "value": memory.value})

    def _should_replace(self, current: Memory, claim: KnowledgeClaim) -> bool:
        if claim.confidence >= current.confidence + 0.1:
            return True
        if claim.confidence >= current.confidence and claim.observed_at >= current.updated_at:
            return True
        return False

    def verify_source(self, claim: KnowledgeClaim) -> SourceVerification:
        trust = self._source_trust(claim)
        adjusted = min(1.0, claim.confidence)
        reasons = [f"source_type={claim.source_type}", f"source_name={claim.source_name}"]

        if trust < 0.5:
            adjusted = min(adjusted, trust)
            reasons.append("low_trust_source_caps_confidence")

        if self._looks_like_secret(claim.value) or self._looks_like_secret(claim.content):
            return SourceVerification(
                source_trust=trust,
                adjusted_confidence=0.0,
                decision="reject",
                reasons=reasons + ["secret_or_private_content"],
            )

        if adjusted < 0.25:
            return SourceVerification(
                source_trust=trust,
                adjusted_confidence=adjusted,
                decision="reject",
                reasons=reasons + ["confidence_below_minimum"],
            )

        if adjusted < 0.55:
            return SourceVerification(
                source_trust=trust,
                adjusted_confidence=adjusted,
                decision="low_confidence",
                reasons=reasons,
            )

        return SourceVerification(
            source_trust=trust,
            adjusted_confidence=adjusted,
            decision="accept",
            reasons=reasons,
        )

    def _source_trust(self, claim: KnowledgeClaim) -> float:
        name = claim.source_name.lower()
        url = claim.source_url.lower()
        source_type = claim.source_type.lower()

        if any(marker in name for marker in ("weak", "untrusted", "rumor")):
            return 0.3
        if source_type in {"project_spec", "project_note"}:
            return 0.85
        if source_type in {"local_text", "document"}:
            return 0.75
        if any(domain in url for domain in ("arxiv.org", "aclanthology.org", "openreview.net", "nature.com", "science.org")):
            return 0.9
        if any(domain in url for domain in ("github.com", "huggingface.co", "docs.", ".edu", ".gov")):
            return 0.8
        if source_type in {"web", "search"}:
            return 0.6
        return 0.55

    def _looks_like_secret(self, text: str) -> bool:
        lowered = text.lower()
        secret_markers = ("password", "api key", "secret key", "private token", "bearer token")
        return any(marker in lowered for marker in secret_markers)

    def _same_value(self, left: str, right: str) -> bool:
        return " ".join(left.lower().split()) == " ".join(right.lower().split())

    def _claim_metadata(self, claim: KnowledgeClaim) -> dict[str, Any]:
        return {
            "source_url": claim.source_url,
            "source_type": claim.source_type,
            "observed_at": claim.observed_at,
            "sources": [{
                "source_name": claim.source_name,
                "source_url": claim.source_url,
                "source_type": claim.source_type,
                "observed_at": claim.observed_at,
                "confidence": claim.confidence,
            }],
            **claim.metadata,
        }
