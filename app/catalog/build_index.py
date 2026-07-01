from __future__ import annotations

import pickle
from pathlib import Path

from app.catalog.parser import load_catalog
from app.retrieval.bm25_search import BM25Index
from app.retrieval.semantic_search import build_semantic_index


def build_indexes(
    catalog_path: Path,
    bm25_path: Path,
    faiss_path: Path,
    enable_semantic: bool = False,
    model_name: str = "all-MiniLM-L6-v2",
) -> None:
    assessments = load_catalog(catalog_path)
    bm25 = BM25Index.from_catalog(assessments)
    bm25_path.parent.mkdir(parents=True, exist_ok=True)
    with bm25_path.open("wb") as handle:
        pickle.dump(bm25, handle)

    if enable_semantic:
        build_semantic_index(assessments, faiss_path, model_name)

