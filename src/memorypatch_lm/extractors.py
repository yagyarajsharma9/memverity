from __future__ import annotations

import re


FACT_PATTERNS = [
    (re.compile(r"\bmy name is ([A-Za-z][A-Za-z ]{1,40})", re.I), "name"),
    (re.compile(r"\bpeople call me ([A-Za-z][A-Za-z ]{1,40})", re.I), "name"),
    (re.compile(r"\bi live in ([A-Za-z][A-Za-z ]{1,40})", re.I), "current_city"),
    (re.compile(r"\bi have been staying in ([A-Za-z][A-Za-z ]{1,40})", re.I), "current_city"),
    (re.compile(r"\bi moved to ([A-Za-z][A-Za-z ]{1,40})", re.I), "current_city"),
    (re.compile(r"\bmoving to ([A-Za-z][A-Za-z ]{1,40}) office", re.I), "current_city"),
    (re.compile(r"\bi live in ([A-Za-z][A-Za-z0-9_]{1,40})", re.I), "current_city"),
    (re.compile(r"\bmy current city is ([A-Za-z][A-Za-z ]{1,40})", re.I), "current_city"),
    (re.compile(r"\bmy job is ([A-Za-z][A-Za-z ]{1,40})", re.I), "job"),
    (re.compile(r"\bi work as an? ([A-Za-z][A-Za-z ]{1,40})", re.I), "job"),
    (re.compile(r"\bworking as an? ([A-Za-z][A-Za-z ]{1,40})", re.I), "job"),
    (re.compile(r"\bi prefer ([A-Za-z][A-Za-z ]{1,60})", re.I), "preference"),
    (re.compile(r"\bmy project is ([A-Za-z][A-Za-z0-9 _-]{1,60})", re.I), "project"),
    (re.compile(r"\bcurrent project is ([A-Za-z][A-Za-z0-9 _-]{1,60})", re.I), "project"),
]

QUESTION_PATTERNS = [
    (re.compile(r"\bwhat is my name\b", re.I), "name"),
    (re.compile(r"\bwhere do i live\b", re.I), "current_city"),
    (re.compile(r"\bwhere am i based\b", re.I), "current_city"),
    (re.compile(r"\bwhat is my current city\b", re.I), "current_city"),
    (re.compile(r"\bwhich city should i check weather for\b", re.I), "current_city"),
    (re.compile(r"\brecommend restaurants near me\b", re.I), "current_city"),
    (re.compile(r"\bwhat is my job\b", re.I), "job"),
    (re.compile(r"\bwhat do i prefer\b", re.I), "preference"),
    (re.compile(r"\bwhat is my project\b", re.I), "project"),
    (re.compile(r"\bwhat is my current project\b", re.I), "project"),
    (re.compile(r"\btell me about my current profile\b", re.I), "profile"),
]

CORRECTION_MARKERS = [
    "no,",
    "wrong",
    "actually",
    "correction",
    "the correct",
    "not anymore",
    "forget",
]


def clean_value(value: str) -> str:
    value = re.sub(r"[.?!,]+$", "", value.strip())
    value = re.sub(r"\s+(for|starting|now|at|in)\b.*$", "", value, flags=re.I)
    return " ".join(value.split())


def extract_fact(text: str) -> tuple[str, str] | None:
    for pattern, key in FACT_PATTERNS:
        match = pattern.search(text)
        if match:
            return key, clean_value(match.group(1))
    return None


def extract_question_key(text: str) -> str | None:
    for pattern, key in QUESTION_PATTERNS:
        if pattern.search(text):
            return key
    return None


def is_correction(text: str) -> bool:
    lower = text.lower()
    return any(marker in lower for marker in CORRECTION_MARKERS)
