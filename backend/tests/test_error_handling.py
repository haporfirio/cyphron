"""Tests for production error suppression (HARD-10) and PyJWT migration (HARD-09)."""
from fastapi import APIRouter, HTTPException

from app.main import app


# Register a temporary test route that raises an unhandled exception
_test_router = APIRouter()


@_test_router.get("/test-unhandled-error")
async def trigger_unhandled_error():
    raise RuntimeError("This is a secret internal error message")


@_test_router.get("/test-http-exception")
async def trigger_http_exception():
    raise HTTPException(status_code=404, detail="Resource not found")


# Add test routes
app.include_router(_test_router)


async def test_unhandled_exception_returns_generic_500(async_client):
    """HARD-10: Unhandled exceptions return generic 500 without stack trace."""
    response = await async_client.get("/test-unhandled-error")
    assert response.status_code == 500
    body = response.json()
    assert body["detail"] == "Internal server error"
    # Must NOT contain the actual error message
    assert "secret internal error" not in str(body)


async def test_http_exception_not_caught_by_generic_handler(async_client):
    """Pitfall 7: HTTPException 404 should NOT be caught by generic handler."""
    response = await async_client.get("/test-http-exception")
    assert response.status_code == 404
    body = response.json()
    assert body["detail"] == "Resource not found"


async def test_auth_401_still_works(async_client):
    """Auth 401 responses should not be affected by generic exception handler."""
    response = await async_client.get("/api/auth/me")
    assert response.status_code == 401


def test_pyjwt_is_used():
    """HARD-09: Verify PyJWT is imported, not python-jose."""
    import app.services.auth_service as auth_mod
    import inspect
    source = inspect.getsource(auth_mod)
    assert "from jose" not in source
    assert "import jwt" in source
