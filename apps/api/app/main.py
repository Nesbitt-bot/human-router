"""Main FastAPI application entry point."""

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.settings import get_settings
from app.models import User

app = FastAPI(
    title="Human Response Platform API",
    description="OpenAI-compatible API for async human responses",
    version="0.1.0",
)

security = HTTPBearer(auto_error=False)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "human-response-platform-api"}


@app.get("/v1/models")
async def list_models():
    """List available models (stub for OpenAI compatibility)."""
    return {
        "object": "list",
        "data": [
            {
                "id": "human-pool/general",
                "object": "model",
                "created": 1700000000,
                "owned_by": "human-response-platform",
            }
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(
    request_data: dict,
    db: AsyncSession = Depends(get_db),
):
    """
    OpenAI-compatible chat completions endpoint.
    Returns immediately with placeholder; human responds asynchronously.
    """
    # Check for streaming (not supported in MVP)
    if request_data.get("stream", False):
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": "streaming is not supported in the human response API. Set stream=false and poll for updates.",
                    "type": "invalid_request_error",
                    "param": "stream",
                    "code": "streaming_not_supported",
                }
            },
        )

    # Validate required fields
    model = request_data.get("model")
    if not model:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": "model parameter is required",
                    "type": "invalid_request_error",
                    "param": "model",
                    "code": "missing_model",
                }
            },
        )

    messages = request_data.get("messages")
    if not messages:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": "messages array is required",
                    "type": "invalid_request_error",
                    "param": "messages",
                    "code": "missing_messages",
                }
            },
        )

    # Get sender from auth header (or anonymous for MVP)
    credentials: HTTPAuthorizationCredentials | None = await Depends(security)
    sender_id = None

    if credentials:
        # TODO: Validate API key and get sender_id
        # For MVP, skip auth
        pass

    if sender_id is None:
        # MVP: Use a default test user or require auth header
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "message": "authentication required. provide a valid API key in the Authorization header.",
                    "type": "authentication_error",
                    "code": "missing_api_key",
                }
            },
        )

    # Get pool from metadata or default
    pool_id = 1  # TODO: Get from request_data.get("metadata", {}).get("pool")

    # Call OpenAICompatService
    from app.services.openai_compat_service import OpenAICompatService

    service = OpenAICompatService(db, get_settings())

    try:
        result = await service.create_chat_completion(
            sender_id=sender_id,
            pool_id=pool_id,
            messages=messages,
            conversation_id=request_data.get("metadata", {}).get("conversation_id"),
            max_wait_seconds=request_data.get("metadata", {}).get("max_wait_seconds", 0),
            abort_previous_pending=request_data.get("metadata", {}).get("abort_previous_pending", True),
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": str(e),
                    "type": "invalid_request_error",
                    "code": "request_validation_error",
                }
            },
        )


# Import and include routers
from app.routers import sender, responder, admin, openai_compat

app.include_router(openai_compat.router, prefix="/v1")
app.include_router(sender.router, prefix="/api/sender")
app.include_router(responder.router, prefix="/api/responder")
app.include_router(admin.router, prefix="/api/admin")


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Human Response Platform API",
        "version": "0.1.0",
        "description": "OpenAI-compatible API for async human responses",
        "docs": "/docs",
        "openai_compat": "/v1/chat/completions",
    }
