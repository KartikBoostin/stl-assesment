from __future__ import annotations

from pathlib import Path

from app.agent.constraints import HiringContext
from app.catalog.models import CatalogAssessment
from app.catalog.parser import load_catalog
from app.config import Settings
from app.retrieval.ranker import rank_assessments
from app.retrieval.search import HybridSearch
from app.schemas.response import ChatResponse
from app.agent.response_builder import clarification_response, recommendation_response
from app.utils.constants import MAX_RECOMMENDATIONS


class RecommenderService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.catalog = load_catalog(Path(settings.catalog_path))
        self.searcher = HybridSearch(
            self.catalog,
            enable_semantic=settings.enable_semantic_search,
            semantic_model_name=settings.semantic_model_name,
        )

    def recommend(self, context: HiringContext) -> ChatResponse:
        candidates = self.searcher.search(context.query_text(), top_k=30)
        ranked = rank_assessments(context, candidates, top_k=MAX_RECOMMENDATIONS)
        if not ranked and self.catalog:
            ranked = rank_assessments(
                context,
                [(assessment, 0.0) for assessment in self.catalog],
                top_k=MAX_RECOMMENDATIONS,
            )
        if not ranked:
            return clarification_response(
                "I do not have a usable SHL catalog yet. Build the catalog before requesting recommendations."
            )
        return recommendation_response(ranked)

