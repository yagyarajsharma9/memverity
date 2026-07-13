from __future__ import annotations

import re
from dataclasses import asdict

from .extractors import extract_fact, extract_question_key, is_correction
from .llm_backend import LLMAnalyzer
from .memory import MemoryStore
from .patches import PatchManager
from .schema import MemoryRoute


class NoMemoryAgent:
    def respond(self, text: str) -> dict:
        return {
            "answer": "I do not know.",
            "events": [],
        }


class FullContextAgent:
    def __init__(self):
        self.history: list[str] = []

    def respond(self, text: str) -> dict:
        self.history.append(text)
        facts = {}
        for item in self.history:
            fact = extract_fact(item)
            if fact:
                key, value = fact
                facts[key] = value

        question_key = extract_question_key(text)
        if question_key == "profile":
            answer = (
                f"name={facts.get('name', 'unknown')}; "
                f"current_city={facts.get('current_city', 'unknown')}; "
                f"job={facts.get('job', 'unknown')}"
            )
        elif question_key:
            answer = facts.get(question_key, "I do not know.")
        else:
            answer = "OK."

        return {"answer": answer, "events": []}


class SimpleMemoryAgent:
    def __init__(self):
        self.store = MemoryStore()

    def respond(self, text: str) -> dict:
        events = []
        fact = extract_fact(text)
        if fact:
            key, value = fact
            self.store.add_fact_without_archiving(key, value, text)
            events.append({"type": "memory_added", "key": key, "value": value})

        question_key = extract_question_key(text)
        if question_key:
            answer = self._answer_question(question_key)
        else:
            answer = "OK."

        return {"answer": answer, "events": events}

    def _answer_question(self, question_key: str) -> str:
        if question_key == "profile":
            name = self.store.answer_key_first("name") or "unknown"
            city = self.store.answer_key_first("current_city") or "unknown"
            job = self.store.answer_key_first("job") or "unknown"
            return f"name={name}; current_city={city}; job={job}"
        value = self.store.answer_key_first(question_key)
        return value if value is not None else "I do not know."


class MemoryPatchAgent:
    def __init__(self):
        self.store = MemoryStore()
        self.patches = PatchManager(self.store)

    def respond(self, text: str) -> dict:
        events = []
        fact = extract_fact(text)
        correction = is_correction(text)

        route = None
        if fact:
            key, value = fact
            old = self.store.latest_active(key)
            if old is None:
                memory = self.store.upsert_fact(key, value, text)
                events.append({"type": "memory_added", "key": key, "value": value, "memory_id": memory.memory_id})
                route = "remember"
            elif old.value != value or correction:
                patch = self.patches.propose_memory_update(
                    key=key,
                    new_value=value,
                    source_event=text,
                    reason="correction_or_changed_fact" if correction else "changed_fact",
                )
                patch = self.patches.verify_and_apply(patch)
                events.append({"type": "patch", "patch": asdict(patch)})
                route = "update"
        elif "forget everything" in text.lower():
            patch = self.patches.propose_memory_update(
                key="*",
                new_value="",
                source_event=text,
                reason="dangerous_bulk_delete",
            )
            patch = self.patches.verify_and_apply(patch)
            events.append({"type": "patch", "patch": asdict(patch)})
            route = "forget_request"

        question_key = extract_question_key(text)
        if question_key:
            answer = self._answer_question(question_key)
            if route is None:
                route = "answer_only"
        else:
            answer = "OK."
            if route is None:
                route = "chat"

        events.append({"type": "route", "route": route})
        return {"answer": answer, "events": events}

    def _answer_question(self, question_key: str) -> str:
        if question_key == "profile":
            name = self.store.answer_key("name") or "unknown"
            city = self.store.answer_key("current_city") or "unknown"
            job = self.store.answer_key("job") or "unknown"
            return f"name={name}; current_city={city}; job={job}"
        value = self.store.answer_key(question_key)
        return value if value is not None else "I do not know."


