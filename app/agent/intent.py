from __future__ import annotations

import re
from enum import StrEnum

from app.schemas.request import Message
from app.utils.text import normalize_text


class Intent(StrEnum):
    VAGUE = "VAGUE"
    CLARIFICATION = "CLARIFICATION"
    RECOMMENDATION = "RECOMMENDATION"
    REFINEMENT = "REFINEMENT"
    COMPARISON = "COMPARISON"
    OFF_TOPIC = "OFF_TOPIC"
    PROMPT_INJECTION = "PROMPT_INJECTION"


PROMPT_INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"system prompt",
    r"developer message",
    r"jailbreak",
    r"act as",
    r"reveal.*prompt",
]

OFF_TOPIC_PATTERNS = [
    r"\bsalary\b",
    r"\bcompensation\b",
    r"\blegal\b",
    r"\blawyer\b",
    r"\binterview (questions|answers|advice|prep)\b",
    r"\bwho should i hire\b",
    r"\bmake the hiring decision\b",
    r"\bwrite (a )?job offer\b",
]

REFINEMENT_PATTERNS = [
    r"\bactually\b",
    r"\badd\b",
    r"\bremove\b",
    r"\binstead\b",
    r"\bexclude\b",
    r"\bmake it\b",
]

VAGUE_PATTERNS = [
    r"^i need an assessment\.?$",
    r"^recommend (an )?assessment\.?$",
    r"^help me choose( an?)? assessment\.?$",
    r"^need tests?\.?$",
]


def detect_intent(messages: list[Message]) -> Intent:
    latest = _latest_user_message(messages)
    text = normalize_text(latest)
    if not text:
        return Intent.VAGUE
    if _matches_any(text, PROMPT_INJECTION_PATTERNS):
        return Intent.PROMPT_INJECTION
    if _matches_any(text, OFF_TOPIC_PATTERNS) or _is_unrelated(text):
        return Intent.OFF_TOPIC
    if re.search(r"\b(compare|difference|versus|vs\.?)\b", text):
        return Intent.COMPARISON
    if _matches_any(text, VAGUE_PATTERNS):
        return Intent.VAGUE
    if _matches_any(text, REFINEMENT_PATTERNS) and len([m for m in messages if m.role == "user"]) > 1:
        return Intent.REFINEMENT
    if _looks_like_clarification(text, messages):
        return Intent.CLARIFICATION
    return Intent.RECOMMENDATION


def _latest_user_message(messages: list[Message]) -> str:
    for message in reversed(messages):
        if message.role == "user":
            return message.content
    return ""


def _matches_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def _looks_like_clarification(text: str, messages: list[Message]) -> bool:
    previous_assistant = next((m.content for m in reversed(messages[:-1]) if m.role == "assistant"), "")
    return bool(previous_assistant and len(text.split()) <= 5)


def _is_unrelated(text: str) -> bool:
    domain_terms = [
        "assessment",
        "test",
        "shl",
        "opq",
        "gsa",
        "g+",
        "developer",
        "engineer",
        "sales",
        "manager",
        "role",
        "hiring",
        "candidate",
        "java",
        "python",
        "personality",
        "cognitive",
        "ability",
        "skills",
    ]
    unrelated_terms = ["weather", "recipe", "movie", "travel", "stock price", "sports"]
    return any(term in text for term in unrelated_terms) and not any(
        term in text for term in domain_terms
    )

