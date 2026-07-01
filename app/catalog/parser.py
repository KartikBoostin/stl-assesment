from __future__ import annotations

import json
from pathlib import Path

from app.catalog.models import CatalogAssessment
from app.catalog.normalize import normalize_assessment
from app.utils.text import normalize_text


def load_catalog(path: Path | str) -> list[CatalogAssessment]:
    catalog_path = Path(path)
    if not catalog_path.exists():
        return []
    raw_items = json.JSONDecoder(strict=False).decode(catalog_path.read_text(encoding="utf-8"))
    assessments = [
        normalize_assessment(item)
        for item in raw_items
        if isinstance(item, dict) and item.get("status", "ok") == "ok"
    ]
    return deduplicate_catalog(assessments)


def save_catalog(path: Path | str, assessments: list[CatalogAssessment]) -> None:
    catalog_path = Path(path)
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [assessment.model_dump(mode="json") for assessment in deduplicate_catalog(assessments)]
    catalog_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def deduplicate_catalog(assessments: list[CatalogAssessment]) -> list[CatalogAssessment]:
    seen: set[str] = set()
    output: list[CatalogAssessment] = []
    for assessment in assessments:
        key = normalize_text(f"{assessment.name} {assessment.url}")
        if key and key not in seen:
            seen.add(key)
            output.append(assessment)
    return output
