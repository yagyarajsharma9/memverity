"""Verified summarizing compaction for external LLM memory.

This is the project's novel contribution applied to scalability. A plain
memory agent (MemGPT/Mem0 style) compresses old memories freely when the
store grows, which can silently lose a *corrected* fact and let the stale
value leak back. Here, compaction is itself a Patch: it must pass the same
behavioral verifier as a single-key update (forgetting / regression /
leakage), and the project's headline `outdated_leakage` metric is what
proves the compaction didn't corrupt memory.

Pipeline::

    cluster active memories by token overlap
        -> summarize each cluster through the LLM
        -> build a compaction Patch (members -> archived, summary -> active)
        -> run the verifier on a clone
        -> apply ONLY if forgetting+regression+leakage pass; else skip cluster
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .llm_backend import LLMAnalyzer
from .memory import MemoryStore
from .patches import PatchManager
from .schema import Memory, MemoryStatus, Patch


_STOPWORDS = {
    "what", "where", "who", "which", "when", "why", "how", "is", "are",
    "do", "does", "did", "my", "me", "i", "the", "a", "an", "of", "in",
    "on", "to", "for", "now", "you", "your", "and", "that", "this", "it",
    "about", "please", "tell", "can", "could",
}


def _tokenize(text: str) -> set[str]:
    raw = re.findall(r"[a-z0-9]+", text.lower())
    return {tok for tok in raw if tok not in _STOPWORDS and len(tok) > 1}


def _about(memory: Memory) -> set[str]:
    """Tokens describing what a memory is 'about' (key parts + value)."""
    key_tokens = _tokenize(memory.key.replace(".", " ").replace("_", " "))
    value_tokens = _tokenize(memory.value + " " + memory.content)
    return key_tokens | value_tokens


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def cluster_memories(
    memories: list[Memory],
    similarity_threshold: float = 0.25,
    min_cluster_size: int = 2,
) -> list[list[Memory]]:
    """Group active memories whose 'about' token sets overlap.

    Greedy single-link clustering: a memory joins the first existing cluster
    it is similar enough to, otherwise it starts its own. Returns clusters of
    size >= min_cluster_size plus singletons kept separate so individually
    authoritative facts are never bundled into a summary by force.
    """
    if not memories:
        return []

    # Stable order so clustering is deterministic for a given store state.
    ordered = sorted(memories, key=lambda m: m.memory_id)
    about_sets = [_about(m) for m in ordered]
    clusters: list[list[int]] = []
    assigned: list[int | None] = [None] * len(ordered)

    for i, about_i in enumerate(about_sets):
        placed = False
        for ci, cluster in enumerate(clusters):
            # Join if similar to ANY member (single link).
            for j in cluster:
                if _jaccard(about_i, about_sets[j]) >= similarity_threshold:
                    cluster.append(i)
                    assigned[i] = ci
                    placed = True
                    break
            if placed:
                break
        if not placed:
            clusters.append([i])
            assigned[i] = len(clusters) - 1

    result: list[list[Memory]] = []
    for cluster in clusters:
        members = [ordered[i] for i in cluster]
        if len(members) >= min_cluster_size:
            result.append(members)
    return result


@dataclass
class CompactionReport:
    attempted: int = 0
    accepted: int = 0
    rejected: int = 0
    clusters: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        from dataclasses import asdict
        return asdict(self)


class Compactor:
    """Cluster + summarize + verify compaction for a memory store."""

    def __init__(self, analyzer: LLMAnalyzer | None = None):
        """`analyzer` drives the LLM summarizer. When None, a deterministic
        fallback summarizer is used (concatenation of distinct values) so the
        compaction pipeline works without a GPU for fast rule-based runs."""
        self.analyzer = analyzer

    def compact(
        self,
        store: MemoryStore,
        manager: PatchManager,
        similarity_threshold: float = 0.25,
        min_cluster_size: int = 2,
        max_active: int | None = None,
    ) -> CompactionReport:
        """Compact the store's active memories.

        Only clusters of >= min_cluster_size active memories are summarized;
        isolated authoritative facts are left intact. If `max_active` is given,
        clusters are added until the active count is driven at/below it (best
        effort, largest clusters first), then all clusters are attempted
        regardless so the report reflects full compaction opportunity.
        """
        report = CompactionReport()
        active = [m for m in store.memories if m.status == MemoryStatus.ACTIVE]
        clusters = cluster_memories(active, similarity_threshold, min_cluster_size)

        # Largest clusters first -> biggest storage win earliest.
        clusters.sort(key=len, reverse=True)

        for members in clusters:
            report.attempted += 1
            record = self._compact_cluster(store, manager, members)
            report.clusters.append(record)
            if record["accepted"]:
                report.accepted += 1
            else:
                report.rejected += 1

        return report

    def _compact_cluster(
        self,
        store: MemoryStore,
        manager: PatchManager,
        members: list[Memory],
    ) -> dict[str, Any]:
        covered_keys = sorted({m.key for m in members})
        key_values: dict[str, str] = {}
        for memory in sorted(members, key=lambda item: item.updated_at):
            key_values[memory.key] = memory.value
        summary_key = self._summary_key(covered_keys)
        summary_value = self._summarize(members)
        archived_member_ids = [m.memory_id for m in members]

        patch = Patch(
            patch_type="compaction",
            key=summary_key,
            new_value=summary_value,
            old_value=None,
            source_event="compaction",
            reason="reduce_active_memory_while_preserving_addressable_keys",
            compaction={
                "summary_key": summary_key,
                "covered_keys": covered_keys,
                "key_values": key_values,
                "archived_member_ids": archived_member_ids,
                "member_count": len(members),
            },
        )
        manager.history.append(patch)
        manager.verify_and_apply(patch)

        return {
            "summary_key": summary_key,
            "summary_value": summary_value,
            "covered_keys": covered_keys,
            "member_count": len(members),
            "accepted": patch.status.value == "accepted",
            "verification": patch.verification,
        }

    def _summary_key(self, covered_keys: list[str]) -> str:
        """Pick a stable summary key for a cluster.

        If all members share the same key, the summary keeps that key (so the
        store still answers the original question). Otherwise use a derived
        cluster key so the summary is addressable without colliding with any
        member's own key.
        """
        if len(set(covered_keys)) == 1:
            return covered_keys[0]
        # Derive a stable cluster key from the covered keys' shared prefix if
        # any (e.g. user.brother.city + user.brother.age -> user.brother), else
        # a generic cluster id. Avoid collisions by never reusing a member key.
        parts = [k.split(".") for k in covered_keys]
        common: list[str] = []
        for tokens in zip(*parts):
            if len(set(tokens)) == 1:
                common.append(tokens[0])
            else:
                break
        if common:
            return ".".join(common)
        return "cluster.summary"

    def _summarize(self, members: list[Memory]) -> str:
        """Produce a summary value for a cluster of memories."""
        # For a single-key cluster (e.g. several memories about current_city),
        # the latest active value IS the current truth; the rest are archived.
        # Do not 'summarize' corrections away -> keep the latest authoritative.
        if len({m.key for m in members}) == 1:
            latest = sorted(members, key=lambda m: m.updated_at)[-1]
            return latest.value

        facts = "\n".join(f"- {m.key} = {m.value}" for m in members)
        if self.analyzer is None:
            # Deterministic fallback: distinct values joined, latest per key.
            latest_per_key: dict[str, str] = {}
            for m in sorted(members, key=lambda m: m.updated_at):
                latest_per_key[m.key] = m.value
            return "; ".join(f"{k}={v}" for k, v in latest_per_key.items())

        return self.analyzer.summarize_cluster(facts).strip()


def active_token_estimate(store: MemoryStore) -> int:
    """Rough token budget an agent pays to dump all active memories into the
    LLM prompt. ~4 chars/token is the standard heuristic; good enough to
    drive a 'memory exceeded budget -> compact' trigger without a tokenizer.
    """
    total_chars = 0
    for m in store.memories:
        if m.status == MemoryStatus.ACTIVE:
            total_chars += len(m.key) + len(m.value) + len(m.content)
    return total_chars // 4
