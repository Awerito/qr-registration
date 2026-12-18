from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel

from app.database import engine
from app.routers import events, registrations


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    SQLModel.metadata.create_all(engine)
    yield


app = FastAPI(
    title="QR Registration API",
    description="Event registration with QR tickets validated at the entrance",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(events.router, prefix="/api/v1")
app.include_router(registrations.router, prefix="/api/v1")


@app.get("/", tags=["health"])
def health() -> dict[str, str]:
    """Liveness check"""
    return {"status": "ok"}
