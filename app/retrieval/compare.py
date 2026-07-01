from __future__ import annotations

from difflib import SequenceMatcher
import re

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - fallback for minimal environments
    fuzz = None

from app.catalog.models import CatalogAssessment
from app.utils.text import normalize_text


def find_assessments_by_names(
    catalog: list[CatalogAssessment],
    names: list[str],
) -> list[CatalogAssessment]:
    matches: list[CatalogAssessment] = []
    for name in names:
        best: tuple[CatalogAssessment, float] | None = None
        query = normalize_text(name)
        for assessment in catalog:
            score = _match_score(query, assessment)
            if best is None or score > best[1]:
                best = (assessment, float(score))
        if best and best[1] >= 70 and best[0] not in matches:
            matches.append(best[0])
    return matches


def _partial_ratio(left: str, right: str) -> float:
    if fuzz is not None:
        return float(fuzz.partial_ratio(left, right))
    if not left or not right:
        return 0.0
    if left in right:
        return 100.0
    return SequenceMatcher(None, left, right).ratio() * 100.0


def _match_score(query: str, assessment: CatalogAssessment) -> float:
    name = normalize_text(assessment.name)
    keywords = [normalize_text(item) for item in assessment.keywords]
    name_tokens = set(re.findall(r"[a-z0-9+]+", name))
    if query == name or query in name_tokens:
        return 130.0
    if query and query in name:
        return 120.0
    if query == _initialism(name):
        return 115.0
    if query in keywords:
        return 110.0
    return max(_partial_ratio(query, name), _partial_ratio(query, " ".join(keywords)))


def _initialism(value: str) -> str:
    stopwords = {"and", "of", "the", "for", "with", "report", "test"}
    tokens = [token for token in re.findall(r"[a-z0-9]+", value) if token not in stopwords]
    return "".join(token[0] for token in tokens)


def build_comparison_reply(assessments: list[CatalogAssessment]) -> str:
    if len(assessments) < 2:
        return "I could not confidently find both assessments in the catalog. Which exact SHL assessments should I compare?"
    chunks = ["Here is a catalog-field comparison:"]
    for assessment in assessments[:4]:
        chunks.append(
            (
                f"{assessment.name}: type={', '.join(assessment.test_types) or 'Not listed'}; "
                f"duration={assessment.duration or 'Not listed'} minutes; "
                f"skills={', '.join(assessment.skills) or 'Not listed'}; "
                f"levels={', '.join(assessment.job_levels) or 'Not listed'}; "
                f"languages={', '.join(assessment.languages) or 'Not listed'}."
            )
        )
    return " ".join(chunks)
