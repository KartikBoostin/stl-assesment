from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.catalog.parser import save_catalog
from app.catalog.scraper import SHLCatalogScraper, ScrapeConfig
from app.config import get_settings


def main() -> None:
    settings = get_settings()
    scraper = SHLCatalogScraper(ScrapeConfig())
    assessments = scraper.scrape()
    save_catalog(settings.catalog_path, assessments)
    print(f"Wrote {len(assessments)} assessments to {settings.catalog_path}")


if __name__ == "__main__":
    main()
