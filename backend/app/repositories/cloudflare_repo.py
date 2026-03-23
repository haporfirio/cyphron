"""Repository for Cloudflare snapshot data access."""
import datetime

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cloudflare_snapshot import CloudflareSnapshot


class CloudflareRepository:
    """Async repository for CloudflareSnapshot CRUD operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_snapshot(
        self,
        client_id: int,
        snapshot_type: str,
        data: dict,
        period_start: datetime.datetime,
        period_end: datetime.datetime,
    ) -> CloudflareSnapshot:
        """Insert a new CloudflareSnapshot."""
        snapshot = CloudflareSnapshot(
            client_id=client_id,
            snapshot_type=snapshot_type,
            data=data,
            period_start=period_start,
            period_end=period_end,
        )
        self.session.add(snapshot)
        await self.session.flush()
        return snapshot

    async def get_latest_snapshots(self, client_id: int) -> dict:
        """Return latest snapshot of each type for a client.

        Returns dict: {waf: {...}, ddos: {...}, bots: {...}, bandwidth: {...}}
        """
        result = {}
        for snap_type in ("waf", "ddos", "bots", "bandwidth"):
            stmt = (
                select(CloudflareSnapshot)
                .where(
                    CloudflareSnapshot.client_id == client_id,
                    CloudflareSnapshot.snapshot_type == snap_type,
                )
                .order_by(desc(CloudflareSnapshot.pulled_at))
                .limit(1)
            )
            row = await self.session.execute(stmt)
            snapshot = row.scalar_one_or_none()
            if snapshot:
                result[snap_type] = snapshot.data
            else:
                result[snap_type] = None
        return result

    async def get_latest_snapshot_time(self, client_id: int) -> datetime.datetime | None:
        """Return the most recent pulled_at timestamp for a client."""
        stmt = (
            select(CloudflareSnapshot.pulled_at)
            .where(CloudflareSnapshot.client_id == client_id)
            .order_by(desc(CloudflareSnapshot.pulled_at))
            .limit(1)
        )
        row = await self.session.execute(stmt)
        return row.scalar_one_or_none()
