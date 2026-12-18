from collections.abc import Sequence

from fastapi import APIRouter, status
from sqlmodel import delete, select

from app.auth import ADMIN_RESPONSES, AdminEventDep
from app.database import SessionDep
from app.models.event import Event, EventCreate, EventCreated, EventPublic
from app.models.registration import Registration

router = APIRouter(prefix="/events", tags=["events"])


@router.post(
    "",
    response_model=EventCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Create an event",
)
def create_event(event_in: EventCreate, session: SessionDep) -> Event:
    """Called by the organizer to publish an event attendees can register for

    The response is the only place where `admin_code` appears: store it, the
    organizer needs it to check in tickets, list attendees and delete the
    event, and it cannot be recovered
    """
    event = Event.model_validate(event_in)
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


@router.get("", response_model=list[EventPublic], summary="List events")
def list_events(session: SessionDep) -> Sequence[Event]:
    """Public list for attendees to pick an event, soonest first

    Use an event's `id` as `event_id` in the other endpoints

    `admin_code` is never included
    """
    return session.exec(select(Event).order_by(Event.starts_at)).all()


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an event",
    responses=ADMIN_RESPONSES,
)
def delete_event(event: AdminEventDep, session: SessionDep) -> None:
    """Deletes the event together with all its registrations and tickets

    Only the organizer can do it, sending the event's `admin_code` in the
    `X-Admin-Code` header
    """
    session.exec(delete(Registration).where(Registration.event_id == event.id))
    session.delete(event)
    session.commit()
