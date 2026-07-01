from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    url: HttpUrl
    test_type: str


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str
    recommendations: list[Recommendation] = Field(default_factory=list, max_length=10)
    end_of_conversation: bool

