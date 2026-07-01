from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable


TOKEN_RE = re.compile(r"[a-z0-9+#.]+")


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize(value: str | None) -> list[str]:
    return TOKEN_RE.findall(normalize_text(value))


def unique_preserve_order(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in values:
        normalized = normalize_text(value)
        if normalized and normalized not in seen:
            seen.add(normalized)
            output.append(value.strip())
    return output


def overlap_score(left: Iterable[str], right: Iterable[str]) -> float:
    left_set = {normalize_text(item) for item in left if normalize_text(item)}
    right_set = {normalize_text(item) for item in right if normalize_text(item)}
    if not left_set or not right_set:
        return 0.0
    return len(left_set & right_set) / len(left_set)

