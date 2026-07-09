from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    REJECTED = "rejected"
    PENDING = "pending"


class PatchStatus(str, Enum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    ROLLED_BACK = "rolled_back"


class MemoryRoute(str, Enum):
    ANSWER_ONLY = "answer_only"
    REMEMBER = "remember"
    UPDATE = "update"
    FORGET_REQUEST = "forget_request"
    CLARIFY = "clarify"
    REJECT = "reject"
    TOOL_TASK = "tool_task"


@dataclass
class Memory:
    content: str
    key: str
    value: str
    memory_type: str = "fact"
    source: str = "conversation"
    confidence: float = 1.0
    status: MemoryStatus = MemoryStatus.ACTIVE
    memory_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)
    supersedes: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Patch:
    patch_type: str
    key: str
    new_value: str
    old_value: str | None = None
    reason: str = ""
    source_event: str = ""
    status: PatchStatus = PatchStatus.PROPOSED
    patch_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=now_iso)
    verification: dict[str, Any] = field(default_factory=dict)
    # Compaction-only metadata. For a compaction patch, `key` is a cluster id
    # (e.g. "cluster_0"), `new_value` is the summary text, and
    # `compaction` holds the archived member memory_ids and the keys that must
    # remain addressable after compression. These are used by the verifier's
    # forgetting/leakage tests so compaction is held to the same standard as a
    # single-key update: no authoritative key may silently vanish or be
    # replaced by an outdated value.
    compaction: dict[str, Any] = field(default_factory=dict)


@dataclass
class OpenMemoryCandidate:
    memory_type: str = "other"
    subject: str = "user"
    attribute: str = "note"
    value: str = ""
    time_scope: str = "unknown"
    confidence: float = 0.5
    sensitivity: str = "low"

    @property
    def key(self) -> str:
        return f"{self.subject}.{self.attribute}"


@dataclass
class RouteDecision:
    route: MemoryRoute
    candidate: OpenMemoryCandidate | None = None
    reason: str = ""


@dataclass
class Turn:
    user: str
    expected_answer: str | None = None
    expected_key: str | None = None
    expected_value: str | None = None
    event_type: str = "chat"


@dataclass
class Scenario:
    user_id: str
    turns: list[Turn]
    metadata: dict[str, Any] = field(default_factory=dict)
