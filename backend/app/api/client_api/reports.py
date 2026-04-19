"""Client reports endpoint (Phase 10).

Lists published reports + PDF download proxy.
Per D-08: only published reports visible. Auto-generated monthly reports already published.
Per Pitfall 4: PDF download verifies report.client_id == client_user.client_id.
Per A3: PDFs generated on-the-fly from DB JSON via PdfService + ReportDataService.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.repositories.report_repo import ReportRepository
from app.services.pdf_service import PdfService
from app.services.report_data_service import ReportDataService
from app.schemas.client_dashboard import ClientReportsResponse, ClientReportData

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["client-reports"])


@router.get("", response_model=ClientReportsResponse)
@limiter.limit("30/minute")
async def client_reports(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """List published reports for authenticated client. Per DASH-05/DASH-06."""
    report_repo = ReportRepository(session)
    reports = await report_repo.list_reports(
        client_id=client_user.client_id,
        status="published",
    )

    report_list = [
        ClientReportData(
            id=r.id,
            title=f"Relatorio Mensal - {r.period_end.strftime('%B/%Y') if r.period_end else 'N/A'}",
            report_type="monthly",
            status=r.status,
            score_breakdown=r.score_breakdown,
            created_at=r.created_at,
            is_auto_generated=True,
        )
        for r in reports
    ]

    return ClientReportsResponse(reports=report_list)


@router.get("/{report_id}/pdf/")
@limiter.limit("30/minute")
async def download_report_pdf(
    request: Request,
    report_id: int,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """Download PDF for a specific report.
    Per Pitfall 4: verifies ownership before streaming.
    Per A3: regenerates PDF on-the-fly from report.sections JSON."""
    report_repo = ReportRepository(session)
    report = await report_repo.get_by_id(report_id)

    if not report:
        raise HTTPException(status_code=404, detail="Relatorio nao encontrado")

    # IDOR prevention: verify report belongs to this client
    # Return 404 (not 403) to avoid tenant enumeration (T-10-04)
    if report.client_id != client_user.client_id:
        raise HTTPException(status_code=404, detail="Relatorio nao encontrado")

    if report.status != "published":
        raise HTTPException(status_code=404, detail="Relatorio nao encontrado")

    # Generate PDF on-the-fly from DB JSON (same pattern as operator endpoint)
    data_service = ReportDataService(session)
    report_data = await data_service.collect_report_data(
        report.client_id, report.period_start, report.period_end
    )

    pdf_svc = PdfService()
    try:
        pdf_bytes = await pdf_svc.html_to_pdf_async(pdf_svc.render_html(report, report_data))
    except Exception as e:
        logger.error("PDF generation failed for report %d: %s", report_id, e)
        raise HTTPException(status_code=500, detail="Erro ao gerar PDF")

    filename = f"cyphron-relatorio-{report.id}.pdf"
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
