import uuid
from datetime import UTC, datetime

from pydantic import EmailStr
from sqlmodel import Field, SQLModel, UniqueConstraint


class RegistrationBase(SQLModel):
    full_name: str = Field(min_length=3, max_length=120)
    email: EmailStr = Field(max_length=254)


class Registration(RegistrationBase, table=True):
    __table_args__ = (UniqueConstraint("event_id", "email"),)

    id: int | None = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id", index=True)
    token: uuid.UUID = Field(default_factory=uuid.uuid4, unique=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    checked_in_at: datetime | None = None


class RegistrationCreate(RegistrationBase):
    pass


class RegistrationPublic(RegistrationBase):
    id: int
    event_id: int
    token: uuid.UUID
    checked_in_at: datetime | None


class CheckinRequest(SQLModel):
    token: uuid.UUID
