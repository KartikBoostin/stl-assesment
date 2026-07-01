from __future__ import annotations

import re

from app.agent.constraints import extract_constraints
from app.agent.intent import Intent, detect_intent
from app.agent.policy import (
    clarification_question,
    should_ask_clarification,
    should_compare,
    should_refuse,
)
from app.agent.response_builder import (
    clarification_response,
    comparison_response,
    refusal_response,
)
from app.retrieval.compare import build_comparison_reply, find_assessments_by_names
from app.schemas.request import Message
from app.schemas.response import ChatResponse


def handle_conversation(messages: list[Message], recommender: "RecommenderService") -> ChatResponse:
    intent = detect_intent(messages)
    if should_refuse(intent):
        return refusal_response()

    context = extract_constraints(messages)

    if should_compare(intent):
        names = extract_comparison_names(_latest_user_message(messages))
        matches = find_assessments_by_names(recommender.catalog, names)
        return comparison_response(build_comparison_reply(matches), matches)

    if should_ask_clarification(intent, context):
        return clarification_response(clarification_question(context))

    return recommender.recommend(context)


def extract_comparison_names(text: str) -> list[str]:
    cleaned = re.sub(r"\b(compare|difference between|differences between)\b", "", text, flags=re.I)
    parts = re.split(r"\s+(?:and|vs\.?|versus)\s+", cleaned, flags=re.I)
    return [part.strip(" ?.,") for part in parts if part.strip(" ?.,")]


def _latest_user_message(messages: list[Message]) -> str:
    for message in reversed(messages):
        if message.role == "user":
            return message.content
    return ""


from app.services.recommender import RecommenderService  # noqa: E402  circular typing helper

