"""Report generation service with AI prefill support.

Orchestrates data collection, score calculation, section assembly, and
optional AI-generated executive summary / recommendations.
"""

import datetime
import json
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.report import Report
from app.repositories.report_repo import ReportRepository
from app.repositories.client_repo import ClientRepository
from app.services.report_data_service import ReportDataService
from app.services import score_service
from app.services.ai_summary_service import _get_client as get_ai_client

logger = logging.getLogger(__name__)

# 12 report sections with Portuguese headings per D-01, D-06
REPORT_SECTIONS = [
    ("executive_summary", "Resumo Executivo"),
    ("lgpd", "Conformidade LGPD"),
    ("security_score", "Security Score"),
    ("uptime", "Uptime e Performance"),
    ("ssl", "Certificados SSL"),
    ("domain", "Expiração de Domínios"),
    ("blacklist", "Blacklist e Reputação IP"),
    ("logs", "Análise de Logs e Ataques"),
    ("cves", "Vulnerabilidades (CVEs)"),
    ("cloudflare", "Cloudflare Security"),
    ("ai_summary", "Resumo AI"),
    ("recommendations", "Recomendações"),
]


class ReportService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.report_repo = ReportRepository(session)
        self.data_service = ReportDataService(session)

    async def generate_report(
        self, client_id: int, ai_prefill: bool = False
    ) -> Report:
        """Generate a full report for a client with 30-day aggregated data.

        Args:
            client_id: The client ID to generate a report for.
            ai_prefill: If True, use AI API to generate executive
                summary and recommendations content.

        Returns:
            The created Report model instance.
        """
        # Get client info for conditional sections
        client_repo = ClientRepository(self.session)
        client = await client_repo.find_by_id(client_id)
        if client is None:
            raise ValueError(f"Client {client_id} not found")

        # Calculate period: last 30 days
        period_end = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        period_start = period_end - datetime.timedelta(days=30)

        # Collect data from all monitors
        report_data = await self.data_service.collect_report_data(
            client_id, period_start, period_end
        )

        # Calculate security score
        cve_summary = report_data["cves"]["summary"]
        detection_counts = report_data["logs"]["detection_counts"]
        uptime_pct = report_data["uptime"]["percentage"]
        ssl_days = report_data["ssl"]["days_remaining"]
        domain_days = report_data["domain"]["days_remaining"]
        blacklist_listed = report_data["blacklist"]["status"] == "listed"

        category_scores = {
            "cve": score_service.calculate_cve_score(cve_summary),
            "logs": score_service.calculate_logs_score(detection_counts),
            "uptime": score_service.calculate_uptime_score(uptime_pct),
            "ssl_domain": score_service.calculate_ssl_domain_score(
                ssl_days, domain_days
            ),
            "blacklist": score_service.calculate_blacklist_score(blacklist_listed),
        }

        penalties = score_service.detect_penalties(uptime_pct, ssl_days)
        score_result = score_service.calculate_score(category_scores, penalties)

        # Build 12 sections
        sections = []
        for key, heading in REPORT_SECTIONS:
            enabled = True
            # Disable cloudflare section if client has no token (D-03)
            if key == "cloudflare" and not client.cloudflare_token:
                enabled = False

            content = _prefill_section_content(key, report_data, score_result)
            sections.append(
                {
                    "key": key,
                    "heading": heading,
                    "enabled": enabled,
                    "content": content,
                    "ai_generated": False,
                }
            )

        # AI prefill for executive_summary and recommendations
        if ai_prefill:
            sections = await _apply_ai_prefill(
                sections, report_data, score_result, client.name
            )

        # Create and save report
        report = Report(
            client_id=client_id,
            period_start=period_start,
            period_end=period_end,
            status="draft",
            security_score=score_result["total"],
            score_breakdown=score_result,
            sections=sections,
        )
        report = await self.report_repo.create(report)
        return report


