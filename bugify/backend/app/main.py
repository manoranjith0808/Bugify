"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.db import create_indexes, using_mongomock
from app.routers import auth, bugs, chat, dashboard, notifications, users


app = FastAPI(title="Bugify API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(bugs.router)
app.include_router(dashboard.router)
app.include_router(notifications.router)
app.include_router(users.router)


@app.on_event("startup")
def startup() -> None:
    """Prepare database indexes and seed only the local mongomock database."""

    create_indexes()
    if settings.llm_provider.lower() == "gemini" and (not settings.llm_api_key or not settings.llm_model):
        raise RuntimeError("Gemini mode requires LLM_API_KEY and LLM_MODEL")
    if not settings.jwt_secret or settings.jwt_secret == "change-me-for-local-development":
        raise RuntimeError("JWT_SECRET must be configured")
    if using_mongomock:
        import seed
        seed.main()


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return a consistent 422 shape for invalid request payloads."""

    return JSONResponse(status_code=422, content={"code": "VALIDATION_ERROR", "message": "Invalid request payload", "details": exc.errors()})


@app.exception_handler(Exception)
def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Avoid leaking internals while keeping a consistent error shape."""

    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "message": "An unexpected error occurred", "details": str(exc)},
    )


@app.get("/health")
def health() -> dict:
    """Return a simple service health response."""

    return {"status": "ok"}
