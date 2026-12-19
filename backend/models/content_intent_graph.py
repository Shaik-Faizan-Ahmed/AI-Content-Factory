from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Tone = Literal[
    "educational", "documentary", "storytelling", "news",
    "motivational", "conversational", "persuasive",
]


class EvidenceReferenceDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1)
    passage_id: str = Field(min_length=1)
    quote: str = Field(min_length=1)


class KeyPointDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1)
    importance: Literal["high", "medium", "low"] = "medium"
    claim_type: Literal["fact", "interpretation"] = "fact"
    source_ids: list[str] = Field(default_factory=list)
    evidence: list[EvidenceReferenceDraft] = Field(default_factory=list)


class NarrativeSectionDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    position: int = Field(ge=1)
    title: str = Field(min_length=1)
    intent: str = Field(min_length=1)


class ContentIntentGraphDraft(BaseModel):
    """Strict, provider-neutral shape expected from the model."""

    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    tone: Tone
    hook: str = Field(min_length=1)
    keywords: list[str] = Field(min_length=1)
    narrative: list[NarrativeSectionDraft] = Field(min_length=1)
    key_points: list[KeyPointDraft] = Field(default_factory=list)

    @model_validator(mode="after")
    def narrative_positions_are_ordered_and_unique(self):
        positions = [section.position for section in self.narrative]
        if positions != sorted(set(positions)):
            raise ValueError("narrative positions must be unique and in ascending order")
        return self


class EvidenceReference(EvidenceReferenceDraft):
    quote_present: bool = False


class ContentIntentGraphKeyPoint(KeyPointDraft):
    evidence: list[EvidenceReference] = Field(default_factory=list)
    support_status: Literal["quote_present_unverified", "unsupported", "not_required"] = "unsupported"


class ContentIntentGraph(BaseModel):
    """Canonical project-level CIG persisted and shared across format tracks."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    topic: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    tone: Tone
    hook: str = Field(min_length=1)
    keywords: list[str] = Field(default_factory=list)
    narrative: list[NarrativeSectionDraft] = Field(default_factory=list)
    key_points: list[ContentIntentGraphKeyPoint] = Field(default_factory=list)
    sources: list[dict] = Field(default_factory=list)
    evidence_chunks: list[dict] = Field(default_factory=list)
    grounding_status: Literal["evidence_linked", "limited", "unavailable"] = "unavailable"
    grounding_warnings: list[str] = Field(default_factory=list)

    @classmethod
    def generation_schema(cls) -> dict:
        return ContentIntentGraphDraft.model_json_schema()
