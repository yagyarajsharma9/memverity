from __future__ import annotations

import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .memory import MemoryStore
from .patches import PatchManager
from .schema import MemoryStatus, Patch, PatchStatus, now_iso


DEFAULT_STORE = Path(".memverity") / "memory.jsonl"


class MemVerityMCPService:
    """Persistent, model-independent operations exposed by the MCP server."""

    def __init__(self, store_path: Path | str = DEFAULT_STORE):
        self.store_path = Path(store_path).expanduser().resolve()
        self.store = MemoryStore.from_jsonl(self.store_path)
        self.manager = PatchManager(self.store)

    @classmethod
    def from_environment(cls) -> "MemVerityMCPService":
        return cls(os.environ.get("MEMVERITY_STORE", str(DEFAULT_STORE)))

    def remember(
        self,
        key: str,
        value: str,
        context: str = "",
        source: str = "mcp",
    ) -> dict[str, Any]:
        """Verify and persist a new or corrected value."""
        patch = self.manager.propose_memory_update(
            key=key.strip(),
            new_value=value.strip(),
            source_event=context.strip() or f"MCP write for {key.strip()}",
            reason=f"{source.strip() or 'mcp'}_memory_write",
        )
        patch = self.manager.verify_and_apply(patch)
        if patch.status == PatchStatus.ACCEPTED:
            self._save()
        current = self.store.latest_active(patch.key)
        return {
            "accepted": patch.status == PatchStatus.ACCEPTED,
            "status": patch.status.value,
            "key": patch.key,
            "old_value": patch.old_value,
            "value": patch.new_value if patch.status == PatchStatus.ACCEPTED else None,
            "memory_id": current.memory_id if current else None,
            "patch_id": patch.patch_id,
            "verification": patch.verification,
        }

    def verify(self, key: str, value: str) -> dict[str, Any]:
        """Dry-run a memory write without changing persistent state."""
        normalized = key.strip()
        patch = Patch(
            patch_type="memory_update",
            key=normalized,
            old_value=self.store.answer_key(normalized),
            new_value=value.strip(),
            source_event="MCP verification dry run",
            reason="mcp_dry_run",
        )
        checks = self.manager.verifier.verify_memory_update(self.store, patch)
        return {
            "would_accept": bool(checks.get("passed")),
            "key": patch.key,
            "current_value": patch.old_value,
            "proposed_value": patch.new_value,
            "verification": checks,
        }

    def recall(self, key: str) -> dict[str, Any]:
        """Return the current value for an exact memory key."""
        normalized = key.strip()
        value = self.store.answer_key(normalized)
        return {"found": value is not None, "key": normalized, "value": value}

    def verify_answer(self, draft: str) -> dict[str, Any]:
        """Verify a draft answer does not leak a superseded (archived) value.

        Read-side mirror of the write verifier. Run this *before* sending an
        answer to the user; ``passed=False`` means the draft contains a stale
        value whose key now has a different active value. Deterministic, no LLM.
        """
        return self.manager.verifier.verify_answer(self.store, draft)

    def search(self, query: str, limit: int = 10) -> dict[str, Any]:
        """Search active memory keys and values with lightweight token overlap."""
        terms = self._tokens(query)
        matches = []
        for key, value in self._active_values().items():
            haystack = self._tokens(f"{key} {value}")
            overlap = len(terms & haystack)
            substring = query.strip().lower() in f"{key} {value}".lower()
            if overlap or substring or not terms:
                matches.append({"key": key, "value": value, "score": overlap + int(substring)})
        matches.sort(key=lambda item: (-item["score"], item["key"]))
        safe_limit = max(1, min(int(limit), 50))
        return {"query": query, "matches": matches[:safe_limit]}

    def history(self, key: str = "", limit: int = 20) -> dict[str, Any]:
        """Return active and archived records, optionally filtered by key."""
        normalized = key.strip()
        records = []
        for memory in reversed(self.store.memories):
            covered = memory.metadata.get("key_values", {})
            if normalized and memory.key != normalized and normalized not in covered:
                continue
            item = asdict(memory)
            item["status"] = memory.status.value
            records.append(item)
        safe_limit = max(1, min(int(limit), 100))
        return {"key": normalized or None, "records": records[:safe_limit]}

    def forget(self, key: str) -> dict[str, Any]:
        """Archive a key so it is no longer returned as current memory."""
        normalized = key.strip()
        archived_ids = self.store.archive_key(normalized)

        # A compacted key is virtual. Replace its active summary with a new
        # summary that preserves every other exact key-value pair.
        for summary in list(self.store.memories):
            key_values = dict(summary.metadata.get("key_values", {}))
            if summary.status != MemoryStatus.ACTIVE or normalized not in key_values:
                continue
            summary.status = MemoryStatus.ARCHIVED
            summary.updated_at = now_iso()
            archived_ids.append(summary.memory_id)
            key_values.pop(normalized, None)
            if key_values:
                replacement = self.store.upsert_fact(
                    summary.key,
                    "; ".join(f"{k}={v}" for k, v in sorted(key_values.items())),
                    f"compaction summary after forgetting {normalized}",
                    source="compaction",
                )
                replacement.metadata.update({
                    "covered_keys": sorted(key_values),
                    "key_values": key_values,
                })

        if archived_ids:
            self._save()
        return {
            "forgotten": bool(archived_ids),
            "key": normalized,
            "archived_memory_ids": archived_ids,
            "note": "Records are archived for audit; they are not physically deleted.",
        }

    def status(self) -> dict[str, Any]:
        """Return store location and memory-state counts."""
        counts = {status.value: 0 for status in MemoryStatus}
        for memory in self.store.memories:
            counts[memory.status.value] += 1
        return {
            "store_path": str(self.store_path),
            "counts": counts,
            "active_keys": sorted(self._active_values()),
        }

    def _active_values(self) -> dict[str, str]:
        keys = {memory.key for memory in self.store.memories if memory.status == MemoryStatus.ACTIVE}
        for memory in self.store.memories:
            if memory.status == MemoryStatus.ACTIVE:
                keys.update(memory.metadata.get("key_values", {}))
        return {
            key: value
            for key in sorted(keys)
            if (value := self.store.answer_key(key)) is not None
        }

    def _save(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.store_path.with_suffix(self.store_path.suffix + ".tmp")
        self.store.save_jsonl(temporary)
        os.replace(temporary, self.store_path)

    @staticmethod
    def _tokens(text: str) -> set[str]:
        cleaned = "".join(character.lower() if character.isalnum() else " " for character in text)
        return {token for token in cleaned.split() if len(token) > 1}
