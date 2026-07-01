from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.catalog.build_index import build_indexes
from app.config import get_settings


def main() -> None:
    settings = get_settings()
    build_indexes(
        catalog_path=settings.catalog_path,
        bm25_path=settings.bm25_path,
        faiss_path=settings.faiss_path,
        enable_semantic=settings.enable_semantic_search,
        model_name=settings.semantic_model_name,
    )
    print("Indexes built")


if __name__ == "__main__":
    main()
