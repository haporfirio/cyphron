"""Repository for technology and CVE finding database operations.

Async repository following the same pattern as client_repo.py.
"""
import datetime

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.technology import Technology
from app.models.cve_finding import CveFinding


class CveRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_technology(
        self,
        client_id: int,
        name: str,
        version: str | None,
        category: str,
        source: str,
    ) -> Technology:
        """Insert a new technology or update last_seen if it already exists."""
        result = await self.session.execute(
            select(Technology).where(
                Technology.client_id == client_id,
                Technology.name == name,
                Technology.version == version,
            )
        )
        existing = result.scalar_one_or_none()

        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        if existing:
            existing.last_seen = now
            existing.source = source
            existing.category = category
            return existing

        tech = Technology(
            client_id=client_id,
            name=name,
            version=version,
            category=category,
            source=source,
            detected_at=now,
            last_seen=now,
        )
        self.session.add(tech)
        await self.session.flush()
        return tech

    async def upsert_cve_finding(
        self,
        client_id: int,
        technology_id: int,
        cve_data: dict,
    ) -> CveFinding:
        """Insert a new CVE finding or update last_checked if it already exists."""
        result = await self.session.execute(
            select(CveFinding).where(
                CveFinding.client_id == client_id,
                CveFinding.cve_id == cve_data["cve_id"],
            )
        )
        existing = result.scalar_one_or_none()

        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        if existing:
            existing.last_checked = now
            existing.cvss_score = cve_data.get("cvss_score")
            existing.cvss_severity = cve_data.get("cvss_severity")
            existing.description = cve_data.get("description", existing.description)
            return existing

        finding = CveFinding(
            client_id=client_id,
            technology_id=technology_id,
            cve_id=cve_data["cve_id"],
            description=cve_data.get("description", ""),
            cvss_score=cve_data.get("cvss_score"),
            cvss_severity=cve_data.get("cvss_severity"),
            published=cve_data.get("published"),
            nvd_url=cve_data.get("nvd_url", ""),
            found_at=now,
            last_checked=now,
        )
        self.session.add(finding)
        await self.session.flush()
        return finding

    async def get_technologies(self, client_id: int) -> list[Technology]:
        """Get all technologies detected for a client."""
        result = await self.session.execute(
            select(Technology)
            .where(Technology.client_id == client_id)
            .order_by(Technology.name)
        )
        return list(result.scalars().all())

    async def get_cve_findings(self, client_id: int) -> list[CveFinding]:
        """Get all CVE findings for a client."""
        result = await self.session.execute(
            select(CveFinding)
            .where(CveFinding.client_id == client_id)
            .order_by(CveFinding.cvss_score.desc().nulls_last())
        )
        return list(result.scalars().all())

    async def get_cve_summary(self, client_id: int) -> dict:
        """Count CVE findings by severity for a client."""
        result = await self.session.execute(
            select(
                CveFinding.cvss_severity,
                func.count(CveFinding.id),
            )
            .where(CveFinding.client_id == client_id)
            .group_by(CveFinding.cvss_severity)
        )
        rows = result.all()
        summary = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for severity, count in rows:
            key = (severity or "").lower()
            if key in summary:
                summary[key] = count
        return summary

    async def get_last_scan_date(self, client_id: int) -> datetime.datetime | None:
        """Get the most recent CVE scan date for a client."""
        result = await self.session.execute(
            select(func.max(CveFinding.last_checked))
            .where(CveFinding.client_id == client_id)
        )
        return result.scalar_one_or_none()
