import logging
import os
import uuid

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.db.session import engine

logger = logging.getLogger("intelliems")

APP_NAME = os.getenv("APP_NAME", "IntelliEMS")
API_V1_PREFIX = os.getenv("API_V1_PREFIX", "/api/v1").rstrip("/")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173"
    ).split(",")
    if origin.strip()
]
TRUSTED_HOSTS = [
    host.strip()
    for host in os.getenv("TRUSTED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

app = FastAPI(title=APP_NAME, version="0.1.0", debug=DEBUG)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=TRUSTED_HOSTS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", str(uuid.uuid4()))


def _error_response(
    status_code: int, code: str, message: str, request_id: str, details: list | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id,
                "details": details or [],
            }
        },
        headers={"X-Request-ID": request_id},
    )


@app.middleware("http")
async def add_request_id_header(request: Request, call_next):
    incoming_id = request.headers.get("X-Request-ID", "").strip()
    req_id = incoming_id[:64] if incoming_id else str(uuid.uuid4())
    request.state.request_id = req_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = req_id
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return _error_response(
        status_code=exc.status_code,
        code="HTTP_ERROR",
        message=str(exc.detail),
        request_id=_request_id(request),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return _error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Invalid request payload",
        request_id=_request_id(request),
        details=[
            {"loc": [str(item) for item in err.get("loc", [])], "msg": err.get("msg", "")}
            for err in exc.errors()
        ],
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error")
    return _error_response(
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="Internal server error",
        request_id=_request_id(request),
    )


api_v1 = APIRouter(prefix=API_V1_PREFIX)


@api_v1.get("/health")
def health_check():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Database healthcheck failed")
        raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status": "ok", "db": "connected"}


# Teammates will include routers here:
# auth, users, audit, security (Friend 2)
# hospitals, emergencies, routing, predictions, recommendations (AI/ML + Friend 2)
app.include_router(api_v1)