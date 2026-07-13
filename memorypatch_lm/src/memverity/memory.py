from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from .schema import Memory, MemoryStatus, now_iso


class MemoryStore:
    def __init__(self):
        self.memories: list[Memory] = []

    def add(self, memory: Memory) -> Memory:
        self.memories.append(memory)
        return memory

    def active_for_key(self, key: str) -> list[Memory]:
        return [
            memory for memory in self.memories
            if memory.key == key and memory.status == MemoryStatus.ACTIVE
        ]

    def latest_active(self, key: str) -> Memory | None:
        active = self.active_for_key(key)
        if not active:
            return None
        return sorted(active, key=lambda item: item.updated_at)[-1]

    def first_active(self, key: str) -> Memory | None:
        active = self.active_for_key(key)
        return active[0] if active else None

    def archive_key(self, key: str) -> list[str]:
        archived = []
        for memory in self.active_for_key(key):
            memory.status = MemoryStatus.ARCHIVED
            memory.updated_at = now_iso()
            archived.append(memory.memory_id)
        return archived

    def upsert_fact(self, key: str, value: str, content: str, source: str = "conversation") -> Memory:
        old_ids = self.archive_key(key)
        memory = Memory(
            key=key,
            value=value,
            content=content,
            source=source,
            supersedes=old_ids,
        )
        return self.add(memory)

    def answer_key(self, key: str) -> str | None:
        memory = self.latest_active(key)
        if memory:
            return memory.value

        # A verified compaction can replace several physical records with one
        # summary while retaining an exact per-key value map in metadata. This
        # keeps original keys addressable without keeping every old record
        # active or trying to parse values back out of free-form summary text.
        summaries = [
            item for item in self.memories
            if item.status == MemoryStatus.ACTIVE
            and item.source == "compaction"
            and key in item.metadata.get("key_values", {})
        ]
        if not summaries:
            return None
        latest = sorted(summaries, key=lambda item: item.updated_at)[-1]
        return str(latest.metadata["key_values"][key])

    def answer_key_first(self, key: str) -> str | None:
        memory = self.first_active(key)
        return memory.value if memory else None

    def to_dicts(self) -> list[dict]:
        return [asdict(memory) for memory in self.memories]

    def save_jsonl(self, path: Path) -> None:
        import json

        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            for memory in self.to_dicts():
                f.write(json.dumps(memory, ensure_ascii=False) + "\n")

    def load_jsonl(self, path: Path) -> None:
        import json

        if not Path(path).exists():
            return
        with Path(path).open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                data["status"] = MemoryStatus(data["status"])
                self.memories.append(Memory(**data))

    @classmethod
    def from_jsonl(cls, path: Path) -> "MemoryStore":
        store = cls()
        store.load_jsonl(path)
        return store
