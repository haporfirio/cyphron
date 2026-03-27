"""Service for aggregating 30-day monitoring data into a report-ready dict.

Collects data from all monitor repositories and returns a structured dict
that the report service and PDF templates consume.
"""

import datetime
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select

from app.models.security_score import SecurityScore
from app.repositories.monitor_repo import MonitorRepository
from app.repositories.cve_repo import CveRepository
from app.repositories.log_repo import LogRepository
from app.repositories.ai_summary_repo import AiSummaryRepository
from app.repositories.cloudflare_repo import CloudflareRepository

logger = logging.getLogger(__name__)


class ReportDataService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.monitor_repo = MonitorRepository(session)
        self.cve_repo = CveRepository(session)
        self.log_repo = LogRepository(session)
        self.ai_summary_repo = AiSummaryRepository(session)
        self.cloudflare_repo = CloudflareRepository(session)

    async def get_score_trend(self, client_id: int, since: datetime.datetime) -> list[dict]:
        """Get daily security scores for trend chart (per D-08)."""
        result = await self.session.execute(
            select(SecurityScore.total, SecurityScore.calculated_at)
            .where(
                SecurityScore.client_id == client_id,
                SecurityScore.calculated_at >= since,
            )
            .order_by(SecurityScore.calculated_at.asc())
        )
        return [
            {"date": row.calculated_at.strftime("%d/%m"), "score": row.total}
            for row in result.all()
        ]

    async def collect_report_data(
        self,
        client_id: int,
        period_start: datetime.datetime,
        period_end: datetime.datetime,
    ) -> dict:
        """Aggregate all monitoring data for a 30-day report period.

        Args:
            client_id: The client to collect data for.
            period_start: Period start datetime (UTC).
            period_end: Period end datetime (UTC).

        Returns:
            Structured dict with keys: uptime, ssl, domain, blacklist, logs,
            cves, cloudflare, ai_summaries.
        """
        hours = int((period_end - period_start).total_seconds() / 3600)
        if hours <= 0:
            hours = 720  # default 30 days

        # Uptime data
        uptime_pct = await self.monitor_repo.get_uptime_percentage(
            client_id, hours=hours
        )
        sparkline_data = await self.monitor_repo.get_sparkline_data(
            client_id, hours=hours, limit=30
        )
        avg_response = await self.monitor_repo.get_avg_response_time(
            client_id, hours=hours
        )

        # SSL data
        ssl_result = await self.monitor_repo.get_latest_result(client_id, "ssl")
        ssl_days = None
        ssl_details = {}
        if ssl_result and ssl_result.details:
            ssl_days = ssl_result.details.get("days_remaining")
            ssl_details = ssl_result.details

        # Domain data
        domain_result = await self.monitor_repo.get_latest_result(client_id, "domain")
        domain_days = None
        domain_details = {}
        if domain_result and domain_result.details:
            domain_days = domain_result.details.get("days_remaining")
            domain_details = domain_result.details

        # Blacklist data
        blacklist_result = await self.monitor_repo.get_latest_result(
            client_id, "blacklist"
        )
        blacklist_status = "clean"
        blacklist_details = {}
        if blacklist_result:
            blacklist_status = blacklist_result.status or "clean"
            blacklist_details = blacklist_result.details or {}

        # CVE data
        cve_findings = await self.cve_repo.get_cve_findings(client_id)
        cve_summary = await self.cve_repo.get_cve_summary(client_id)
        cve_technologies = await self.cve_repo.get_technologies(client_id)

        # Log detection data (use 720 hours for full period)
        detection_counts = await self.log_repo.get_detection_count_by_severity(
            client_id, hours=hours
        )
        recent_detections = await self.log_repo.get_recent_detections(
            client_id, limit=20
        )

        # AI summaries
        latest_ai_summary = await self.ai_summary_repo.get_latest_daily(client_id)

        # Cloudflare data (may return None-filled dict)
        cloudflare_snapshots = await self.cloudflare_repo.get_latest_snapshots(
            client_id
        )

        # Score trend data for 30-day chart (D-08)
        score_trend = await self.get_score_trend(client_id, period_start)

        return {
            "uptime": {
                "percentage": uptime_pct if uptime_pct is not None else 0.0,
                "avg_response_ms": avg_response,
                "sparkline": sparkline_data,
            },
            "ssl": {
                "days_remaining": ssl_days,
                "details": ssl_details,
            },
            "domain": {
                "days_remaining": domain_days,
                "details": domain_details,
            },
            "blacklist": {
                "status": blacklist_status,
                "details": blacklist_details,
            },
            "cves": {
                "summary": cve_summary,
                "findings": [
                    {
                        "cve_id": f.cve_id,
                        "description": f.description,
                        "cvss_score": f.cvss_score,
                        "cvss_severity": f.cvss_severity,
                        "nvd_url": f.nvd_url,
                    }
                    for f in cve_findings
                ],
                "technologies": [
                    {
                        "name": t.name,
                        "version": t.version,
                        "category": t.category,
                    }
                    for t in cve_technologies
                ],
            },
            "logs": {
                "detection_counts": detection_counts,
                "recent_detections": [
                    {
                        "detection_type": d.detection_type,
                        "severity": d.severity,
                        "source_ip": d.source_ip,
                        "path": d.path,
                        "description": d.description,
                        "count": d.count,
                        "detected_at": d.detected_at.isoformat()
                        if d.detected_at
                        else None,
                    }
                    for d in recent_detections
                ],
            },
            "cloudflare": cloudflare_snapshots,
            "ai_summaries": {
                "latest": latest_ai_summary.content if latest_ai_summary else None,
                "generated_at": (
                    latest_ai_summary.generated_at.isoformat()
                    if latest_ai_summary and latest_ai_summary.generated_at
                    else None
                ),
            },
            "score_trend": score_trend,
        }
