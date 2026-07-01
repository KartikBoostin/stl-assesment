from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class CatalogAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    url: HttpUrl
    description: str = ""
    duration: int | None = Field(default=None, description="Duration in minutes")
    test_types: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    job_levels: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)

    @property
    def searchable_text(self) -> str:
        parts = [
            self.name,
            self.description,
            " ".join(self.test_types),
            " ".join(self.skills),
            " ".join(self.job_levels),
            " ".join(self.languages),
            " ".join(self.keywords),
        ]
        return " ".join(part for part in parts if part)

    @property
    def primary_test_type(self) -> str:
        return self.test_types[0] if self.test_types else "Assessment"

