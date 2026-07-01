from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.schemas.request import Message
from app.utils.text import normalize_text, tokenize, unique_preserve_order


ROLE_PATTERNS = [
    r"hiring (?:a|an|for)?\s*(?P<role>[a-z0-9+#. ]+?)(?: with| who| that|,|\.|$)",
    r"need (?:a|an)?\s*(?P<role>[a-z0-9+#. ]+?)(?: assessment| test| with|,|\.|$)",
    r"for (?:a|an)?\s*(?P<role>[a-z0-9+#. ]+?)(?: role| position| job| with|,|\.|$)",
]

SKILL_KEYWORDS = {
    "java",
    "python",
    "javascript",
    "sql",
    "selenium",
    "react",
    "communication",
    "sales",
    "leadership",
    "problem solving",
    "numerical",
    "verbal",
    "deductive",
    "inductive",
    "agile",
    "coding",
}

SENIORITY_ALIASES = {
    "entry": "entry",
    "junior": "entry",
    "graduate": "entry",
    "mid": "mid",
    "middle": "mid",
    "senior": "senior",
    "lead": "senior",
    "manager": "manager",
    "executive": "executive",
}

TEST_TYPE_KEYWORDS = {
    "personality": "Personality",
    "opq": "Personality",
    "cognitive": "Cognitive",
    "ability": "Cognitive",
    "gsa": "Cognitive",
    "g+": "Cognitive",
    "knowledge": "Knowledge",
    "technical": "Knowledge",
    "coding": "Knowledge",
    "sjt": "Situational Judgement",
    "situational": "Situational Judgement",
}


@dataclass
class HiringContext:
    role: str | None = None
    skills: list[str] = field(default_factory=list)
    seniority: str | None = None
    language: str | None = None
    industry: str | None = None
    required_test_types: list[str] = field(default_factory=list)
    excluded_test_types: list[str] = field(default_factory=list)
    personality_required: bool = False
    cognitive_required: bool = False
    negative_constraints: list[str] = field(default_factory=list)

    def has_minimum_information(self) -> bool:
        return bool(self.role or self.skills or self.required_test_types)

    def query_text(self) -> str:
        parts = [
            self.role or "",
            " ".join(self.skills),
            self.seniority or "",
            self.language or "",
            self.industry or "",
            " ".join(self.required_test_types),
        ]
        return " ".join(part for part in parts if part)


def extract_constraints(messages: list[Message]) -> HiringContext:
    context = HiringContext()
    for message in messages:
        if message.role != "user":
            continue
        _apply_message(context, message.content)
    context.skills = unique_preserve_order(context.skills)
    context.required_test_types = unique_preserve_order(context.required_test_types)
    context.excluded_test_types = unique_preserve_order(context.excluded_test_types)
    context.negative_constraints = unique_preserve_order(context.negative_constraints)
    return context


def _apply_message(context: HiringContext, content: str) -> None:
    text = normalize_text(content)
    if _is_reset(text):
        context.role = None
        context.skills.clear()
        context.seniority = None
        context.required_test_types.clear()
        context.excluded_test_types.clear()
        context.personality_required = False
        context.cognitive_required = False

    role = _extract_role(text)
    if role:
        context.role = role

    seniority = _extract_seniority(text)
    if seniority:
        context.seniority = seniority

    language = _extract_language(text)
    if language:
        context.language = language

    for skill in _extract_skills(text):
        if _negated_near(text, skill):
            context.negative_constraints.append(skill)
            context.skills = [existing for existing in context.skills if normalize_text(existing) != skill]
        else:
            context.skills.append(skill)

    for keyword, test_type in TEST_TYPE_KEYWORDS.items():
        if keyword in text:
            if _negated_near(text, keyword):
                context.excluded_test_types.append(test_type)
                context.required_test_types = [
                    item for item in context.required_test_types if item != test_type
                ]
            else:
                context.required_test_types.append(test_type)
                if test_type == "Personality":
                    context.personality_required = True
                if test_type == "Cognitive":
                    context.cognitive_required = True


def _is_reset(text: str) -> bool:
    return any(phrase in text for phrase in ["instead", "actually make it", "change to"])


def _extract_role(text: str) -> str | None:
    for pattern in ROLE_PATTERNS:
        match = re.search(pattern, text)
        if match:
            role = match.group("role").strip()
            role = re.sub(r"\b(mid|senior|junior|entry|level|assessment|test)\b", "", role).strip()
            return role or None
    return None


def _extract_seniority(text: str) -> str | None:
    for token in tokenize(text):
        if token in SENIORITY_ALIASES:
            return SENIORITY_ALIASES[token]
    return None


def _extract_language(text: str) -> str | None:
    match = re.search(r"\b(english|spanish|french|german|japanese|mandarin|hindi)\b", text)
    return match.group(1).title() if match else None


def _extract_skills(text: str) -> list[str]:
    skills: list[str] = []
    for skill in SKILL_KEYWORDS:
        if _contains_term(text, skill):
            skills.append(skill)
    return skills


def _negated_near(text: str, term: str) -> bool:
    return bool(re.search(rf"\b(no|not|without|exclude|remove)\b(?:\W+\w+){{0,3}}\W+{re.escape(term)}", text))


def _contains_term(text: str, term: str) -> bool:
    return bool(re.search(rf"(?<![a-z0-9+#.]){re.escape(term)}(?![a-z0-9+#.])", text))
