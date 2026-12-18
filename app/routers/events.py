import secrets
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlmodel import delete, select

from app.database import SessionDep
from app.models.error import ErrorMessage
from app.models.event import Event, EventCreate, EventCreated, EventPublic
from app.models.registration import Registration

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventCreated, status_code=status.HTTP_201_CREATED)
def create_event(event_in: EventCreate, session: SessionDep) -> Event:
    """Create an event that attendees can register for

    Keep the returned `delete_code`, it is the only way to delete the event
    """
    event = Event.model_validate(event_in)
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


@router.get("", response_model=list[EventPublic])
def list_events(session: SessionDep) -> Sequence[Event]:
    """List all events, soonest first"""
    return session.exec(select(Event).order_by(Event.starts_at)).all()


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        403: {"model": ErrorMessage, "description": "Invalid delete code"},
        404: {"model": ErrorMessage, "description": "Event not found"},
    },
)
def delete_event(
    event_id: int,
    x_delete_code: Annotated[str, Header(description="Code returned on creation")],
    session: SessionDep,
) -> None:
    """Delete an event and all its registrations"""
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    # Compared as bytes: compare_digest rejects non-ASCII str input
    if not secrets.compare_digest(x_delete_code.encode(), event.delete_code.encode()):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid delete code")
    session.exec(delete(Registration).where(Registration.event_id == event_id))
    session.delete(event)
    session.commit()
