import uuid
from datetime import UTC, datetime

from pydantic import EmailStr, field_validator
from sqlmodel import Field, SQLModel, UniqueConstraint


class RegistrationBase(SQLModel):
    full_name: str = Field(
        min_length=3, max_length=120, schema_extra={"examples": ["Ana Perez"]}
    )
    email: EmailStr = Field(
        max_length=254,
        description="Unique per event",
        schema_extra={"examples": ["ana@example.com"]},
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, email: str) -> str:
        return email.lower()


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
    token: uuid.UUID = Field(description="Ticket token, the content of the QR code")
    checked_in_at: datetime | None = Field(
        description="When the ticket was scanned at the entrance, null until then"
    )


class CheckinRequest(SQLModel):
    token: uuid.UUID = Field(
        description="Token read from the scanned QR code",
        schema_extra={"examples": ["821f6c2d-8721-4932-b61f-a592c70e5162"]},
    )
