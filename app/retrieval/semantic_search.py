from __future__ import annotations

from pathlib import Path

from app.catalog.models import CatalogAssessment


class SemanticSearch:
    def __init__(self, assessments: list[CatalogAssessment], model_name: str) -> None:
        try:
            import faiss  # noqa: F401
            from sentence_transformers import SentenceTransformer
        except ImportError:
            self.model = None
            self.assessments = assessments
            return
        self.assessments = assessments
        self.model = SentenceTransformer(model_name)
        self.embeddings = self.model.encode(
            [assessment.searchable_text for assessment in assessments],
            normalize_embeddings=True,
            show_progress_bar=False,
        )

    def search(self, query: str, top_k: int = 20) -> list[tuple[CatalogAssessment, float]]:
        if self.model is None or not self.assessments:
            return []
        import numpy as np

        query_vector = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
        scores = np.dot(self.embeddings, query_vector)
        ranked_indices = scores.argsort()[::-1][:top_k]
        return [(self.assessments[int(index)], float(scores[int(index)])) for index in ranked_indices]


def build_semantic_index(
    assessments: list[CatalogAssessment],
    faiss_path: Path,
    model_name: str,
) -> None:
    try:
        import faiss
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError("Install sentence-transformers and faiss-cpu to build semantic index") from exc

    model = SentenceTransformer(model_name)
    embeddings = model.encode(
        [assessment.searchable_text for assessment in assessments],
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    faiss_path.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(faiss_path))

