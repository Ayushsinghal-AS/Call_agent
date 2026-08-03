from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api import batches, calls, inbound, webhook
from app.core.config import get_settings
from app.core.database import check_database_connection
from app.core.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await check_database_connection()
        logger.info("Database connection OK")
    except Exception:
        logger.exception("Database connection failed at startup — check DATABASE_URL in .env")
        raise
    yield


app = FastAPI(
    title="Sales Call Batch Calling Webhook System",
    description=(
        "Receives ElevenLabs post-call webhooks, stores processed and raw call "
        "metadata in PostgreSQL, and supports batch outbound calling."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(webhook.router)
app.include_router(inbound.router)
app.include_router(batches.router)
app.include_router(calls.router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
