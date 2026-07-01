from __future__ import annotations

from dataclasses import dataclass

from app.catalog.models import CatalogAssessment
from app.utils.text import tokenize

try:
    from rank_bm25 import BM25Okapi
except ImportError:  # pragma: no cover - exercised only without optional dependency
    BM25Okapi = None  # type: ignore[assignment]


@dataclass
class BM25Index:
    documents: list[list[str]]

    @classmethod
    def from_catalog(cls, assessments: list[CatalogAssessment]) -> "BM25Index":
        return cls([tokenize(assessment.searchable_text) for assessment in assessments])

    def search(
        self,
        query: str,
        assessments: list[CatalogAssessment],
        top_k: int = 20,
    ) -> list[tuple[CatalogAssessment, float]]:
        if not assessments:
            return []
        query_tokens = tokenize(query)
        if not query_tokens:
            return [(assessment, 0.0) for assessment in assessments[:top_k]]
        if BM25Okapi is not None:
            bm25 = BM25Okapi(self.documents)
            scores = bm25.get_scores(query_tokens)
        else:
            scores = [_fallback_score(query_tokens, doc) for doc in self.documents]
        ranked = sorted(zip(assessments, scores), key=lambda item: float(item[1]), reverse=True)
        return [(assessment, float(score)) for assessment, score in ranked[:top_k]]


class BM25Search:
    def __init__(self, assessments: list[CatalogAssessment]) -> None:
        self.assessments = assessments
        self.index = BM25Index.from_catalog(assessments)

    def search(self, query: str, top_k: int = 20) -> list[tuple[CatalogAssessment, float]]:
        return self.index.search(query, self.assessments, top_k)


def _fallback_score(query_tokens: list[str], doc_tokens: list[str]) -> float:
    doc_set = set(doc_tokens)
    return float(sum(1 for token in query_tokens if token in doc_set))