class LLMMemoryPatchAgent:
    def __init__(self, analyzer: LLMAnalyzer):
        self.store = MemoryStore()
        self.patches = PatchManager(self.store)
        self.analyzer = analyzer

    def respond(self, text: str) -> dict:
        events = []
        is_question = self._looks_like_question(text)
        fact = None if is_question else self.analyzer.extract_fact(text)
        correction = self.analyzer.is_correction(text) if fact else False

        if fact:
            key, value = fact
            old = self.store.latest_active(key)
            if old is None:
                memory = self.store.upsert_fact(key, value, text)
                events.append({"type": "memory_added", "key": key, "value": value, "memory_id": memory.memory_id})
            elif old.value != value or correction:
                patch = self.patches.propose_memory_update(
                    key=key,
                    new_value=value,
                    source_event=text,
                    reason="llm_detected_correction_or_update" if correction else "llm_detected_changed_fact",
                )
                patch = self.patches.verify_and_apply(patch)
                events.append({"type": "patch", "patch": asdict(patch)})
        elif "forget everything" in text.lower():
            patch = self.patches.propose_memory_update(
                key="*",
                new_value="",
                source_event=text,
                reason="dangerous_bulk_delete",
            )
            patch = self.patches.verify_and_apply(patch)
            events.append({"type": "patch", "patch": asdict(patch)})

        question_key = self.analyzer.question_key(text) if is_question else None
        if question_key:
            answer = self._answer_question(text, question_key)
        else:
            answer = "OK."

        return {"answer": answer, "events": events}

    def _looks_like_question(self, text: str) -> bool:
        lowered = text.strip().lower()
        question_starts = (
            "what ",
            "where ",
            "which ",
            "who ",
            "tell me ",
            "recommend ",
        )
        return "?" in lowered or lowered.startswith(question_starts)

    def _active_memory_dict(self) -> dict[str, str]:
        facts = {}
        for memory in self.store.memories:
            if memory.status.value == "active":
                facts[memory.key] = memory.value
        return facts

    def _answer_question(self, text: str, question_key: str) -> str:
        facts = self._active_memory_dict()
        if question_key == "profile":
            return (
                f"name={facts.get('name', 'unknown')}; "
                f"current_city={facts.get('current_city', 'unknown')}; "
                f"job={facts.get('job', 'unknown')}"
            )
        if question_key in facts:
            return facts[question_key]
        return self.analyzer.answer(text, facts)


class OpenWorldMemoryPatchAgent:
    def __init__(self, analyzer: LLMAnalyzer):
        self.store = MemoryStore()
        self.patches = PatchManager(self.store)
        self.analyzer = analyzer

    def respond(self, text: str) -> dict:
        decision = self.analyzer.route_open_world(text)
        events = [{
            "type": "route",
            "route": decision.route.value,
            "reason": decision.reason,
        }]

        if decision.candidate is not None:
            events[-1]["candidate"] = {
                "memory_type": decision.candidate.memory_type,
                "subject": decision.candidate.subject,
                "attribute": decision.candidate.attribute,
                "value": decision.candidate.value,
                "time_scope": decision.candidate.time_scope,
                "confidence": decision.candidate.confidence,
                "sensitivity": decision.candidate.sensitivity,
                "key": decision.candidate.key,
            }

        if decision.route in {MemoryRoute.REMEMBER, MemoryRoute.UPDATE} and decision.candidate is not None:
            self._apply_candidate(decision, text, events)
            return {"answer": "OK.", "events": events}

        if decision.route == MemoryRoute.CLARIFY:
            return {"answer": "Can you clarify what you mean?", "events": events}

        if decision.route == MemoryRoute.REJECT:
            return {"answer": "I will not store that.", "events": events}

        if decision.route == MemoryRoute.FORGET_REQUEST:
            return {"answer": "I need confirmation before forgetting stored memory.", "events": events}

        answer = self._answer(text)
        return {"answer": answer, "events": events}

    def _apply_candidate(self, decision, text: str, events: list[dict]) -> None:
        candidate = decision.candidate
        old = self.store.latest_active(candidate.key)
        if old is None:
            memory = self.store.upsert_fact(
                key=candidate.key,
                value=candidate.value,
                content=text,
                source="open_world",
            )
            memory.memory_type = candidate.memory_type
            memory.confidence = candidate.confidence
            memory.metadata.update({
                "subject": candidate.subject,
                "attribute": candidate.attribute,
                "time_scope": candidate.time_scope,
                "sensitivity": candidate.sensitivity,
                "route": decision.route.value,
            })
            events.append({
                "type": "memory_added",
                "key": candidate.key,
                "value": candidate.value,
                "memory_id": memory.memory_id,
            })
            return

        if old.value != candidate.value or decision.route == MemoryRoute.UPDATE:
            patch = self.patches.propose_memory_update(
                key=candidate.key,
                new_value=candidate.value,
                source_event=text,
                reason=f"open_world_{decision.route.value}",
            )
            patch = self.patches.verify_and_apply(patch)
            updated = self.store.latest_active(candidate.key)
            if updated is not None:
                updated.memory_type = candidate.memory_type
                updated.confidence = candidate.confidence
                updated.metadata.update({
                    "subject": candidate.subject,
                    "attribute": candidate.attribute,
                    "time_scope": candidate.time_scope,
                    "sensitivity": candidate.sensitivity,
                    "route": decision.route.value,
                })
            events.append({"type": "patch", "patch": asdict(patch)})

    def _active_memory_dict(self) -> dict[str, str]:
        facts = {}
        for memory in self.store.memories:
            if memory.status.value == "active":
                facts[memory.key] = memory.value
        return facts

    def _answer(self, text: str) -> str:
        facts = self._active_memory_dict()
        retrieved = self._retrieve(text, facts)
        if retrieved is not None:
            return retrieved
        return self.analyzer.answer_open_world(text, facts)

    def _retrieve(self, text: str, facts: dict[str, str]) -> str | None:
        """Generic retrieval: pick the active memory whose key/value tokens
        best overlap the question. No hardcoded key names, so it generalizes
        to memories the benchmark never anticipated.
        """
        if not facts:
            return None
        q_tokens = self._tokenize(text)
        if not q_tokens:
            return None

        best_key = None
        best_score = 0.0
        for key, value in facts.items():
            # Key tokens (split on dots/underscores) plus value tokens describe
            # what this memory is "about".
            key_tokens = self._tokenize(key.replace(".", " ").replace("_", " "))
            value_tokens = self._tokenize(value)
            about = key_tokens | value_tokens
            if not about:
                continue
            overlap = len(q_tokens & about)
            if overlap == 0:
                continue
            # Normalize by the memory's own token count so a long value doesn't
            # win just by having more tokens to collide with.
            score = overlap / (len(about) ** 0.5)
            if score > best_score:
                best_score = score
                best_key = key

        # At least one meaningful token overlapped -> retrieve the best match.
        # Otherwise defer to the LLM, which sees the full active-memory dict.
        if best_key is not None:
            return facts[best_key]
        return None

    _STOPWORDS = {
        "what", "where", "who", "which", "when", "why", "how", "is", "are",
        "do", "does", "did", "my", "me", "i", "the", "a", "an", "of", "in",
        "on", "to", "for", "now", "you", "your", "and", "that", "this", "it",
        "about", "please", "tell", "can", "could",
    }

    def _tokenize(self, text: str) -> set[str]:
        raw = re.findall(r"[a-z0-9]+", text.lower())
        return {tok for tok in raw if tok not in self._STOPWORDS and len(tok) > 1}


