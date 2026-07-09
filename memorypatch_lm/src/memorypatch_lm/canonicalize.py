"""Canonicalization of knowledge-claim keys (Task 5).

Qwen's claim extractor sometimes emits noisy keys like
`memory_controller_for_small_llm_agents` or `keep_old_memories_archived`.
Those are fine for a prototype but weak for research: the same fact can land
under many different keys, so cross-source grouping and updates miss each other.

This module normalizes any raw key into a stable, dot-separated canonical form
approximating `domain.entity.attribute`:

- lowercase
- dot-separated hierarchy; spaces, hyphens and underscores are treated as word
  separators (snake_case phrases become dotted)
- each segment matches ``[a-z0-9]+``
- filler/stopword segments removed (the, of, for, a, ...)
- consecutive duplicate segments collapsed
- capped to 3 segments: when more remain, keep the first (domain) plus the last
  two (entity, attribute), because the specific attribute is usually last

The rule is deterministic and idempotent: ``canonicalize_key(canonicalize_key(x))
== canonicalize_key(x)``, and an already-canonical key such as
``ai.memorypatch.goal`` passes through unchanged.
"""
from __future__ import annotations

import re

# Words that carry no addressing value in a key. Kept small and domain-agnostic
# so canonicalization does not silently drop meaningful tokens.
KEY_STOPWORDS = {
    "the", "a", "an", "of", "for", "to", "is", "are", "and", "or", "with",
    "in", "on", "at", "by", "that", "this", "it", "be", "will", "would",
    "should", "can", "as", "from", "into", "about", "your", "our", "its",
    "their", "these", "those", "was", "were", "has", "have", "had",
}

_MAX_SEGMENTS = 3


def _tokens(raw_key: str) -> list[str]:
    """Lowercase and split a raw key into alnum tokens.

    Dots, spaces, hyphens and underscores all act as separators, so both a
    dotted key (``ai.memorypatch.goal``) and a snake_case phrase
    (``keep_old_memories_archived``) reduce to the same token stream.
    """
    lowered = raw_key.strip().lower()
    return re.findall(r"[a-z0-9]+", lowered)


def _drop_consecutive_duplicates(tokens: list[str]) -> list[str]:
    out: list[str] = []
    for tok in tokens:
        if not out or out[-1] != tok:
            out.append(tok)
    return out


def _cap(tokens: list[str]) -> list[str]:
    """Cap to _MAX_SEGMENTS: first token (domain) plus the last two."""
    if len(tokens) <= _MAX_SEGMENTS:
        return tokens
    return [tokens[0], tokens[-2], tokens[-1]]


def canonicalize_key(raw_key: str) -> str:
    """Return the canonical dot-separated form of ``raw_key``.

    Falls back to ``"misc"`` if nothing usable remains (e.g. a key that was all
    punctuation or all stopwords), so the result is always a valid key.
    """
    tokens = _tokens(raw_key)
    meaningful = [t for t in tokens if t not in KEY_STOPWORDS]
    # If stripping stopwords removed everything, keep the raw tokens rather than
    # inventing an empty key.
    if not meaningful:
        meaningful = tokens
    meaningful = _drop_consecutive_duplicates(meaningful)
    meaningful = _cap(meaningful)
    return ".".join(meaningful) if meaningful else "misc"


def is_canonical(key: str) -> bool:
    """True if ``key`` is already in canonical form (idempotency check)."""
    return canonicalize_key(key) == key
