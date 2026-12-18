from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class EventBase(SQLModel):
    name: str = Field(min_length=3, max_length=120)
    starts_at: datetime
    location: str = Field(min_length=2, max_length=120)


class Event(EventBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class EventCreate(EventBase):
    pass


class EventPublic(EventBase):
    id: int