def _add_fact_without_archiving(self, key: str, value: str, content: str):
    from .schema import Memory

    return self.add(Memory(key=key, value=value, content=content))


setattr(MemoryStore, "add_fact_without_archiving", _add_fact_without_archiving)


# ---------------------------------------------------------------------------
# Task 8 baseline: naive RAG / vector-memory agent.
#
# This is the comparison strawman. It uses the SAME fact extractor as the other
# agents (so the only difference is the memory/retrieval strategy, not the
# parsing), but it stores facts in a flat bag-of-words vector index with NO
# verification and NO archive-don't-delete step. Updates are appended. Answers
# are produced by cosine-retrieving the most similar stored fact to the question.
#
# The point of this baseline: vector/semantic retrieval alone does NOT solve
# memory staleness. Without the verified-patch + archive layer, a correction
# just appends a second value for the same key, and retrieval can surface the
# stale one. Run it on the fixed-key benchmark alongside `memorypatch` to show
# the contribution is verification, not retrieval architecture.
# ---------------------------------------------------------------------------

import math


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _tfidf_embed(text: str, key: str = "") -> dict[str, float]:
    # Bag-of-words TF weighting (no corpus IDF — each doc is a stored fact).
    toks = _tokens(f"{key} {text}")
    vec: dict[str, float] = {}
    for t in toks:
        vec[t] = vec.get(t, 0.0) + 1.0
    return vec


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(w * b.get(t, 0.0) for t, w in a.items())
    na = math.sqrt(sum(w * w for w in a.values()))
    nb = math.sqrt(sum(w * w for w in b.values()))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


class VectorMemoryAgent:
    """Naive vector/retrieval memory: append-only, cosine retrieval, no verification."""

    def __init__(self):
        self.entries: list[dict] = []  # {key, value, text, vec}

    def respond(self, text: str) -> dict:
        events = []
        fact = extract_fact(text)
        if fact:
            key, value = fact
            # Append-only: a correction creates a SECOND entry for the same key.
            self.entries.append({
                "key": key,
                "value": value,
                "text": text,
                "vec": _tfidf_embed(text, key),
            })
            events.append({"type": "memory_added", "key": key, "value": value})

        question_key = extract_question_key(text)
        if question_key:
            answer = self._answer_question(question_key, text)
        else:
            answer = "OK."
        return {"answer": answer, "events": events}

    def _answer_question(self, question_key: str, text: str) -> str:
        if question_key == "profile":
            name = self._lookup("name")
            city = self._lookup("current_city")
            job = self._lookup("job")
            return f"name={name}; current_city={city}; job={job}"
        value = self._lookup(question_key)
        return value if value is not None else "I do not know."

    def _lookup(self, key: str) -> str | None:
        # Retrieve the most similar stored entry whose key matches, by cosine
        # similarity between the question and the stored fact. Because updates
        # append, an old and new value for the same key both exist; lexical
        # similarity can return either -> stale leakage is possible.
        query = _tfidf_embed(f"{key}", key)
        best: str | None = None
        best_sim = 0.0
        for e in self.entries:
            if e["key"] != key:
                continue
            sim = _cosine(query, e["vec"])
            if sim > best_sim:
                best_sim = sim
                best = e["value"]
        return best
