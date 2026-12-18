import uuid
from datetime import datetime

from pydantic import EmailStr, field_validator
from sqlmodel import Field, SQLModel, UniqueConstraint


class RegistrationBase(SQLModel):
    full_name: str = Field(
        min_length=3,
        max_length=120,
        description="Attendee name, shown to the organizer on check-in",
        schema_extra={"examples": ["Ana Perez"]},
    )
    email: EmailStr = Field(
        max_length=254,
        description="Unique per event, compared case-insensitively",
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
    checked_in_at: datetime | None = None


class RegistrationCreate(RegistrationBase):
    pass


class RegistrationPublic(RegistrationBase):
    id: int = Field(description="Registration id")
    event_id: int = Field(description="Event the ticket belongs to")
    token: uuid.UUID = Field(
        description="Ticket token: identifies the ticket, is the text encoded in "
        "its QR at `GET /api/v1/registrations/{token}/qr.png` and is what the "
        "organizer sends to check in"
    )
    checked_in_at: datetime | None = Field(
        description="When the ticket was scanned at the entrance, null until then"
    )


class CheckinRequest(SQLModel):
    token: uuid.UUID = Field(
        description="Ticket token, the text read from the scanned QR code",
        schema_extra={"examples": ["821f6c2d-8721-4932-b61f-a592c70e5162"]},
    )
