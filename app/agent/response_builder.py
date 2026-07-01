from __future__ import annotations

from app.catalog.models import CatalogAssessment
from app.schemas.response import ChatResponse, Recommendation
from app.utils.constants import REFUSAL_REPLY


def refusal_response() -> ChatResponse:
    return ChatResponse(reply=REFUSAL_REPLY, recommendations=[], end_of_conversation=False)


def clarification_response(question: str) -> ChatResponse:
    return ChatResponse(reply=question, recommendations=[], end_of_conversation=False)


def recommendation_response(assessments: list[CatalogAssessment]) -> ChatResponse:
    recommendations = [
        Recommendation(
            name=assessment.name,
            url=assessment.url,
            test_type=assessment.primary_test_type,
        )
        for assessment in assessments[:10]
    ]
    reply = "Here are SHL assessments that match the current requirements."
    if not recommendations:
        reply = "I need one more detail to avoid guessing: which role, skill, or assessment type should I target?"
    return ChatResponse(
        reply=reply,
        recommendations=recommendations,
        end_of_conversation=False,
    )


def comparison_response(reply: str, assessments: list[CatalogAssessment]) -> ChatResponse:
    recommendations = [
        Recommendation(
            name=assessment.name,
            url=assessment.url,
            test_type=assessment.primary_test_type,
        )
        for assessment in assessments[:10]
    ]
    return ChatResponse(reply=reply, recommendations=recommendations, end_of_conversation=False)

