"""Repository for report CRUD operations (async for API routes)."""

from sqlalchemy import select, delete, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.report import Report


class ReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, report: Report) -> Report:
        """Add a new report, flush and refresh, return it."""
        self.session.add(report)
        await self.session.flush()
        await self.session.refresh(report)
        # Reload with client relationship
        result = await self.session.execute(
            select(Report)
            .options(joinedload(Report.client))
            .where(Report.id == report.id)
        )
        return result.scalar_one()

    async def get_by_id(self, report_id: int) -> Report | None:
        """Get a report by id with client eagerly loaded."""
        result = await self.session.execute(
            select(Report)
            .options(joinedload(Report.client))
            .where(Report.id == report_id)
        )
        return result.scalar_one_or_none()

    async def list_reports(
        self,
        client_id: int | None = None,
        status: str | None = None,
    ) -> list[Report]:
        """List reports with optional filters, ordered by created_at desc."""
        stmt = select(Report).options(joinedload(Report.client))

        if client_id is not None:
            stmt = stmt.where(Report.client_id == client_id)
        if status is not None:
            stmt = stmt.where(Report.status == status)

        stmt = stmt.order_by(desc(Report.created_at))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, report: Report) -> Report:
        """Flush and refresh the given report, return it."""
        await self.session.flush()
        await self.session.refresh(report)
        return report

    async def delete(self, report_id: int) -> bool:
        """Delete a report by id. Return True if found and deleted."""
        result = await self.session.execute(
            select(Report).where(Report.id == report_id)
        )
        report = result.scalar_one_or_none()
        if report is None:
            return False
        await self.session.delete(report)
        await self.session.flush()
        return True
