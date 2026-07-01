from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_name: str = "Conversational SHL Assessment Recommender"
    catalog_path: Path = Field(default=Path("data/catalog.json"))
    bm25_path: Path = Field(default=Path("data/bm25.pkl"))
    faiss_path: Path = Field(default=Path("data/catalog.faiss"))
    enable_semantic_search: bool = Field(default=False)
    semantic_model_name: str = Field(default="all-MiniLM-L6-v2")


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "Conversational SHL Assessment Recommender"),
        catalog_path=Path(os.getenv("CATALOG_PATH", "data/catalog.json")),
        bm25_path=Path(os.getenv("BM25_PATH", "data/bm25.pkl")),
        faiss_path=Path(os.getenv("FAISS_PATH", "data/catalog.faiss")),
        enable_semantic_search=os.getenv("ENABLE_SEMANTIC_SEARCH", "false").lower()
        in {"1", "true", "yes"},
        semantic_model_name=os.getenv("SEMANTIC_MODEL_NAME", "all-MiniLM-L6-v2"),
    )
