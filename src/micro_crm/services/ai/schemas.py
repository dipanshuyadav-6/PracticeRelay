"""Structured-output schemas. The model must answer in exactly these shapes."""

from typing import Literal

from pydantic import BaseModel, Field

SignalKind = Literal["open_item", "hold", "deadline", "tag"]
Side = Literal["us", "them"]
Tag = Literal["expansion", "product_request", "risk", "resolved"]


class ExtractedSignal(BaseModel):
    kind: SignalKind
    side: Side | None = Field(description="open_item only: who owes the next step")
    tag: Tag | None = Field(description="tag only")
    description: str = Field(description="One short sentence, plain English")
    date: str | None = Field(description="YYYY-MM-DD: due date, hold-until date or event date")
    source_ids: list[str] = Field(description="Interaction ids this comes from, e.g. int_039")


class ExtractionOut(BaseModel):
    signals: list[ExtractedSignal]


class CitedText(BaseModel):
    text: str
    source_ids: list[str]


class Fact(BaseModel):
    label: Literal[
        "need", "objection", "decision_maker", "timeline", "opportunity", "sentiment", "other"
    ]
    text: str
    source_ids: list[str]


class BriefOut(BaseModel):
    narrative: list[CitedText] = Field(description="3-4 sentences, each with its sources")
    key_facts: list[Fact]
    rationale: CitedText = Field(description="Why the given next action, with the specific hook")


class DraftOut(BaseModel):
    subject: str
    body: str
    source_ids: list[str]


class NewSignal(BaseModel):
    kind: SignalKind
    side: Side | None
    tag: Tag | None
    description: str
    date: str | None


class ParsedNoteOut(BaseModel):
    contact_id: str
    type: Literal["email", "call", "meeting", "note"]
    occurred_at: str = Field(description="YYYY-MM-DD")
    notes: str = Field(description="The note rewritten as one or two clean sentences")
    new_signals: list[NewSignal]
    close_signal_ids: list[str] = Field(description="Ids of open signals this note resolves")


class Match(BaseModel):
    account_id: str
    explanation: str
    source_ids: list[str]


class AnswerOut(BaseModel):
    answer_found: bool
    answer: str
    matches: list[Match]
