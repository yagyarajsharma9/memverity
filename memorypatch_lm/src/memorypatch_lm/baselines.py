from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional
from .extractors import extract_fact, extract_question_key, is_correction
@dataclass
class DCRFact:
    key: str
    value: str
    timestamp: int  # insertion order
    content: str
class DCRBaselineAgent:
    """Deterministic Conflict Resolution (DCR) baseline.

    Stores every fact with a timestamp (insertion order).
    On query, retrieves all values for the key and returns the one with max(timestamp)
    — the DCR max(serial) aggregator.

    Does NOT do patch verification, does NOT archive (it just keeps the latest).
    Has the same .respond(text) -> {"answer", "events"} interface as the other agents
    so it plugs into the existing harness.
    """

    def __init__(self):
        # Maps key -> most recent fact (for efficiency, we only keep latest)
        self.latest_facts: Dict[str, DCRFact] = {}
        self.timestamp = 0

    def respond(self, text: str) -> dict:
        events = []
        fact = extract_fact(text)
        correction = is_correction(text)

        route = None
        if fact:
            key, value = fact
            self.timestamp += 1
            # Replace with latest
            self.latest_facts[key] = DCRFact(
                key=key,
                value=value,
                timestamp=self.timestamp,
                content=text,
            )
            events.append({"type": "memory_added", "key": key, "value": value})
            route = "update" if correction else "remember"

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
            # For profile, show latest values for known keys
            name = self._get_latest_value("name")
            city = self._get_latest_value("current_city")
            job = self._get_latest_value("job")
            return f"name={name}; current_city={city}; job={job}"

        value = self._get_latest_value(question_key)
        return value if value is not None else "I do not know."

    def _get_latest_value(self, key: str) -> Optional[str]:
        # Return the latest value for a key
        fact = self.latest_facts.get(key)
        return fact.value if fact else None

    # For compatibility with the evaluation harness
    def get_all_facts(self) -> list[DCRFact]:
        """Return all facts in insertion order (for debugging/evaluation)."""
        return sorted(self.latest_facts.values(), key=lambda f: f.timestamp)