def _prefill_section_content(key: str, report_data: dict, score: dict) -> str:
    """Generate default text content for a section from aggregated data."""
    if key == "executive_summary":
        return (
            f"Relatório de segurança dos últimos 30 dias. "
            f"Score geral: {score['total']}/100 ({score['level']})."
        )

    if key == "security_score":
        # score_service.calculate_security_score() returns categories as a dict
        # (keyed by slug). Older callers expected a list. Normalize here so
        # this handler works with both formats — same pattern used in
        # pdf_service.py:99-103.
        raw_cats = score.get("categories", {})
        if isinstance(raw_cats, dict):
            cats = list(raw_cats.values())
        else:
            cats = raw_cats
        lines = [f"Score total: {score['total']}/100 - Nível: {score['level']}"]
        for cat in cats:
            lines.append(f"  {cat['name']}: {cat['score']}/100 (peso {cat['weight']})")
        if score.get("penalties"):
            lines.append("Penalidades:")
            for p in score["penalties"]:
                lines.append(f"  -{p['points']}pts: {p['reason']}")
        return "\n".join(lines)

    if key == "uptime":
        d = report_data.get("uptime", {})
        return (
            f"Uptime: {d.get('percentage', 0)}%\n"
            f"Tempo médio de resposta: {d.get('avg_response_ms', 0)}ms"
        )

    if key == "ssl":
        d = report_data.get("ssl", {})
        days = d.get("days_remaining")
        if days is not None:
            return f"Certificado SSL expira em {days} dias."
        return "Dados de SSL não disponíveis."

    if key == "domain":
        d = report_data.get("domain", {})
        days = d.get("days_remaining")
        if days is not None:
            return f"Domínio expira em {days} dias."
        return "Dados de domínio não disponíveis."

    if key == "blacklist":
        d = report_data.get("blacklist", {})
        status = d.get("status", "clean")
        if status == "listed":
            return "ATENÇÃO: IP encontrado em blacklists."
        return "IP limpo, não encontrado em nenhuma blacklist."

    if key == "logs":
        d = report_data.get("logs", {})
        counts = d.get("detection_counts", {})
        if not counts:
            return "Nenhuma detecção registrada no período."
        lines = ["Detecções por severidade:"]
        for sev, count in counts.items():
            lines.append(f"  {sev}: {count}")
        return "\n".join(lines)

    if key == "cves":
        d = report_data.get("cves", {})
        summary = d.get("summary", {})
        total = sum(summary.values())
        if total == 0:
            return "Nenhuma vulnerabilidade CVE encontrada."
        lines = [f"Total de CVEs: {total}"]
        for sev, count in summary.items():
            if count > 0:
                lines.append(f"  {sev}: {count}")
        return "\n".join(lines)

    if key == "cloudflare":
        d = report_data.get("cloudflare", {})
        parts = []
        if d.get("waf"):
            parts.append("WAF: ativo")
        if d.get("ddos"):
            parts.append("DDoS Protection: ativo")
        if d.get("bots"):
            parts.append("Bot Management: ativo")
        return "\n".join(parts) if parts else "Dados do Cloudflare não disponíveis."

    if key == "ai_summary":
        d = report_data.get("ai_summaries", {})
        latest = d.get("latest")
        return latest if latest else "Resumo AI não disponível."

    if key == "lgpd":
        return ""  # Static content in template (D-03)

    if key == "recommendations":
        return "Recomendações serão adicionadas pelo operador."

    return ""


async def _apply_ai_prefill(
    sections: list[dict],
    report_data: dict,
    score: dict,
    client_name: str,
) -> list[dict]:
    """Use AI API to generate executive_summary and recommendations."""
    ai_client = get_ai_client()
    if not ai_client:
        logger.warning("AI API not configured, skipping AI prefill")
        return sections

    system_prompt = (
        "Você é um analista de segurança cibernética escrevendo um relatório "
        "profissional em português brasileiro. Seja objetivo, use dados concretos "
        "e tom executivo. Não use markdown, asteriscos ou emojis."
    )

    # Build context from aggregated data
    context = json.dumps(
        {
            "client": client_name,
            "score": score,
            "uptime": report_data.get("uptime", {}),
            "ssl": report_data.get("ssl", {}),
            "domain": report_data.get("domain", {}),
            "blacklist": report_data.get("blacklist", {}),
            "cves": {
                "summary": report_data.get("cves", {}).get("summary", {}),
                "total_findings": len(
                    report_data.get("cves", {}).get("findings", [])
                ),
            },
            "logs": {
                "detection_counts": report_data.get("logs", {}).get(
                    "detection_counts", {}
                ),
            },
        },
        ensure_ascii=False,
        default=str,
    )

    # Generate executive summary
    try:
        exec_resp = ai_client.chat.completions.create(
            model=settings.AI_MODEL,
            max_tokens=1000,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"Gere um resumo executivo de seguranca para o cliente "
                        f"'{client_name}' com base nos dados:\n{context}"
                    ),
                },
            ],
        )
        exec_content = exec_resp.choices[0].message.content
        for i, s in enumerate(sections):
            if s["key"] == "executive_summary":
                sections[i]["content"] = exec_content
                sections[i]["ai_generated"] = True
                break
    except Exception as e:
        logger.error(f"AI executive summary failed: {e}")

    # Generate recommendations
    try:
        rec_resp = ai_client.chat.completions.create(
            model=settings.AI_MODEL,
            max_tokens=1000,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"Com base nos dados de seguranca do cliente '{client_name}', "
                        f"gere recomendacoes de seguranca priorizadas:\n{context}"
                    ),
                },
            ],
        )
        rec_content = rec_resp.choices[0].message.content
        for i, s in enumerate(sections):
            if s["key"] == "recommendations":
                sections[i]["content"] = rec_content
                sections[i]["ai_generated"] = True
                break
    except Exception as e:
        logger.error(f"AI recommendations failed: {e}")

    return sections
