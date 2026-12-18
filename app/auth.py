import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.database import SessionDep
from app.models.error import ErrorMessage
from app.models.event import Event, EventId

ADMIN_RESPONSES = {
    403: {"model": ErrorMessage, "description": "Invalid admin code"},
    404: {"model": ErrorMessage, "description": "Event not found"},
}


def get_admin_event(
    event_id: EventId,
    x_admin_code: Annotated[
        str,
        Header(
            description="The `admin_code` returned by `POST /api/v1/events` "
            "when the event was created"
        ),
    ],
    session: SessionDep,
) -> Event:
    """Loads the event only for whoever holds its `admin_code`"""
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    # Compared as bytes: compare_digest rejects non-ASCII str input
    if not secrets.compare_digest(x_admin_code.encode(), event.admin_code.encode()):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid admin code")
    return event


AdminEventDep = Annotated[Event, Depends(get_admin_event)]
