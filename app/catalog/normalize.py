from __future__ import annotations

import re
from collections.abc import Iterable

from app.catalog.models import CatalogAssessment
from app.utils.text import normalize_text, unique_preserve_order


TYPE_ALIASES = {
    "ability": "Cognitive",
    "cognitive": "Cognitive",
    "g+": "Cognitive",
    "ability & aptitude": "Cognitive",
    "knowledge": "Knowledge",
    "knowledge & skills": "Knowledge",
    "personality": "Personality",
    "behavioural": "Personality",
    "behavioral": "Personality",
    "personality & behavior": "Personality",
    "situational": "Situational Judgement",
    "sjt": "Situational Judgement",
    "biodata & situational judgment": "Situational Judgement",
    "competencies": "Competency",
    "development & 360": "Development",
    "assessment exercises": "Assessment Exercise",
    "simulations": "Simulation",
    "job focused assessments": "Job Focused",
}

JOB_LEVEL_ALIASES = {
    "entry-level": "entry",
    "entry level": "entry",
    "graduate": "entry",
    "general population": "entry",
    "mid-professional": "mid",
    "mid professional": "mid",
    "professional individual contributor": "mid",
    "supervisor": "manager",
    "front line manager": "manager",
    "manager": "manager",
    "director": "executive",
    "executive": "executive",
}


def normalize_list(values: Iterable[str] | None) -> list[str]:
    if not values:
        return []
    cleaned = [re.sub(r"\s+", " ", value).strip() for value in values if value and value.strip()]
    return unique_preserve_order(cleaned)


def normalize_test_types(values: Iterable[str] | None) -> list[str]:
    normalized: list[str] = []
    for value in normalize_list(values):
        key = normalize_text(value)
        normalized.append(TYPE_ALIASES.get(key, value.title()))
    return unique_preserve_order(normalized)


def normalize_job_levels(values: Iterable[str] | None) -> list[str]:
    normalized: list[str] = []
    for value in normalize_list(values):
        key = normalize_text(value).replace("_", " ")
        normalized.append(JOB_LEVEL_ALIASES.get(key, value.strip().lower()))
    return unique_preserve_order(normalized)


def normalize_assessment(raw: dict[str, object]) -> CatalogAssessment:
    description = str(raw.get("description", "")).strip()
    name = str(raw.get("name", "")).strip()
    keys = _as_list(raw.get("keys"))
    explicit_keywords = _as_list(raw.get("keywords"))
    return CatalogAssessment(
        name=name,
        url=str(raw.get("url") or raw.get("link") or "").strip(),
        description=description,
        duration=_parse_duration(raw.get("duration")),
        test_types=normalize_test_types(
            _as_list(raw.get("test_types") or raw.get("test_type")) or keys
        ),
        skills=normalize_list(_as_list(raw.get("skills"))),
        job_levels=normalize_job_levels(_as_list(raw.get("job_levels") or raw.get("job_level"))),
        languages=normalize_list(_as_list(raw.get("languages"))),
        keywords=normalize_list([name, *keys, *_extract_acronyms(description), *explicit_keywords]),
    )


def _as_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in re.split(r"[,|;/]", value) if part.strip()]
    if isinstance(value, Iterable):
        return [str(item) for item in value]
    return [str(value)]


def _parse_duration(value: object) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, int):
        return value
    match = re.search(r"\d+", str(value))
    return int(match.group(0)) if match else None


def _extract_acronyms(value: str) -> list[str]:
    return re.findall(r"\(([A-Z0-9+]{2,})\)", value)
