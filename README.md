# QR Registration API

Minimal FastAPI backend for event check-in with QR tickets

1. An organizer creates an event
2. Attendees register for it and each one gets a unique QR ticket
3. The doorman scans the QR at the entrance to validate it, once

Interactive API docs at `/docs` once running

## Endpoints

All routes live under `/api/v1`, except the health check at `/`

| Method | Path | Purpose |
|---|---|---|
| POST | `/events` | Create an event, returns its `admin_code` once |
| GET | `/events` | List events |
| DELETE | `/events/{event_id}` | Delete an event and its registrations, organizer only |
| POST | `/events/{event_id}/registrations` | Register an attendee, returns the ticket token |
| GET | `/registrations/{token}/qr.png` | QR image for a ticket |
| POST | `/events/{event_id}/checkin` | Validate a scanned ticket (`{"token": "..."}`), organizer only |
| GET | `/events/{event_id}/registrations` | List attendees and their check-in status, organizer only |

Organizer only routes require the `X-Admin-Code` header, carrying the `admin_code` returned when the event was created

## Development

Requires [uv](https://docs.astral.sh/uv/) and Python 3.14

```sh
uv sync
uv run uvicorn app.main:app --reload --host 0.0.0.0
```

Or with Docker, database kept in the `data` volume:

```sh
docker compose up --build
```

Lint and format:

```sh
uv run ruff format . && uv run ruff check .
```

## Production

```sh
docker build -t qr-registration .
docker run -d -p 8000:8000 -v qr-registration-data:/data qr-registration
```

- Mount a persistent volume at `/data`, the SQLite database lives at `/data/app.db`
- Leave `DATABASE_URL` unset, the image already points it to `/data`
- Run a single instance, SQLite does not support multiple writers across containers
