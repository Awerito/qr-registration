import secrets
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlmodel import delete, select

from app.database import SessionDep
from app.models.error import ErrorMessage
from app.models.event import Event, EventCreate, EventCreated, EventId, EventPublic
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

    The response is the only place where `delete_code` appears: store it, it is
    required to delete the event and cannot be recovered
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

    `delete_code` is never included
    """
    return session.exec(select(Event).order_by(Event.starts_at)).all()


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an event",
    responses={
        403: {"model": ErrorMessage, "description": "Invalid delete code"},
        404: {"model": ErrorMessage, "description": "Event not found"},
    },
)
def delete_event(
    event_id: EventId,
    x_delete_code: Annotated[
        str,
        Header(
            description="The `delete_code` returned by `POST /api/v1/events` "
            "when the event was created"
        ),
    ],
    session: SessionDep,
) -> None:
    """Deletes the event together with all its registrations and tickets

    Only whoever created the event can do it, proving it with the `delete_code`
    received on creation, sent in the `X-Delete-Code` header
    """
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    # Compared as bytes: compare_digest rejects non-ASCII str input
    if not secrets.compare_digest(x_delete_code.encode(), event.delete_code.encode()):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid delete code")
    session.exec(delete(Registration).where(Registration.event_id == event_id))
    session.delete(event)
    session.commit()
