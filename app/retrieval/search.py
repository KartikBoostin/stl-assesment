from __future__ import annotations

from app.catalog.models import CatalogAssessment
from app.retrieval.bm25_search import BM25Search
from app.retrieval.semantic_search import SemanticSearch
from app.utils.text import normalize_text


class HybridSearch:
    def __init__(
        self,
        assessments: list[CatalogAssessment],
        enable_semantic: bool = False,
        semantic_model_name: str = "all-MiniLM-L6-v2",
    ) -> None:
        self.assessments = assessments
        self.bm25 = BM25Search(assessments)
        self.semantic = (
            SemanticSearch(assessments, semantic_model_name) if enable_semantic else None
        )

    def search(self, query: str, top_k: int = 30) -> list[tuple[CatalogAssessment, float]]:
        combined: dict[str, tuple[CatalogAssessment, float]] = {}
        for assessment, score in self.bm25.search(query, top_k=top_k):
            combined[str(assessment.url)] = (assessment, score)
        if self.semantic is not None:
            for assessment, score in self.semantic.search(query, top_k=top_k):
                key = str(assessment.url)
                existing = combined.get(key)
                combined[key] = (assessment, (existing[1] if existing else 0.0) + score)
        ranked = sorted(
            combined.values(),
            key=lambda item: (item[1], normalize_text(item[0].name)),
            reverse=True,
        )
        return ranked[:top_k]

