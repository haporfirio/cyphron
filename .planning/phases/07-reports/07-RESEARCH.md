# Phase 7: Reports - Research

**Researched:** 2026-03-27
**Domain:** PDF generation, email delivery, Celery Beat scheduling, data visualization
**Confidence:** HIGH

## Summary

Phase 7 upgrades the existing PDF report system (v1.0 from Phase 4) to a professional deliverable with real Cyphron branding (rhino logo), an LGPD compliance section, a 30-day score trend chart, automatic email delivery with HTML templates, and monthly automated generation via Celery Beat. The entire backend infrastructure already exists -- PdfService, chart_service, email.py, Celery Beat config, SecurityScore model, and Client model with email/report flags are all in place from Phases 4 and 6.

The key technical challenges are: (1) embedding the rhino logo PNG in the PDF -- the original file is 4.7MB/2881x3913px and MUST be resized before base64 embedding, (2) adding the score trend SVG chart following the established chart_service pattern, (3) configuring fastapi-mail to support both HTML body (from Jinja2 template) and PDF attachment simultaneously, and (4) creating a Celery Beat monthly task that follows the established sync DB pattern from score_calculator.py.

**Primary recommendation:** Follow all established patterns exactly (chart_service SVG generation, Celery sync DB, fastapi-mail ConnectionConfig). Resize the logo to ~200px width before base64 embedding. Use the fastapi-mail built-in Jinja2 template support (TEMPLATE_FOLDER + template_name) for the email template, and UploadFile wrapper for the PDF attachment.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Logo da capa: imagem `rhino_logo_transparent.png` com texto "Cyphron" abaixo -- identidade visual formal e profissional
- **D-02:** Cover atual usa texto "CYPHRON" -- substituir por imagem real. Imagem disponivel em `frontend/src/assets/cyphron_logo/rhino_logo_transparent.png`. Backend precisa ter acesso ao arquivo (copiar para diretorio de assets do backend ou embeddar como base64)
- **D-03:** Conteudo LGPD fixo para todos os clientes -- mesmo texto em todos os relatorios. Sem personalizacao por cliente
- **D-04:** Tom hibrido: introducao executiva acessivel (2-3 paragrafos formais, sem jargao tecnico excessivo) + tabela formal mapeando artigos LGPD para as capacidades do Cyphron
- **D-05:** Estrutura da tabela (Claude's discretion): "Artigo -> O que Cyphron faz" -- cliente ve a obrigacao legal e o que o servico entrega
- **D-06:** Posicao no relatorio: segunda secao, logo apos o Resumo Executivo
- **D-07:** Tipo de grafico: linha com pontos -- serie temporal classica
- **D-08:** Periodo: score diario dos ultimos 30 dias. Se cliente tiver menos de 30 dias de dados, mostrar o que existir
- **D-09:** Gerado via chart_service.py -- adicionar nova funcao render_score_trend_svg()
- **D-10:** Frequencia mensal -- confirmado
- **D-11:** Agendamento Celery Beat: dia e hora a criterio do Claude. Aplica apenas a clientes com setup_status = 'active'
- **D-12:** Destinatarios: operador sempre + cliente PME quando email_report_enabled = True
- **D-13:** Geracao manual: botao "Gerar e Enviar" no dashboard com opcao de nao enviar email
- **D-14:** Template email: curto e formal -- assunto padronizado, saudacao formal, 2-3 linhas mencionando score, PDF em anexo, logo Cyphron no header
- **D-15:** Template HTML de email como arquivo Jinja2 em `backend/app/templates/email/report.html`

### Claude's Discretion
- Layout exato da capa PDF (posicionamento do logo, espacamentos, proporcoes)
- Mapeamento especifico artigo-feature na tabela LGPD (quais features cobrem quais artigos)
- Dia exato do mes para o agendamento Celery Beat mensal
- Estrutura HTML/CSS do template de email (header, body, footer)
- Como embeddar a imagem do logo no PDF (base64 inline vs. arquivo no backend)

### Deferred Ideas (OUT OF SCOPE)
- Relatorio quinzenal -- optou-se por mensal. Pode ser reconsiderado apos feedback do primeiro cliente
- Relatorio com "top 3 achados" no corpo do email -- decidiu-se email curto; detalhe no PDF
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RPT-01 | Relatorio PDF tem design profissional com marca Cyphron, cover page e layout polido | Logo embedding via base64 PNG (tested), cover.html template modification, styles.css updates |
| RPT-02 | Relatorio PDF inclui secao de conformidade LGPD mapeando capacidades para artigos 46, 48, 37, 50 | New lgpd.html section template, inserted as second section in REPORT_SECTIONS list |
| RPT-03 | Relatorio PDF inclui grafico de tendencia do security score ao longo do tempo | render_score_trend_svg() in chart_service.py, SecurityScore model query for last 30 days |
| RPT-04 | Relatorio PDF e enviado automaticamente por email ao operador e/ou cliente apos geracao | fastapi-mail with UploadFile attachment for PDF bytes, send_report_email() in email.py |
| RPT-05 | Geracao de relatorio mensal e agendada automaticamente via Celery Beat | crontab(day_of_month=1, hour=8, minute=0) in celery_app.py, sync DB pattern from score_calculator |
| RPT-06 | Templates de email sao profissionais em HTML com marca Cyphron | Jinja2 template at backend/app/templates/email/report.html, TEMPLATE_FOLDER config |
</phase_requirements>

## Standard Stack

### Core (Already Installed)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| xhtml2pdf | 0.2.17 | Primary PDF renderer | Already primary renderer in pdf_service.py; pure Python, no native deps |
| weasyprint | 68.1 | Fallback PDF renderer | Already installed as fallback; handles @page margin boxes |
| matplotlib | 3.10.8 | Chart SVG generation | Already used for gauge, sparkline, severity_bars in chart_service.py |
| fastapi-mail | 1.6.2 | SMTP email delivery | Already used for password reset; supports Jinja2 templates + attachments |
| celery | 5.6.2 | Task queue + Beat scheduler | Already running 12 scheduled tasks; established patterns |
| jinja2 | (bundled) | HTML template rendering | Already used for PDF templates and available for email templates |
| Pillow | (installed) | Image resizing for logo | Already a dependency of xhtml2pdf/matplotlib |

### No New Dependencies Required
This phase requires zero new pip packages. All functionality is covered by the existing stack.

## Architecture Patterns

### Current Project Structure (Relevant Files)
```
backend/app/
  services/
    pdf_service.py          # PdfService.render_html(), render_pdf() -- MODIFY
    chart_service.py        # SVG chart generators -- ADD render_score_trend_svg()
    report_service.py       # ReportService.generate_report() -- MODIFY (add lgpd section)
    report_data_service.py  # Data aggregation -- ADD score trend data
  utils/
    email.py                # send_password_reset_email() -- ADD send_report_email()
  templates/
    report/
      base.html             # Main template -- MODIFY (add score_trend_svg context)
      cover.html            # Cover page -- MODIFY (replace text with logo image)
      styles.css            # PDF styles -- ADD cover-logo-img styles
      sections/
        executive_summary.html  # Existing
        security_score.html     # Existing -- ADD score trend chart
        lgpd.html               # NEW -- LGPD compliance section
    email/                  # NEW directory
      report.html           # NEW -- Email template
  celery_app.py             # Beat schedule -- ADD monthly report task
  monitors/
    report_generator.py     # NEW -- Celery task for monthly report generation
  api/
    reports.py              # Report endpoints -- ADD send_email option to create
```

### Pattern 1: Logo Embedding via Base64 PNG (Resized)
**What:** Resize the 4.7MB rhino logo to ~200px width, convert to base64, embed in cover.html via data URI
**When to use:** At PDF render time in pdf_service.py
**Why base64 over file path:** xhtml2pdf resolves paths relative to its working directory, base64 is portable and works identically in both xhtml2pdf and WeasyPrint fallback

**CRITICAL:** The original `rhino_logo_transparent.png` is 2881x3913px (4.7MB). Embedding the original as base64 would produce a 6.4MB string in the HTML, causing severe performance issues and potential memory errors. The image MUST be resized.

**Approach:**
1. At application startup or first render, resize the logo using Pillow to 200px width (maintaining aspect ratio)
2. Convert resized PNG to base64 string
3. Cache the base64 string (module-level variable in pdf_service.py)
4. Pass as template context variable `logo_base64` to cover.html

```python
# In pdf_service.py
import base64
from io import BytesIO
from PIL import Image

_logo_base64_cache: str | None = None

def _get_logo_base64() -> str:
    """Resize rhino logo and return base64 PNG string. Cached after first call."""
    global _logo_base64_cache
    if _logo_base64_cache:
        return _logo_base64_cache

    logo_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "assets", "rhino_logo_transparent.png"
    )
    if not os.path.exists(logo_path):
        return ""

    img = Image.open(logo_path)
    # Resize to 200px width, maintaining aspect ratio
    target_width = 200
    ratio = target_width / img.width
    target_height = int(img.height * ratio)
    img = img.resize((target_width, target_height), Image.LANCZOS)

    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    _logo_base64_cache = base64.b64encode(buf.getvalue()).decode()
    return _logo_base64_cache
```

**Verified:** xhtml2pdf 0.2.17 successfully renders `data:image/png;base64,...` in img tags (tested locally).

### Pattern 2: Score Trend Chart (chart_service.py)
**What:** New `render_score_trend_svg()` function following the existing gauge/sparkline/severity_bars pattern
**When to use:** Called from pdf_service.py render_html() alongside other chart renders

```python
# In chart_service.py -- follows exact same pattern as existing functions
def render_score_trend_svg(
    scores: list[dict],  # [{"date": "2026-03-01", "score": 85}, ...]
    width: int = 400,
    height: int = 150,
    line_color: str = "#0066FF",
    point_color: str = "#0A1024",
) -> str:
    """Generate a score trend line chart with data points.

    Args:
        scores: List of dicts with "date" (str) and "score" (int) keys.
        width: Chart width in pixels.
        height: Chart height in pixels.
        line_color: Line color.
        point_color: Data point marker color.

    Returns:
        Inline SVG string (no XML declaration).
    """
    plt, patches, np = _get_plt()
    fig, ax = plt.subplots(figsize=(width / 72, height / 72), dpi=72)

    if scores:
        x = list(range(len(scores)))
        y = [s["score"] for s in scores]
        ax.plot(x, y, color=line_color, linewidth=2, marker="o",
                markersize=4, markerfacecolor=point_color)
        ax.fill_between(x, y, alpha=0.05, color=line_color)
        ax.set_ylim(0, 105)
        # Date labels on x-axis (sparse for readability)
        # ... label formatting

    # ... standard cleanup, save to BytesIO, return _svg_to_inline(buf)
```

### Pattern 3: LGPD Section Template
**What:** Static HTML section with intro paragraphs + article mapping table
**When to use:** Rendered as the second section in every report

The LGPD section is fixed content (D-03), not dynamic. It should be a Jinja2 template that does NOT depend on any data variables -- pure static HTML with the article mapping table.

LGPD Articles to map:
- **Art. 46:** Medidas de seguranca -- Cyphron provides continuous security monitoring, vulnerability scanning, attack detection
- **Art. 48:** Comunicacao de incidentes -- Cyphron provides real-time alerting, incident documentation in reports
- **Art. 37:** Registro de atividades de tratamento -- Cyphron provides audit logging, access log analysis
- **Art. 50:** Boas praticas e governanca -- Cyphron provides regular security assessments, trend tracking, recommendations

### Pattern 4: Email with PDF Attachment (fastapi-mail)
**What:** Send HTML email with PDF file attached using existing fastapi-mail infrastructure
**When to use:** After report PDF is generated, triggered by manual "Gerar e Enviar" or automatic monthly task

fastapi-mail accepts attachments as `UploadFile | Dict | str`:
- `UploadFile`: wrap in-memory PDF bytes with `UploadFile(filename="report.pdf", file=BytesIO(pdf_bytes))`
- Jinja2 templates: set `TEMPLATE_FOLDER` in ConnectionConfig, use `template_body` parameter in MessageSchema + `template_name` in send_message()

```python
# In email.py
from pathlib import Path
from starlette.datastructures import UploadFile

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "email"

async def send_report_email(
    recipients: list[str],
    client_name: str,
    period: str,
    score: int,
    pdf_bytes: bytes,
    pdf_filename: str,
) -> None:
    config = _get_mail_config()
    if config is None:
        logger.warning("SMTP not configured, skipping report email")
        return

    # Add template folder to config
    config.TEMPLATE_FOLDER = _TEMPLATE_DIR

    message = MessageSchema(
        subject=f"Relatorio de Seguranca Mensal -- {client_name} -- {period}",
        recipients=recipients,
        template_body={
            "client_name": client_name,
            "period": period,
            "score": score,
        },
        subtype=MessageType.html,
        attachments=[
            UploadFile(
                filename=pdf_filename,
                file=io.BytesIO(pdf_bytes),
                headers={"content-type": "application/pdf"},
            )
        ],
    )

    fm = FastMail(config)
    await fm.send_message(message, template_name="report.html")
```

### Pattern 5: Monthly Celery Beat Task
**What:** Celery task that generates reports for all active clients on the 1st of each month
**When to use:** Added to celery_app.py beat_schedule

Follows the exact pattern from `score_calculator.py`:
1. Sync DB via `get_sync_db()` context manager
2. Query all active clients (`setup_status = 'active'`)
3. For each client: generate report, generate PDF, send email
4. Handle errors per-client (don't let one failure stop all)

```python
# In celery_app.py
"generate-monthly-reports": {
    "task": "app.monitors.report_generator.generate_monthly_reports",
    "schedule": crontab(day_of_month=1, hour=8, minute=0),  # 1st of month, 08:00 UTC
},
```

**Day 1 at 08:00 UTC rationale:** Score calculation runs at 06:30 UTC. The 1st of the month gives the previous month's data. 08:00 is after score calc (06:30) and during Brazilian business hours (05:00 BRT).

### Anti-Patterns to Avoid
- **Embedding the raw 4.7MB logo:** Will cause 6.4MB base64 string, memory issues, slow rendering. Always resize first.
- **Using async DB in Celery tasks:** Celery workers use sync psycopg driver (established pattern). Never use asyncpg in Celery context.
- **Inline HTML email body:** Password reset email currently uses inline HTML. The report email MUST use a separate Jinja2 template file per D-15.
- **Creating a new email library:** fastapi-mail is already integrated and handles SMTP via Resend. Do not hand-roll SMTP.
- **SVG charts as separate files:** The established pattern is inline SVG strings passed as template context. Do not change to file-based charts.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF generation | Custom PDF builder | xhtml2pdf + WeasyPrint (existing) | Already working with fallback pattern |
| SVG charts | Canvas/D3.js/manual SVG | matplotlib Agg backend (existing) | Established pattern in chart_service.py, 3 working functions |
| Email delivery | smtplib/aiosmtplib | fastapi-mail (existing) | Already configured for Resend SMTP, handles TLS/auth |
| Email templates | Inline HTML strings | Jinja2 template files | D-15 mandates file-based templates; maintainable |
| Image resizing | ImageMagick/ffmpeg | Pillow (existing dep) | Already installed via xhtml2pdf/matplotlib deps |
| Scheduled tasks | APScheduler/cron jobs | Celery Beat (existing) | 12 tasks already running; established config pattern |
| Logo base64 caching | Redis/file cache | Module-level variable | Simple, the image never changes at runtime |

## Common Pitfalls

### Pitfall 1: Oversized Logo Image
**What goes wrong:** Embedding the 4.7MB PNG as base64 creates a 6.4MB string in the HTML, causing slow PDF rendering, high memory usage, and potential xhtml2pdf timeouts.
**Why it happens:** The source image is 2881x3913px -- far larger than needed for a PDF cover page.
**How to avoid:** Resize to ~200px width using Pillow at first use, cache the base64 result. The resized image will be ~5-15KB.
**Warning signs:** PDF generation takes >10 seconds, memory spikes during render.

### Pitfall 2: xhtml2pdf SVG Data URI Charset Issue
**What goes wrong:** xhtml2pdf's regex for data URIs does not support `charset=utf-8` parameter in SVG data URIs (GitHub issue #421).
**Why it happens:** The regex pattern in xhtml2pdf/util.py is too restrictive.
**How to avoid:** Use inline SVG (current approach) -- the existing chart_service outputs raw SVG strings embedded directly in HTML via `{{ svg | safe }}`. Do NOT switch to base64 SVG data URIs. For the PNG logo, base64 data URI works fine (tested).
**Warning signs:** Images appear blank in xhtml2pdf output.

### Pitfall 3: Async/Sync Mismatch in Celery Task
**What goes wrong:** Using async functions (asyncpg, async session) in Celery worker context causes "no running event loop" errors.
**Why it happens:** Celery workers run synchronously with psycopg driver, not asyncpg.
**How to avoid:** Follow the score_calculator.py pattern exactly: `get_sync_db()` context manager, plain sync SQLAlchemy queries. For sending email (which is async via fastapi-mail), use `asyncio.run()` or create a dedicated sync wrapper.
**Warning signs:** "RuntimeError: no current event loop" in Celery worker logs.

### Pitfall 4: fastapi-mail TEMPLATE_FOLDER Must Be a Directory
**What goes wrong:** Setting TEMPLATE_FOLDER to a non-existent path causes a pydantic validation error at ConnectionConfig creation time.
**Why it happens:** fastapi-mail validates TEMPLATE_FOLDER exists using pydantic's PathType('dir').
**How to avoid:** Create the `backend/app/templates/email/` directory BEFORE configuring ConnectionConfig. Or set TEMPLATE_FOLDER only when sending template-based emails.
**Warning signs:** Pydantic ValidationError on TEMPLATE_FOLDER field.

### Pitfall 5: Email Send Failure Should Not Block Report Generation
**What goes wrong:** SMTP error during email send causes the entire report generation to fail, losing the generated PDF.
**Why it happens:** Email send is coupled to report generation without error isolation.
**How to avoid:** Save the report to DB first (with PDF bytes or status), THEN attempt email send in a try/except. Log email failures but don't raise. The report should be marked "generated" regardless of email success.
**Warning signs:** Reports disappearing when SMTP is misconfigured.

### Pitfall 6: Monthly Task Running for Inactive Clients
**What goes wrong:** Report generated for clients with `setup_status != 'active'`, wasting resources and potentially sending emails to non-active accounts.
**Why it happens:** Query doesn't filter by setup_status.
**How to avoid:** Filter `Client.setup_status == 'active'` in the monthly task query (D-11).
**Warning signs:** Reports appearing for "pending" or "suspended" clients.

### Pitfall 7: PDF Generation in Async Context Without Thread Pool
**What goes wrong:** PDF rendering (CPU-bound) blocks the async event loop, causing other requests to stall.
**Why it happens:** xhtml2pdf/WeasyPrint are synchronous CPU-heavy operations.
**How to avoid:** Always use `await asyncio.to_thread(pdf_service.render_pdf, ...)` in async endpoints (already established in reports.py export_pdf endpoint).
**Warning signs:** Slow API responses during PDF generation.

## Code Examples

### Score Trend Data Query (Sync - for Celery)
```python
# In report_generator.py (Celery task context)
from sqlalchemy import select
from app.models.security_score import SecurityScore
from datetime import datetime, timedelta, timezone

def _get_score_trend(db, client_id: int, days: int = 30) -> list[dict]:
    """Get daily scores for the last N days."""
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    rows = db.execute(
        select(SecurityScore.total, SecurityScore.calculated_at)
        .where(
            SecurityScore.client_id == client_id,
            SecurityScore.calculated_at >= since,
        )
        .order_by(SecurityScore.calculated_at.asc())
    ).all()
    return [
        {"date": row.calculated_at.strftime("%d/%m"), "score": row.total}
        for row in rows
    ]
```

### Score Trend Data Query (Async - for API endpoints)
```python
# In report_data_service.py
from sqlalchemy import select
from app.models.security_score import SecurityScore

async def get_score_trend(self, client_id: int, since: datetime) -> list[dict]:
    """Get daily security scores for trend chart."""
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
```

### Email Template HTML (report.html)
```html
<!-- backend/app/templates/email/report.html -->
<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="UTF-8"></head>
<body style="font-family: 'Inter', Arial, sans-serif; background: #f8fafc; margin: 0; padding: 20px;">
  <div style="max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 8px; overflow: hidden;">
    <!-- Header with logo -->
    <div style="background: #0A1024; padding: 24px; text-align: center;">
      <img src="cid:cyphron_logo" alt="Cyphron" style="height: 40px;" />
      <p style="color: #0066FF; font-size: 18px; font-weight: 700; margin: 8px 0 0;">CYPHRON</p>
    </div>
    <!-- Body -->
    <div style="padding: 32px;">
      <p style="color: #0A1024;">Prezado(a),</p>
      <p style="color: #0A1024;">
        Segue em anexo o Relatorio de Seguranca Mensal de
        <strong>{{ body.client_name }}</strong> referente ao periodo {{ body.period }}.
      </p>
      <p style="color: #0A1024;">
        O Security Score do periodo e: <strong style="color: #0066FF;">{{ body.score }}/100</strong>
      </p>
      <p style="color: #64748b; font-size: 14px;">
        O relatorio completo com todos os detalhes encontra-se no PDF em anexo.
      </p>
    </div>
    <!-- Footer -->
    <div style="background: #f8fafc; padding: 16px; text-align: center; border-top: 1px solid #e2e8f0;">
      <p style="color: #94a3b8; font-size: 12px; margin: 0;">
        Cyphron Security -- Monitoramento continuo de seguranca
      </p>
    </div>
  </div>
</body>
</html>
```

### LGPD Section Template (lgpd.html)
```html
<!-- backend/app/templates/report/sections/lgpd.html -->
<h2 class="section-heading">Conformidade LGPD</h2>

<div class="section-content">
  <p>
    A Lei Geral de Protecao de Dados (LGPD - Lei no 13.709/2018) estabelece
    diretrizes para o tratamento de dados pessoais no Brasil. O monitoramento
    continuo de seguranca realizado pelo Cyphron apoia diretamente o cumprimento
    das obrigacoes previstas na legislacao.
  </p>
  <p>
    A tabela abaixo demonstra como as capacidades de monitoramento do Cyphron
    contribuem para o atendimento dos artigos mais relevantes da LGPD.
  </p>

  <table>
    <thead>
      <tr>
        <th>Artigo LGPD</th>
        <th>Obrigacao</th>
        <th>O que Cyphron Entrega</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Art. 46</strong></td>
        <td>Medidas de seguranca tecnicas e administrativas</td>
        <td>Monitoramento 24/7 de uptime, SSL, vulnerabilidades (CVEs), blacklists e ataques detectados em logs</td>
      </tr>
      <tr>
        <td><strong>Art. 48</strong></td>
        <td>Comunicacao de incidentes de seguranca</td>
        <td>Alertas em tempo real para incidentes criticos com documentacao detalhada no relatorio mensal</td>
      </tr>
      <tr>
        <td><strong>Art. 37</strong></td>
        <td>Registro de operacoes de tratamento</td>
        <td>Logs de auditoria estruturados, analise de logs de acesso e deteccao de anomalias</td>
      </tr>
      <tr>
        <td><strong>Art. 50</strong></td>
        <td>Boas praticas e governanca</td>
        <td>Avaliacoes regulares de seguranca com Security Score, tendencias mensais e recomendacoes priorizadas</td>
      </tr>
    </tbody>
  </table>
</div>
```

## State of the Art

| Old Approach (Phase 4) | Current Approach (Phase 7) | Impact |
|------------------------|---------------------------|--------|
| Text "CYPHRON" as logo | Actual rhino logo PNG (resized, base64) | Professional branding |
| No LGPD section | Static LGPD compliance section | Legal credibility for PME clients |
| No score trend chart | 30-day score trend line chart | Visual proof of continuous monitoring |
| Manual PDF download only | Auto email delivery with PDF attached | Automated deliverable |
| No scheduled generation | Monthly Celery Beat task | Zero operator intervention |
| Inline HTML email (password reset) | File-based Jinja2 email template | Maintainable, branded emails |

## Open Questions

1. **Logo in email header**
   - What we know: D-14 requests logo Cyphron no header do email. Email clients block external images by default.
   - What's unclear: Whether to use inline CID attachment for the email logo (reliable but adds complexity) or a hosted URL (simpler but blocked by default).
   - Recommendation: Use a small inline CID-attached logo image for the email header -- it's more reliable across email clients, and the logo is small enough after resizing.

2. **Operator email address for report delivery**
   - What we know: D-12 says operator (Henrique) always receives the report. SMTP_FROM is configured.
   - What's unclear: Whether SMTP_FROM is the right source for the operator's recipient address, or if a separate config is needed.
   - Recommendation: Add an `OPERATOR_EMAIL` setting to config.py (defaulting to SMTP_FROM) for explicit control. This separates "send from" from "send to".

3. **Report status after automatic generation**
   - What we know: Manual reports go through draft -> published flow. Monthly auto-generated reports need a status.
   - What's unclear: Should auto-generated reports be "draft" (requiring operator review) or "published" (fully automatic)?
   - Recommendation: Auto-generated reports should be created as "published" status since they use the same data aggregation + AI prefill as manual reports and are meant to be sent without intervention.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| xhtml2pdf | PDF generation | Yes | 0.2.17 | WeasyPrint 68.1 (already configured) |
| weasyprint | PDF fallback | Yes | 68.1 | -- |
| matplotlib | Chart generation | Yes | 3.10.8 | -- |
| fastapi-mail | Email delivery | Yes | 1.6.2 | -- |
| Pillow | Image resizing | Yes | (installed) | -- |
| celery | Task scheduling | Yes | 5.6.2 | -- |
| Redis | Celery broker | Yes | (via Docker) | -- |
| SMTP (Resend) | Email send | External | -- | Log warning if not configured |

**Missing dependencies with no fallback:** None.

**Missing dependencies with fallback:** None. All required tools are installed.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio |
| Config file | `backend/pyproject.toml` (asyncio_mode = "auto", timeout = 30) |
| Quick run command | `cd backend && python -m pytest tests/test_reports.py -x` |
| Full suite command | `cd backend && python -m pytest tests/ -x --timeout=30` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| RPT-01 | PDF cover has logo image, professional layout | unit | `pytest tests/test_reports.py::test_cover_has_logo_image -x` | Partial (test_reports.py exists, test needs adding) |
| RPT-02 | PDF has LGPD section with 4 articles | unit | `pytest tests/test_reports.py::test_lgpd_section_exists -x` | Needs adding |
| RPT-03 | PDF includes score trend chart | unit | `pytest tests/test_chart_service.py::test_render_score_trend_svg -x` | Needs adding |
| RPT-04 | Email sent with PDF attachment after generation | unit | `pytest tests/test_reports.py::test_send_report_email -x` | Needs adding |
| RPT-05 | Monthly Celery Beat task generates reports | unit | `pytest tests/test_reports.py::test_monthly_report_task -x` | Needs adding |
| RPT-06 | Email template is professional HTML | unit | `pytest tests/test_reports.py::test_email_template_renders -x` | Needs adding |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_reports.py tests/test_chart_service.py -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_reports.py` -- extend with RPT-01 through RPT-06 tests (logo, LGPD, email, monthly task)
- [ ] `tests/test_chart_service.py` -- add test_render_score_trend_svg
- [ ] No new framework install needed -- pytest infrastructure fully in place

## Sources

### Primary (HIGH confidence)
- **xhtml2pdf base64 PNG support:** Verified locally -- `pisa.CreatePDF()` with `data:image/png;base64,...` succeeds (err=0)
- **xhtml2pdf inline SVG support:** Verified locally -- inline SVG strings render correctly
- **fastapi-mail MessageSchema:** Inspected source -- `attachments: List[UploadFile | Dict | str]`
- **fastapi-mail ConnectionConfig:** Inspected source -- `TEMPLATE_FOLDER: Path | None = None`
- **Celery Beat crontab:** [Celery 5.6.2 docs](https://docs.celeryq.dev/en/stable/reference/celery.schedules.html) -- `crontab(day_of_month=1, hour=8, minute=0)`
- **Existing codebase:** All patterns verified by reading source files directly

### Secondary (MEDIUM confidence)
- [fastapi-mail examples](https://sabuhish.github.io/fastapi-mail/example/) -- template_body and template_name usage
- [fastapi-mail GitHub](https://github.com/sabuhish/fastapi-mail) -- attachment dict format with headers

### Tertiary (LOW confidence)
- **xhtml2pdf SVG data URI limitation:** [GitHub issue #421](https://github.com/xhtml2pdf/xhtml2pdf/issues/421) -- SVG base64 with charset parameter fails. Irrelevant since we use inline SVG, not base64 SVG.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all packages already installed and verified locally
- Architecture: HIGH -- all patterns follow established codebase conventions with zero new abstractions
- Pitfalls: HIGH -- critical ones (logo size, SVG URI, async/sync) verified by local testing
- Email integration: MEDIUM -- fastapi-mail template_body + attachments combo verified via source inspection but not end-to-end tested

**Research date:** 2026-03-27
**Valid until:** 2026-04-27 (stable -- no fast-moving dependencies)
