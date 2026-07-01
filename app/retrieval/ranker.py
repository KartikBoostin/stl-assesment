from __future__ import annotations

from app.agent.constraints import HiringContext
from app.catalog.models import CatalogAssessment
from app.utils.text import normalize_text, overlap_score, tokenize


def rank_assessments(
    context: HiringContext,
    candidates: list[tuple[CatalogAssessment, float]],
    top_k: int,
) -> list[CatalogAssessment]:
    scored = [
        (assessment, _weighted_score(context, assessment, retrieval_score))
        for assessment, retrieval_score in candidates
        if _passes_hard_filters(context, assessment)
    ]
    scored.sort(key=lambda item: (item[1], item[0].name), reverse=True)
    ordered = _ensure_required_type_coverage(context, scored, top_k)
    seen_urls: set[str] = set()
    output: list[CatalogAssessment] = []
    for assessment, _score in ordered:
        url = str(assessment.url)
        if url in seen_urls:
            continue
        seen_urls.add(url)
        output.append(assessment)
        if len(output) >= top_k:
            break
    return output


def _ensure_required_type_coverage(
    context: HiringContext,
    scored: list[tuple[CatalogAssessment, float]],
    top_k: int,
) -> list[tuple[CatalogAssessment, float]]:
    if not context.required_test_types:
        return scored
    selected = scored[:top_k]
    selected_urls = {str(assessment.url) for assessment, _score in selected}
    for required_type in context.required_test_types:
        required = normalize_text(required_type)
        if any(required in {normalize_text(item) for item in assessment.test_types} for assessment, _score in selected):
            continue
        replacement = next(
            (
                item
                for item in scored
                if required in {normalize_text(test_type) for test_type in item[0].test_types}
                and str(item[0].url) not in selected_urls
            ),
            None,
        )
        if replacement is None:
            continue
        if len(selected) >= top_k:
            selected[-1] = replacement
        else:
            selected.append(replacement)
        selected_urls.add(str(replacement[0].url))
    remaining = [item for item in scored if str(item[0].url) not in selected_urls]
    return selected + remaining


def _weighted_score(
    context: HiringContext,
    assessment: CatalogAssessment,
    retrieval_score: float,
) -> float:
    return (
        0.45 * _role_fit(context, assessment)
        + 0.30 * _skill_fit(context, assessment)
        + 0.15 * _test_type_fit(context, assessment)
        + 0.05 * _seniority_fit(context, assessment)
        + 0.05 * _keyword_fit(context, assessment, retrieval_score)
    )


def _passes_hard_filters(context: HiringContext, assessment: CatalogAssessment) -> bool:
    assessment_types = {normalize_text(item) for item in assessment.test_types}
    excluded = {normalize_text(item) for item in context.excluded_test_types}
    if assessment_types & excluded:
        return False
    for negative in context.negative_constraints:
        if normalize_text(negative) in normalize_text(assessment.searchable_text):
            return False
    if not _matches_positive_constraints(context, assessment):
        return False
    return True


def _matches_positive_constraints(context: HiringContext, assessment: CatalogAssessment) -> bool:
    searchable = normalize_text(assessment.searchable_text)
    searchable_tokens = set(tokenize(searchable))
    skill_match = any(
        _term_matches(normalize_text(skill), searchable, searchable_tokens)
        for skill in context.skills
    )
    type_match = bool(
        {normalize_text(item) for item in context.required_test_types}
        & {normalize_text(item) for item in assessment.test_types}
    )
    if context.skills and context.required_test_types:
        return skill_match or type_match
    if context.skills:
        return skill_match
    if context.required_test_types:
        return type_match
    return True


def _term_matches(term: str, searchable: str, searchable_tokens: set[str]) -> bool:
    if not term:
        return False
    term_tokens = tokenize(term)
    if len(term_tokens) <= 1:
        return term in searchable_tokens
    return term in searchable


def _role_fit(context: HiringContext, assessment: CatalogAssessment) -> float:
    if not context.role:
        return 0.5
    role_tokens = tokenize(context.role)
    searchable = tokenize(assessment.searchable_text)
    return overlap_score(role_tokens, searchable)


def _skill_fit(context: HiringContext, assessment: CatalogAssessment) -> float:
    if not context.skills:
        return 0.5
    return overlap_score(context.skills, assessment.skills + assessment.keywords + tokenize(assessment.description))


def _test_type_fit(context: HiringContext, assessment: CatalogAssessment) -> float:
    if not context.required_test_types:
        return 0.5
    return overlap_score(context.required_test_types, assessment.test_types)


def _seniority_fit(context: HiringContext, assessment: CatalogAssessment) -> float:
    if not context.seniority:
        return 0.5
    return 1.0 if normalize_text(context.seniority) in {normalize_text(item) for item in assessment.job_levels} else 0.0


def _keyword_fit(
    context: HiringContext,
    assessment: CatalogAssessment,
    retrieval_score: float,
) -> float:
    query_tokens = tokenize(context.query_text())
    assessment_tokens = tokenize(assessment.searchable_text)
    overlap = overlap_score(query_tokens, assessment_tokens)
    normalized_retrieval = min(retrieval_score / 10.0, 1.0)
    return max(overlap, normalized_retrieval)
