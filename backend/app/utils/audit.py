"""Audit log helper for recording mutating operations (HARD-05).

Usage: call record_audit() from endpoint handlers after the business operation.
Per D-02, only mutating actions are logged: create, update, delete, login, logout,
generate (api key, report), resolve (alert).
"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


async def record_audit(
    session: AsyncSession,
    user_id: str | int | None,
    action: str,
    resource_type: str,
    resource_id: int | None = None,
    ip_address: str = "unknown",
    details: dict | None = None,
) -> None:
    """Record an audit log entry in the current transaction.

    The audit log is committed as part of the endpoint's transaction.
    If the audit insert fails, the business operation rolls back too
    (audit trail integrity, per Pitfall 8 from RESEARCH).
    """
    audit = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        details=details,
    )
    session.add(audit)
    await session.commit()
