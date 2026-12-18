import secrets
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class EventBase(SQLModel):
    name: str = Field(
        min_length=3,
        max_length=120,
        schema_extra={"examples": ["Web and mobile tech talk"]},
    )
    starts_at: datetime = Field(
        description="Start date and time, ISO 8601",
        schema_extra={"examples": ["2026-12-20T18:00:00Z"]},
    )
    location: str = Field(
        min_length=2, max_length=120, schema_extra={"examples": ["Auditorium A"]}
    )


class Event(EventBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    delete_code: str = Field(default_factory=lambda: secrets.token_urlsafe(6))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class EventCreate(EventBase):
    pass


class EventPublic(EventBase):
    id: int


class EventCreated(EventPublic):
    delete_code: str = Field(
        description="Secret code required to delete the event, returned only here"
    )
