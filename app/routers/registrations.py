import io
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import segno
from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import SQLModel, select

from app.database import SessionDep
from app.models.event import Event
from app.models.registration import (
    CheckinRequest,
    Registration,
    RegistrationCreate,
    RegistrationPublic,
)

router = APIRouter(tags=["registrations"])


class ErrorMessage(SQLModel):
    detail: str


EVENT_NOT_FOUND = {"model": ErrorMessage, "description": "Event not found"}


@router.post(
    "/events/{event_id}/registrations",
    response_model=RegistrationPublic,
    status_code=status.HTTP_201_CREATED,
    responses={
        404: EVENT_NOT_FOUND,
        409: {"model": ErrorMessage, "description": "Email already registered"},
    },
)
def register(
    event_id: int, registration_in: RegistrationCreate, session: SessionDep
) -> Registration:
    """Register an attendee and issue their ticket

    The returned `token` identifies the ticket, its QR image is served at
    `/registrations/{token}/qr.png`
    """
    if session.get(Event, event_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    registration = Registration.model_validate(
        registration_in, update={"event_id": event_id}
    )
    session.add(registration)
    try:
        session.commit()
    except IntegrityError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Email already registered for this event"
        ) from None
    session.refresh(registration)
    return registration


@router.get(
    "/registrations/{token}/qr.png",
    response_class=Response,
    responses={
        200: {"content": {"image/png": {}}, "description": "QR code image"},
        404: {"model": ErrorMessage, "description": "Ticket not found"},
    },
)
def get_qr(token: uuid.UUID, session: SessionDep) -> Response:
    """QR code image of a ticket, encoding its token"""
    registration = session.exec(
        select(Registration).where(Registration.token == token)
    ).first()
    if registration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")
    png = io.BytesIO()
    segno.make(str(token)).save(png, kind="png", scale=10)
    return Response(png.getvalue(), media_type="image/png")


@router.get(
    "/events/{event_id}/registrations",
    response_model=list[RegistrationPublic],
    responses={404: EVENT_NOT_FOUND},
)
def list_registrations(event_id: int, session: SessionDep) -> Sequence[Registration]:
    """List the attendees of an event and whether they already checked in"""
    if session.get(Event, event_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return session.exec(
        select(Registration)
        .where(Registration.event_id == event_id)
        .order_by(Registration.full_name)
    ).all()


@router.post(
    "/events/{event_id}/checkin",
    response_model=RegistrationPublic,
    responses={
        404: {"model": ErrorMessage, "description": "Ticket not found for this event"},
        409: {"model": ErrorMessage, "description": "Ticket already used"},
    },
)
def check_in(
    event_id: int, checkin: CheckinRequest, session: SessionDep
) -> Registration:
    """Validate a scanned ticket at the entrance, each ticket is accepted once"""
    registration = session.exec(
        select(Registration).where(
            Registration.event_id == event_id, Registration.token == checkin.token
        )
    ).first()
    if registration is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Ticket not found for this event"
        )
    if registration.checked_in_at is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Ticket already used at {registration.checked_in_at.isoformat()}",
        )
    registration.checked_in_at = datetime.now(UTC)
    session.add(registration)
    session.commit()
    session.refresh(registration)
    return registration
