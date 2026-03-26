"""Log ingest API — POST /api/logs/ingest endpoint with API key authentication.

LOGS-01: Accept bulk log lines authenticated by API key.
LOGS-03: Parse log lines and store in access_logs table.
"""

import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.limiter import limiter
from app.models.client import Client
from app.repositories.log_repo import LogRepository
from app.services.log_parser import parse_log_line
from app.services.encryption_service import hash_value

router = APIRouter(prefix="/api/logs", tags=["logs"])

# Common nginx/apache time formats
_TIME_FORMATS = [
    "%d/%b/%Y:%H:%M:%S %z",  # nginx/apache combined: 10/Oct/2024:13:55:36 +0000
    "%Y-%m-%dT%H:%M:%S",     # ISO basic
]


def _parse_logged_at(value) -> datetime.datetime:
    """Convert logged_at from parsed log entry to a datetime object.

    Handles string timestamps from nginx/apache/cloudflare parsers.
    Returns timezone-naive UTC datetime (project convention).
    """
    if isinstance(value, datetime.datetime):
        return value.replace(tzinfo=None)
    if not value or not isinstance(value, str):
        return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    for fmt in _TIME_FORMATS:
        try:
            dt = datetime.datetime.strptime(value, fmt)
            return dt.replace(tzinfo=None)
        except ValueError:
            continue

    # Fallback: use current time
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

VALID_FORMATS = {"nginx", "apache", "cloudflare"}
MAX_LINES_PER_BATCH = 10000


class LogIngestPayload(BaseModel):
    format: str  # "nginx", "apache", "cloudflare"
    lines: list[str]  # raw log lines, max 10000 per batch

    @field_validator("format")
    @classmethod
    def validate_format(cls, v: str) -> str:
        if v not in VALID_FORMATS:
            raise ValueError(f"format must be one of: {', '.join(sorted(VALID_FORMATS))}")
        return v

    @field_validator("lines")
    @classmethod
    def validate_lines(cls, v: list[str]) -> list[str]:
        if len(v) > MAX_LINES_PER_BATCH:
            raise ValueError(f"Maximum {MAX_LINES_PER_BATCH} lines per batch")
        return v


async def verify_api_key(
    x_api_key: str = Header(...),
    session: AsyncSession = Depends(get_db),
) -> int:
    """Verify API key via hash lookup and return client_id. Raises 401 if not found."""
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")

    hashed_key = hash_value(x_api_key)
    result = await session.execute(
        select(Client.id).where(Client.api_key_hash == hashed_key)
    )
    client_id = result.scalar_one_or_none()

    if client_id is None:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return client_id


@router.post("/ingest")
@limiter.limit("100/minute")
async def ingest_logs(
    request: Request,
    payload: LogIngestPayload,
    client_id: int = Depends(verify_api_key),
    session: AsyncSession = Depends(get_db),
):
    """Accept bulk log lines, parse, store, and dispatch analysis.

    Returns count of accepted/skipped lines.
    """
    accepted = 0
    skipped = 0
    log_records = []

    for line in payload.lines:
        parsed = parse_log_line(line, payload.format)
        if parsed is None:
            skipped += 1
            continue

        logged_at = _parse_logged_at(parsed.get("logged_at"))

        log_records.append({
            "client_id": client_id,
            "source_ip": parsed["remote_addr"],
            "method": parsed["method"],
            "path": parsed["path"],
            "status_code": parsed["status"],
            "body_bytes_sent": parsed.get("body_bytes_sent", 0),
            "user_agent": parsed.get("user_agent"),
            "referer": parsed.get("referer"),
            "log_format": payload.format,
            "raw_line": line,
            "logged_at": logged_at,
        })
        accepted += 1

    if log_records:
        repo = LogRepository(session)
        await repo.bulk_insert_logs(log_records)
        await session.commit()

        # Dispatch Celery task for log analysis
        try:
            from app.monitors.log_analyzer import process_client_logs
            process_client_logs.delay(client_id)
        except ImportError:
            pass  # log_analyzer not yet available

    return {"accepted": accepted, "skipped": skipped, "total": len(payload.lines)}
