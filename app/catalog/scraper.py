from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from app.catalog.models import CatalogAssessment
from app.catalog.normalize import normalize_assessment
from app.utils.constants import SHL_CATALOG_BASE_URL
from app.utils.text import normalize_text

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class ScrapeConfig:
    start_url: str = SHL_CATALOG_BASE_URL
    max_pages: int = 25
    timeout_seconds: int = 20


class SHLCatalogScraper:
    """Crawls SHL product catalog pages and keeps only individual assessments."""

    def __init__(self, config: ScrapeConfig | None = None) -> None:
        self.config = config or ScrapeConfig()
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "shl-assessment-recommender/1.0"})

    def scrape(self) -> list[CatalogAssessment]:
        urls = self._discover_assessment_urls()
        assessments: list[CatalogAssessment] = []
        for url in urls:
            try:
                assessment = self._parse_assessment_page(url)
            except requests.RequestException as exc:
                LOGGER.warning("Failed to fetch %s: %s", url, exc)
                continue
            if assessment:
                assessments.append(assessment)
        return assessments

    def _discover_assessment_urls(self) -> list[str]:
        discovered: list[str] = []
        next_urls = [self.config.start_url]
        visited: set[str] = set()

        while next_urls and len(visited) < self.config.max_pages:
            url = next_urls.pop(0)
            if url in visited:
                continue
            visited.add(url)
            response = self.session.get(url, timeout=self.config.timeout_seconds)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            for anchor in soup.find_all("a", href=True):
                href = urljoin(url, anchor["href"])
                normalized = normalize_text(href)
                if "/product-catalog/" not in normalized:
                    continue
                if "job-solutions" in normalized:
                    continue
                if "/view/" in normalized and href not in discovered:
                    discovered.append(href)
                elif href not in visited and href not in next_urls:
                    next_urls.append(href)
        return discovered

    def _parse_assessment_page(self, url: str) -> CatalogAssessment | None:
        response = self.session.get(url, timeout=self.config.timeout_seconds)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        page_text = soup.get_text(" ", strip=True)
        if "job solution" in normalize_text(page_text):
            return None

        title = _first_text(soup, ["h1", "h2"]) or _title_from_url(url)
        description = _meta_description(soup) or _first_paragraph(soup)
        fields = _extract_labeled_fields(page_text)
        keywords = [title, *fields.get("keywords", [])]

        return normalize_assessment(
            {
                "name": title,
                "url": url,
                "description": description,
                "duration": fields.get("duration", [None])[0],
                "test_types": fields.get("test type", []),
                "skills": fields.get("skills", []),
                "job_levels": fields.get("job levels", []),
                "languages": fields.get("languages", []),
                "keywords": keywords,
            }
        )


def _first_text(soup: BeautifulSoup, selectors: list[str]) -> str:
    for selector in selectors:
        node = soup.select_one(selector)
        if node:
            return node.get_text(" ", strip=True)
    return ""


def _meta_description(soup: BeautifulSoup) -> str:
    meta = soup.find("meta", attrs={"name": "description"})
    return str(meta.get("content", "")).strip() if meta else ""


def _first_paragraph(soup: BeautifulSoup) -> str:
    paragraph = soup.find("p")
    return paragraph.get_text(" ", strip=True) if paragraph else ""


def _title_from_url(url: str) -> str:
    slug = url.rstrip("/").split("/")[-1]
    return slug.replace("-", " ").title()


def _extract_labeled_fields(text: str) -> dict[str, list[str]]:
    labels = ["duration", "test type", "skills", "job levels", "languages", "keywords"]
    output: dict[str, list[str]] = {}
    for label in labels:
        pattern = rf"{label}\s*:?\s*(.+?)(?={'|'.join(labels)}\s*:|$)"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            output[label] = [
                part.strip()
                for part in re.split(r"[,;|]", match.group(1))
                if part.strip()
            ]
    return output

