from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError

from app.agent.conversation import handle_conversation
from app.config import get_settings
from app.schemas.request import Message
from app.schemas.response import ChatResponse
from app.services.recommender import RecommenderService


CONVERSATIONS = [
    {
        "messages": [Message(role="user", content="Hiring a mid level Java developer.")],
        "expected_terms": ["java"],
    },
    {
        "messages": [
            Message(role="user", content="Hiring a Java developer."),
            Message(role="assistant", content="Here are SHL assessments that match."),
            Message(role="user", content="Actually add personality tests."),
        ],
        "expected_terms": ["opq", "personality"],
    },
    {
        "messages": [Message(role="user", content="Compare OPQ and GSA")],
        "expected_terms": ["opq", "global skills"],
    },
]


def main() -> None:
    service = RecommenderService(get_settings())
    schema_violations = 0
    hallucinated_urls = 0
    recall_hits = 0
    latencies: list[float] = []

    catalog_urls = {str(item.url) for item in service.catalog}

    for scenario in CONVERSATIONS:
        started = time.perf_counter()
        response = handle_conversation(scenario["messages"], service)
        latencies.append(time.perf_counter() - started)
        try:
            ChatResponse.model_validate(response.model_dump())
        except ValidationError:
            schema_violations += 1
        if any(str(rec.url) not in catalog_urls for rec in response.recommendations):
            hallucinated_urls += 1
        response_text = " ".join(
            [
                response.reply,
                *[
                    f"{rec.name} {rec.test_type}"
                    for rec in response.recommendations
                ],
            ]
        ).lower()
        if any(term in response_text for term in scenario["expected_terms"]):
            recall_hits += 1

    total = len(CONVERSATIONS)
    print(f"Recall@10 proxy: {recall_hits / total:.2f}")
    print(f"Average turns: {sum(len(item['messages']) for item in CONVERSATIONS) / total:.2f}")
    print(f"Schema violations: {schema_violations}")
    print(f"Hallucinated URLs: {hallucinated_urls}")
    print(f"Latency: {sum(latencies) / total:.4f}s avg")


if __name__ == "__main__":
    main()
