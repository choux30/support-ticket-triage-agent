from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .registry import INTENTS, QUEUES, REASONS, TONE, URGENCY


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Ticket(Strict):
    subject: str = Field(default="", max_length=240)
    body: str = Field(default="", max_length=6000)
    created_at: datetime
    channel: Literal["email", "chat", "web"] = "email"
    customer_tier: Literal["free", "paid", "enterprise"] = "free"
    language_tag: str | None = Field(None, pattern=r"^[a-zA-Z]{2,3}(-[a-zA-Z]{2})?$")
    external_ref: str | None = Field(None, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")

    @model_validator(mode="after")
    def check(self):
        if (
            not (self.subject or self.body)
            or self.created_at.tzinfo is None
            or not 2000 <= self.created_at.year <= 2099
        ):
            raise ValueError("Provide ticket text and a timestamp with timezone.")
        self.created_at = self.created_at.astimezone(UTC)
        return self


class Plan(Strict):
    intent: str
    urgency: str
    sentiment: str
    confidence: float = Field(ge=0, le=1)
    flags: list[str]
    queue: str
    passages: list[str]

    @model_validator(mode="after")
    def enums(self):
        if (
            self.intent not in INTENTS
            or self.urgency not in URGENCY
            or self.sentiment not in TONE
            or self.queue not in QUEUES
        ):
            raise ValueError("Unknown classification")
        return self


class Change(Strict):
    field: Literal["intent", "urgency", "queue", "draft_status"]
    value: str
    reason: str

    @model_validator(mode="after")
    def valid(self):
        if self.reason not in REASONS or self.value not in list(
            {
                "intent": list(INTENTS),
                "urgency": list(URGENCY),
                "queue": QUEUES,
                "draft_status": ["accepted", "edited", "rejected"],
            }[self.field]
        ):
            raise ValueError("Select a valid change and a reason code.")
        return self


class ImportRequest(Strict):
    data: str = Field(max_length=2000000)
    format: Literal["csv", "json"] = "csv"
    mapping: dict[str, str] = {}
    commit: bool = False


class Review(Strict):
    reviewed: Literal[True]


class Run(Strict):
    path: Literal["baseline", "planner"] = "baseline"
