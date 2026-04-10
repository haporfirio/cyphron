"""LGPD compliance status endpoint (Phase 10).

Static mapping of LGPD articles to monitor types with real-time
compliance status derived from health indicators.
Per D-06: Cards per article (46, 48, 37, 50).
Per D-07: Real-time status from monitor health.
Per Pitfall 7: pending != conforme, three-state logic.
"""
import logging
from fastapi import APIRouter, Depends
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.limiter import limiter

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.repositories.monitor_repo import MonitorRepository
from app.repositories.score_repo import ScoreRepository
from app.repositories.report_repo import ReportRepository
from app.services.indicator_service import (
    compute_uptime_indicator,
    compute_ssl_indicator,
    compute_domain_indicator,
    compute_blacklist_indicator,
)
from app.schemas.client_dashboard import (
    LGPDComplianceResponse,
    LGPDArticleStatus,
    LGPDMonitorMapping,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/lgpd", tags=["client-lgpd"])

# Static LGPD article-to-monitor mapping per CONTEXT.md D-06
LGPD_ARTICLE_MAPPING = [
    {
        "article": "Art. 46",
        "title": "Medidas de Seguranca Tecnicas",
        "description": "Monitoramento ativo de vulnerabilidades, criptografia e protecao de borda.",
        "monitors": [
            {"type": "ssl", "label": "Certificado SSL"},
            {"type": "uptime", "label": "Disponibilidade"},
            {"type": "blacklist", "label": "Listas Negras (DNSBL)"},
        ],
    },
    {
        "article": "Art. 48",
        "title": "Comunicacao de Incidentes",
        "description": "Registro de anomalias e alertas para analise e comunicacao de incidentes de seguranca.",
        "monitors": [
            {"type": "uptime", "label": "Disponibilidade"},
            {"type": "blacklist", "label": "Listas Negras (DNSBL)"},
        ],
    },
    {
        "article": "Art. 37",
        "title": "Registro das Operacoes de Tratamento",
        "description": "Relatorios mensais documentando atividades de monitoramento e medidas de seguranca.",
        "monitors": [
            {"type": "reports", "label": "Relatorios Mensais"},
        ],
    },
    {
        "article": "Art. 50",
        "title": "Governanca e Boas Praticas",
        "description": "Security Score periodico e recomendacoes corretivas baseadas em inteligencia artificial.",
        "monitors": [
            {"type": "score", "label": "Score de Seguranca"},
            {"type": "ai_summary", "label": "Resumos de IA"},
        ],
    },
]


def _compute_article_compliance(monitor_statuses: list[str]) -> str:
    """Three-state logic per Pitfall 7: pending != conforme.

    conforme: all monitors ok
    parcial: some ok + some warn/pending
    nao_conforme: any crit
    """
    if not monitor_statuses:
        return "parcial"
    if any(s == "crit" for s in monitor_statuses):
        return "nao_conforme"
    if all(s == "ok" for s in monitor_statuses):
        return "conforme"
    return "parcial"  # mix of ok, warn, pending


@router.get("", response_model=LGPDComplianceResponse)
@limiter.limit("60/minute")
async def lgpd_compliance(
    request: Request,
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """LGPD compliance dashboard. Per LGPD-01, LGPD-02."""
    client_id = client_user.client_id
    monitor_repo = MonitorRepository(session)
    score_repo = ScoreRepository(session)
    report_repo = ReportRepository(session)

    # Fetch monitor results for status computation
    uptime_pct = await monitor_repo.get_uptime_percentage(client_id)
    uptime_result = await monitor_repo.get_latest_result(client_id, "uptime")
    ssl_result = await monitor_repo.get_latest_result(client_id, "ssl")
    domain_result = await monitor_repo.get_latest_result(client_id, "domain")
    blacklist_result = await monitor_repo.get_latest_result(client_id, "blacklist")
    score = await score_repo.get_latest(client_id)
    reports = await report_repo.list_reports(client_id=client_id, status="published")

    # Compute indicator statuses
    avg_ms = uptime_result.response_time_ms if uptime_result and uptime_result.response_time_ms else 0
    indicator_status = {
        "uptime": compute_uptime_indicator(uptime_pct, avg_ms, uptime_result is not None)["status"],
        "ssl": compute_ssl_indicator(ssl_result)["status"],
        "domain": compute_domain_indicator(domain_result)["status"],
        "blacklist": compute_blacklist_indicator(blacklist_result)["status"],
        "score": "ok" if score and score.total >= 50 else ("pending" if not score else "warn"),
        "ai_summary": "ok",  # AI summaries are informational, always "ok" if system runs
        "reports": "ok" if len(reports) > 0 else "pending",
    }

    articles = []
    for mapping in LGPD_ARTICLE_MAPPING:
        monitors = []
        statuses = []
        for m in mapping["monitors"]:
            status = indicator_status.get(m["type"], "pending")
            monitors.append(LGPDMonitorMapping(
                monitor_type=m["type"],
                label=m["label"],
                status=status,
            ))
            statuses.append(status)

        compliance = _compute_article_compliance(statuses)
        ok_count = sum(1 for s in statuses if s == "ok")
        total = len(statuses)
        pct = round((ok_count / total) * 100) if total > 0 else 0

        articles.append(LGPDArticleStatus(
            article=mapping["article"],
            title=mapping["title"],
            description=mapping["description"],
            monitors=monitors,
            compliance_status=compliance,
            compliance_percentage=pct,
        ))

    return LGPDComplianceResponse(articles=articles)
