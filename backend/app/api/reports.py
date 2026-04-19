"""Report API: CRUD, preview, PDF export, and email delivery.

REPT-01: POST generates report with 30-day data
REPT-02: PATCH updates sections and status
REPT-03: GET /pdf returns downloadable PDF
REPT-04: POST /{report_id}/send-email sends report via email
"""

import io
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.limiter import limiter
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import require_admin_aal2
from app.repositories.report_repo import ReportRepository
from app.services.report_service import ReportService
from app.services.report_data_service import ReportDataService
from app.services.pdf_service import PdfService
from app.utils.audit import record_audit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["reports"])


# --- Request/Response schemas ---


class ReportCreateRequest(BaseModel):
    client_id: int
    ai_prefill: bool = False
    send_email: bool = False


class SectionUpdate(BaseModel):
    key: str = Field(min_length=1, max_length=100)
    heading: str | None = Field(default=None, max_length=255)
    enabled: bool | None = None
    content: str | None = Field(default=None, max_length=50000)
    ai_generated: bool | None = None


class ReportUpdateRequest(BaseModel):
    sections: list[SectionUpdate] | None = Field(default=None, max_length=50)
    status: str | None = Field(default=None, max_length=20)


# --- Endpoints ---


@router.post("/", status_code=201)
@limiter.limit("60/minute")
async def create_report(
    request: Request,
    data: ReportCreateRequest,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Generate a new report with 30-day aggregated data."""
    service = ReportService(session)
    try:
        report = await service.generate_report(
            client_id=data.client_id,
            ai_prefill=data.ai_prefill,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    await session.commit()

    await record_audit(session=session, user_id=admin_payload.get("sub"), action="create", resource_type="report", resource_id=report.id, ip_address=request.client.host if request.client else "unknown", details={"client_id": data.client_id})

    # Send email if requested (per D-13: operator controls email on manual generation)
    if data.send_email:
        try:
            from app.utils.email import send_report_email
            from app.config import settings

            # Generate PDF for attachment
            data_service = ReportDataService(session)
            report_data = await data_service.collect_report_data(
                report.client_id, report.period_start, report.period_end
            )
            pdf_svc = PdfService()
            pdf_bytes = await pdf_svc.html_to_pdf_async(pdf_svc.render_html(report, report_data))

            # Build recipient list (per D-12: operator always + client if enabled)
            recipients = []
            operator_email = settings.OPERATOR_EMAIL or settings.SMTP_FROM
            if operator_email:
                recipients.append(operator_email)

            client = report.client
            if client and getattr(client, "email", None) and getattr(client, "email_notifications_enabled", False):
                recipients.append(client.email)

            if recipients:
                client_name = client.name if client else "Cliente"
                period = report.period_end.strftime("%b/%Y") if report.period_end else "N/A"
                filename_client = client_name.lower().replace(" ", "-")
                filename_period = report.period_end.strftime("%Y-%m") if report.period_end else "report"
                pdf_filename = f"relatorio-{filename_client}-{filename_period}.pdf"

                await send_report_email(
                    recipients=recipients,
                    client_name=client_name,
                    period=period,
                    score=report.security_score or 0,
                    pdf_bytes=pdf_bytes,
                    pdf_filename=pdf_filename,
                )
        except Exception:
            # Email failure must not block report creation (RESEARCH Pitfall 5)
            logger.warning("Failed to send report email", exc_info=True)

    return {
        "id": report.id,
        "client_id": report.client_id,
        "client_name": report.client.name if report.client else None,
        "period_start": report.period_start.isoformat() if report.period_start else None,
        "period_end": report.period_end.isoformat() if report.period_end else None,
        "status": report.status,
        "security_score": report.security_score,
        "sections": report.sections,
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }


@router.get("/")
async def list_reports(
    client_id: int | None = None,
    status: str | None = None,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """List reports with optional filters. Does NOT return full sections."""
    repo = ReportRepository(session)
    reports = await repo.list_reports(client_id=client_id, status=status)
    result = []
    for r in reports:
        try:
            result.append({
                "id": r.id,
                "client_id": r.client_id,
                "client_name": r.client.name if r.client else None,
                "period_start": r.period_start.isoformat() if r.period_start else None,
                "period_end": r.period_end.isoformat() if r.period_end else None,
                "status": r.status,
                "security_score": r.security_score,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            })
        except Exception as e:
            logger.warning("Skipping malformed report id=%s: %s", r.id, e)
            continue
    return result


@router.get("/{report_id}/")
async def get_report(
    report_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Get a single report with full sections."""
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    return {
        "id": report.id,
        "client_id": report.client_id,
        "client_name": report.client.name if report.client else None,
        "period_start": report.period_start.isoformat() if report.period_start else None,
        "period_end": report.period_end.isoformat() if report.period_end else None,
        "status": report.status,
        "security_score": report.security_score,
        "score_breakdown": report.score_breakdown,
        "sections": report.sections,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "updated_at": report.updated_at.isoformat() if report.updated_at else None,
    }


@router.patch("/{report_id}")
@limiter.limit("60/minute")
async def update_report(
    request: Request,
    report_id: int,
    data: ReportUpdateRequest,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Update report sections and/or status (D-05, D-06)."""
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    if data.sections is not None:
        # Update sections by key, merging with existing
        existing_sections = report.sections or []
        section_map = {s["key"]: s for s in existing_sections}

        for update in data.sections:
            if update.key in section_map:
                if update.heading is not None:
                    section_map[update.key]["heading"] = update.heading
                if update.enabled is not None:
                    section_map[update.key]["enabled"] = update.enabled
                if update.content is not None:
                    section_map[update.key]["content"] = update.content
                if update.ai_generated is not None:
                    section_map[update.key]["ai_generated"] = update.ai_generated

        report.sections = list(section_map.values())

    if data.status is not None:
        if data.status not in ("draft", "published"):
            raise HTTPException(
                status_code=422, detail="Status must be 'draft' or 'published'"
            )
        report.status = data.status

    report = await repo.update(report)
    await session.commit()

    await record_audit(session=session, user_id=admin_payload.get("sub"), action="update", resource_type="report", resource_id=report_id, ip_address=request.client.host if request.client else "unknown")

    return {
        "id": report.id,
        "client_id": report.client_id,
        "client_name": report.client.name if report.client else None,
        "period_start": report.period_start.isoformat() if report.period_start else None,
        "period_end": report.period_end.isoformat() if report.period_end else None,
        "status": report.status,
        "security_score": report.security_score,
        "score_breakdown": report.score_breakdown,
        "sections": report.sections,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "updated_at": report.updated_at.isoformat() if report.updated_at else None,
    }


@router.delete("/{report_id}", status_code=204)
@limiter.limit("60/minute")
async def delete_report(
    request: Request,
    report_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Delete a report."""
    repo = ReportRepository(session)
    deleted = await repo.delete(report_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Report not found")
    await session.commit()
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="delete", resource_type="report", resource_id=report_id, ip_address=request.client.host if request.client else "unknown")


@router.get("/{report_id}/preview/", response_class=HTMLResponse)
async def preview_report(
    report_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Render report as HTML for iframe preview."""
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    data_service = ReportDataService(session)
    report_data = await data_service.collect_report_data(
        report.client_id, report.period_start, report.period_end
    )

    pdf_service = PdfService()
    html = pdf_service.render_html(report, report_data)
    return HTMLResponse(content=html)


@router.get("/{report_id}/pdf/")
async def export_pdf(
    report_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Export report as downloadable PDF via Playwright (HTML templates)."""
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    data_service = ReportDataService(session)
    report_data = await data_service.collect_report_data(
        report.client_id, report.period_start, report.period_end
    )

    pdf_svc = PdfService()
    pdf_bytes = await pdf_svc.html_to_pdf_async(pdf_svc.render_html(report, report_data))

    client_name = (
        report.client.name.lower().replace(" ", "-") if report.client else "report"
    )
    period = (
        report.period_end.strftime("%Y-%m") if report.period_end else "unknown"
    )
    filename = f"relatorio-{client_name}-{period}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{report_id}/send-email")
@limiter.limit("10/minute")
async def send_report_email_endpoint(
    request: Request,
    report_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Send report email for an already-generated report."""
    repo = ReportRepository(session)
    report = await repo.get_by_id(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    from app.utils.email import send_report_email
    from app.config import settings

    # Generate PDF
    data_service = ReportDataService(session)
    report_data = await data_service.collect_report_data(
        report.client_id, report.period_start, report.period_end
    )
    pdf_svc = PdfService()
    pdf_bytes = await pdf_svc.html_to_pdf_async(pdf_svc.render_html(report, report_data))

    # Build recipients (per D-12)
    recipients = []
    operator_email = settings.OPERATOR_EMAIL or settings.SMTP_FROM
    if operator_email:
        recipients.append(operator_email)

    client = report.client
    if client and getattr(client, "email", None) and getattr(client, "email_notifications_enabled", False):
        recipients.append(client.email)

    if not recipients:
        raise HTTPException(
            status_code=422,
            detail="No recipients configured. Set OPERATOR_EMAIL or SMTP_FROM."
        )

    client_name = client.name if client else "Cliente"
    period = report.period_end.strftime("%b/%Y") if report.period_end else "N/A"
    filename_client = client_name.lower().replace(" ", "-")
    filename_period = report.period_end.strftime("%Y-%m") if report.period_end else "report"
    pdf_filename = f"relatorio-{filename_client}-{filename_period}.pdf"

    success = await send_report_email(
        recipients=recipients,
        client_name=client_name,
        period=period,
        score=report.security_score or 0,
        pdf_bytes=pdf_bytes,
        pdf_filename=pdf_filename,
    )

    logger.info(
        "Report email %s for report_id=%d, recipients=%s",
        "sent" if success else "failed",
        report_id, recipients,
    )

    if not success:
        raise HTTPException(status_code=502, detail="Email delivery failed. Check SMTP configuration.")

    return {"status": "sent", "recipients": recipients}
