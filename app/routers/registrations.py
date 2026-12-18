import io
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import segno
from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select, update

from app.database import SessionDep
from app.models.event import Event
from app.models.registration import (
    CheckinRequest,
    Registration,
    RegistrationCreate,
    RegistrationPublic,
)

router = APIRouter(tags=["registrations"])


@router.post(
    "/events/{event_id}/registrations",
    response_model=RegistrationPublic,
    status_code=status.HTTP_201_CREATED,
)
def register(
    event_id: int, registration_in: RegistrationCreate, session: SessionDep
) -> Registration:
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
    responses={200: {"content": {"image/png": {}}}},
)
def get_qr(token: uuid.UUID, session: SessionDep) -> Response:
    registration = session.exec(
        select(Registration).where(Registration.token == token)
    ).first()
    if registration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")
    png = io.BytesIO()
    segno.make(str(token)).save(png, kind="png", scale=10)
    return Response(png.getvalue(), media_type="image/png")


@router.get("/events/{event_id}/registrations", response_model=list[RegistrationPublic])
def list_registrations(event_id: int, session: SessionDep) -> Sequence[Registration]:
    if session.get(Event, event_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return session.exec(
        select(Registration)
        .where(Registration.event_id == event_id)
        .order_by(Registration.full_name)
    ).all()


@router.post("/events/{event_id}/checkin", response_model=RegistrationPublic)
def check_in(
    event_id: int, checkin: CheckinRequest, session: SessionDep
) -> Registration:
    belongs_to_event = (Registration.event_id == event_id) & (
        Registration.token == checkin.token
    )
    # Conditional UPDATE so two simultaneous scans of one ticket cannot both pass
    result = session.exec(
        update(Registration)
        .where(belongs_to_event, col(Registration.checked_in_at).is_(None))
        .values(checked_in_at=datetime.now(UTC))
    )
    session.commit()
    registration = session.exec(select(Registration).where(belongs_to_event)).first()
    if registration is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Ticket not found for this event"
        )
    if result.rowcount == 0:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Ticket already used at {registration.checked_in_at}",
        )
    return registration
