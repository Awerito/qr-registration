import io
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

import segno
from fastapi import APIRouter, HTTPException, Path, Response, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.auth import ADMIN_RESPONSES, AdminEventDep
from app.database import SessionDep
from app.models.error import ErrorMessage
from app.models.event import Event, EventId
from app.models.registration import (
    CheckinRequest,
    Registration,
    RegistrationCreate,
    RegistrationPublic,
)

router = APIRouter(tags=["registrations"])


EVENT_NOT_FOUND = {"model": ErrorMessage, "description": "Event not found"}


@router.post(
    "/events/{event_id}/registrations",
    response_model=RegistrationPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Register for an event",
    responses={
        404: EVENT_NOT_FOUND,
        409: {"model": ErrorMessage, "description": "Email already registered"},
    },
)
def register(
    event_id: EventId, registration_in: RegistrationCreate, session: SessionDep
) -> Registration:
    """Called by the attendee to sign up and get a ticket

    Each email registers once per event

    Keep the returned `token`: it
    identifies the ticket and gives its QR image at
    `GET /api/v1/registrations/{token}/qr.png`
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
    summary="Get a ticket QR",
    responses={
        200: {"content": {"image/png": {}}, "description": "QR code image"},
        404: {"model": ErrorMessage, "description": "Ticket not found"},
    },
)
def get_qr(
    token: Annotated[
        uuid.UUID,
        Path(description="Ticket `token` returned on registration"),
    ],
    session: SessionDep,
) -> Response:
    """PNG image of the ticket QR, for the attendee to show at the entrance

    The QR encodes the `token` as plain text, ready to send to the check-in
    endpoint

    The URL works directly as an image source
    """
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
    summary="List event attendees",
    responses=ADMIN_RESPONSES,
)
def list_registrations(
    event: AdminEventDep, session: SessionDep
) -> Sequence[Registration]:
    """Called by the organizer to follow attendance, ordered by name

    Requires the event's `admin_code` in the `X-Admin-Code` header, a 200 also
    proves the code is valid

    `checked_in_at` is null for attendees who have not entered yet
    """
    return session.exec(
        select(Registration)
        .where(Registration.event_id == event.id)
        .order_by(Registration.full_name)
    ).all()


@router.post(
    "/events/{event_id}/checkin",
    response_model=RegistrationPublic,
    summary="Check in a ticket",
    responses={
        **ADMIN_RESPONSES,
        404: {
            "model": ErrorMessage,
            "description": "Event not found, or ticket not found for this event",
        },
        409: {"model": ErrorMessage, "description": "Ticket already used"},
    },
)
def check_in(
    event: AdminEventDep, checkin: CheckinRequest, session: SessionDep
) -> Registration:
    """Called by the organizer after scanning an attendee's QR at the entrance

    Requires the event's `admin_code` in the `X-Admin-Code` header

    Send the `token` read from the QR, on success returns the attendee with
    `checked_in_at` set

    Each ticket is accepted once: scanning it again
    returns 409 with the time of the first scan, and a ticket from another
    event returns 404
    """
    registration = session.exec(
        select(Registration).where(
            Registration.event_id == event.id, Registration.token == checkin.token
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
    session.commit()
    session.refresh(registration)
    return registration
