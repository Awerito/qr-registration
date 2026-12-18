from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel

from app.database import engine
from app.routers import events, registrations

DESCRIPTION = """
Backend for a conference check-in app: an organizer publishes an event,
attendees register and receive a QR ticket, and the organizer scans those
tickets at the entrance

There are no user accounts
The organizer's operations (checking in tickets,
listing attendees and deleting the event) require the `admin_code` returned
when the event was created, sent in the `X-Admin-Code` header, the rest are
public

## Flow

1. **Organizer** creates the event with `POST /api/v1/events` and stores the
   returned `admin_code`
2. **Attendee** picks an event from `GET /api/v1/events` and registers with
   `POST /api/v1/events/{event_id}/registrations`, the response carries the
   ticket `token`
3. **Attendee** shows the QR image from
   `GET /api/v1/registrations/{token}/qr.png`, it encodes the `token` as plain
   text
4. **Organizer** scans the QR and sends the `token` to
   `POST /api/v1/events/{event_id}/checkin`, each ticket is accepted once
5. **Organizer** follows attendance with
   `GET /api/v1/events/{event_id}/registrations`
6. **Organizer** may delete the event with
   `DELETE /api/v1/events/{event_id}`

Steps 4 to 6 send the `admin_code` in the `X-Admin-Code` header

## Conventions

- Dates are ISO 8601, `checked_in_at` is in UTC
- Errors return `{"detail": "<message>"}`, validation errors (422) return
  `detail` as a list with one entry per invalid field
"""

TAGS = [
    {
        "name": "events",
        "description": "Events created by an organizer, who also scans the "
        "tickets at the entrance",
    },
    {
        "name": "registrations",
        "description": "Attendee tickets, their QR codes and their validation "
        "at the entrance",
    },
    {"name": "health", "description": "Service status"},
]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(
    title="QR Registration API",
    description=DESCRIPTION,
    openapi_tags=TAGS,
    lifespan=lifespan,
)
app.include_router(events.router, prefix="/api/v1")
app.include_router(registrations.router, prefix="/api/v1")


@app.get("/", tags=["health"], summary="Health check")
def health() -> dict[str, str]:
    """Returns `{"status": "ok"}` while the service is up"""
    return {"status": "ok"}
