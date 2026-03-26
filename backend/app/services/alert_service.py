from fastapi import HTTPException

from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.repositories.alert_repo import AlertRepository
from app.schemas.alert import AlertUpdateRequest, AlertSummary


class AlertService:
    def __init__(self, repo: AlertRepository):
        self.repo = repo

    async def list_alerts(
        self,
        client_id: int | None = None,
        severity: str | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Alert], int]:
        sev = AlertSeverity(severity) if severity else None
        stat = AlertStatus(status) if status else None
        return await self.repo.find_all(client_id, sev, stat, limit, offset)

    async def get_alert(self, alert_id: int) -> Alert:
        """Get alert by ID. Raises 404 if not found."""
        alert = await self.repo.find_by_id(alert_id)
        if alert is None:
            raise HTTPException(status_code=404, detail="Alert not found")
        return alert

    async def update_alert(self, alert_id: int, data: AlertUpdateRequest) -> Alert:
        """Update alert status/notes. Raises 404 if not found."""
        existing = await self.repo.find_by_id(alert_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="Alert not found")
        return await self.repo.update(alert_id, data)

    async def get_summary(self, client_id: int | None = None) -> AlertSummary:
        return await self.repo.get_summary(client_id)

    async def get_unread_count(self) -> int:
        return await self.repo.get_unread_count()

    async def delete_alert(self, alert_id: int) -> None:
        """Delete a single alert. Raises 404 if not found."""
        deleted = await self.repo.delete(alert_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Alert not found")

    async def bulk_delete_alerts(self, alert_ids: list[int]) -> int:
        """Delete multiple alerts. Returns count of deleted."""
        return await self.repo.bulk_delete(alert_ids)
