from collections.abc import Sequence

from fastapi import APIRouter, status
from sqlmodel import select

from app.database import SessionDep
from app.models.event import Event, EventCreate, EventPublic

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventPublic, status_code=status.HTTP_201_CREATED)
def create_event(event_in: EventCreate, session: SessionDep) -> Event:
    """Create an event that attendees can register for"""
    event = Event.model_validate(event_in)
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


@router.get("", response_model=list[EventPublic])
def list_events(session: SessionDep) -> Sequence[Event]:
    """List all events, soonest first"""
    return session.exec(select(Event).order_by(Event.starts_at)).all()
