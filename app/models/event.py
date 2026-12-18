import secrets
from datetime import datetime
from typing import Annotated

from fastapi import Path
from sqlmodel import Field, SQLModel

EventId = Annotated[
    int, Path(description="Event `id`, as listed by `GET /api/v1/events`")
]


class EventBase(SQLModel):
    name: str = Field(
        min_length=3,
        max_length=120,
        description="Event name shown to attendees",
        schema_extra={"examples": ["Web and mobile tech talk"]},
    )
    starts_at: datetime = Field(
        description="Start date and time, ISO 8601",
        schema_extra={"examples": ["2026-12-20T18:00:00Z"]},
    )
    location: str = Field(
        min_length=2,
        max_length=120,
        description="Where the event takes place",
        schema_extra={"examples": ["Auditorium A"]},
    )


class Event(EventBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    admin_code: str = Field(default_factory=lambda: secrets.token_urlsafe(6))


class EventCreate(EventBase):
    pass


class EventPublic(EventBase):
    id: int = Field(description="Event id, used as `event_id` in the other endpoints")


class EventCreated(EventPublic):
    admin_code: str = Field(
        description="Organizer's secret code, sent in the `X-Admin-Code` header "
        "to check in tickets, list attendees and delete the event, returned "
        "only in this response and not recoverable, so store it",
        schema_extra={"examples": ["k3Xq9_Zt"]},
    )
