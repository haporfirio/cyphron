# Phase 4: Reports and Score - Research

**Researched:** 2026-03-23
**Domain:** PDF report generation, security scoring, server-side charting, AI content generation
**Confidence:** HIGH

## Summary

Phase 4 generates professional PDF reports with a unified security score (0-100) per client. The system aggregates data from all monitors (uptime, SSL, domain, blacklist, logs, CVEs, Cloudflare), calculates a weighted score, pre-fills report sections with AI-generated text, and lets operators edit/customize before exporting to PDF. The PDF is the deliverable that justifies monthly billing.

The standard stack for this phase is **WeasyPrint 68.1** (HTML/CSS to PDF), **matplotlib 3.10.8** with Agg backend (server-side chart generation as inline SVG), and **Jinja2 3.1.6** (HTML template rendering). WeasyPrint converts HTML+CSS to print-ready PDFs with flexbox/grid support, font embedding, and page break control. Charts are rendered server-side as inline SVG strings via matplotlib and embedded directly in the HTML template before WeasyPrint processes it. The Anthropic SDK (already integrated from Phase 3) generates AI draft text for executive summary and recommendations sections.

**Primary recommendation:** Use WeasyPrint with Jinja2 HTML templates and inline SVG charts from matplotlib. Same HTML template serves both the PDF export (via WeasyPrint) and the browser preview (rendered as HTML in an iframe). This ensures visual consistency between preview and final output.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Relatório completo por monitor — 11 seções: Resumo Executivo, Security Score, Uptime & Performance, Certificados SSL, Expiração de Domínios, Blacklist / Reputação IP, Análise de Logs & Ataques, Vulnerabilidades (CVEs), Cloudflare Security, Resumo AI, Recomendações
- **D-02:** Período de dados: últimos 30 dias — alinhado com ciclo de cobrança mensal. Operador gera 1x/mês por cliente
- **D-03:** Seção Cloudflare omitida para clientes sem CF configurado — consistente com Phase 3 (D-16: oculta no dashboard)
- **D-04:** Idioma do relatório: Português BR. Termos técnicos em inglês quando necessário (CVE, CVSS, DNSBL, etc)
- **D-05:** Campos estruturados — cada seção tem textarea editável pré-preenchida com dados do sistema. Operador ajusta textos, adiciona observações, habilita/desabilita seções com checkboxes. Sem rich text — texto simples com formatação automática no PDF
- **D-06:** Rascunho salvo no banco com status draft/published. Operador pode pausar e voltar. Histórico de relatórios gerados por cliente
- **D-07:** AI gera rascunho do resumo executivo e recomendações — Claude (Anthropic SDK já integrado, Phase 3) gera texto baseado nos dados do período. Operador revisa e ajusta
- **D-08:** Preview inline na página — botão "Pré-visualizar" mostra como fica o PDF renderizado antes de exportar
- **D-09:** Pesos por impacto de segurança: Vulnerabilidades (CVEs) 25%, Análise de Logs/Ataques 25%, Uptime & Performance 20%, SSL & Domínio 15%, Blacklist & Reputação IP 15%
- **D-10:** Penalidades extras: CVE crítica aberta -15pts, endpoint down agora -10pts, SSL expirando <7d -10pts
- **D-11:** 4 níveis com cores: Excelente (90-100 #22c55e), Bom (70-89 #0066FF), Atenção (50-69 #f59e0b), Crítico (0-49 #ef4444)
- **D-12:** Recalculado diariamente às 06:30 UTC (após AI summary diário) + on-demand ao gerar relatório. Dashboard sempre mostra último score calculado
- **D-13:** Tema claro profissional — fundo branco #FFFFFF, texto Orbit Navy #0A1024, acentos Electric Blue #0066FF, headers com borda azul. Otimizado para impressão. Cores de status: verde #22c55e, amarelo #f59e0b, vermelho #ef4444
- **D-14:** Branding: capa com logo Cyphron, nome do cliente, período, Security Score. Rodapé em todas as páginas: "Gerado por Cyphron — [data]" + numeração de página
- **D-15:** Gráficos + tabelas — sparklines de uptime 30d, gauge circular do score, barras de severidade CVE, tabelas de dados. Gráficos gerados server-side (matplotlib ou similar)

### Claude's Discretion
- Biblioteca PDF (WeasyPrint vs ReportLab vs outra — validar deps Docker)
- Biblioteca de gráficos server-side (matplotlib, plotly, ou SVG manual)
- Schema do model Report (campos, relacionamentos, status machine)
- Template HTML/CSS do PDF (layout exato, espaçamento, tipografia)
- Prompt engineering para AI pré-preencher resumo executivo e recomendações
- Fórmula exata do score por subcategoria dentro de cada monitor
- Estrutura das APIs (endpoints, schemas de request/response)
- Preview: implementação (renderização server-side ou client-side)

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REPT-01 | Sistema gera dados agregados em template de relatorio para operador revisar | Report generation endpoint aggregates 30-day data from all repos, fills Jinja2 template, stores as draft. Architecture pattern: ReportDataService collects from all repos, ReportService orchestrates. |
| REPT-02 | Operador pode editar/customizar o relatorio antes de exportar | Report model stores section content as JSON with enabled/content/ai_generated fields. API PATCH endpoint updates sections. Frontend editor with per-section textareas and checkboxes. |
| REPT-03 | Operador pode exportar relatorio final em PDF | WeasyPrint 68.1 converts Jinja2 HTML template (with inline SVG charts) to PDF bytes. API endpoint streams PDF as file download. |
| REPT-04 | Relatorio inclui security score unificado (0-100) por cliente | SecurityScore model stores total, category breakdowns, and penalties. Score rendered as circular gauge SVG in PDF. |
| SCOR-01 | Sistema calcula score 0-100 baseado em uptime, SSL, CVEs, blacklist e anomalias | ScoreCalculationService with weighted formula (D-09) and penalty rules (D-10). Celery task runs daily at 06:30 UTC. |
| SCOR-02 | Score e exibido no dashboard e incluido nos relatorios | Dashboard API returns latest score with breakdown. Frontend ScoreGauge (120px) and ScoreCircle (32px) components. |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| weasyprint | 68.1 | HTML/CSS to PDF conversion | Industry standard for Python PDF from HTML. Supports flexbox, grid, @page rules, font embedding, page breaks. No headless browser needed. |
| matplotlib | 3.10.8 | Server-side chart generation (SVG) | Standard Python charting. Agg backend works headless. Outputs inline SVG strings via BytesIO. Lightweight for sparklines, gauges, bars. |
| jinja2 | 3.1.6 | HTML template rendering | Already a transitive dependency (via FastAPI). Standard template engine for HTML report generation. |
| anthropic | >=0.86.0 | AI text generation for report prefill | Already integrated (Phase 3). Reuse ai_summary_service pattern for report-specific prompts. |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Pillow | (transitive via weasyprint) | Image handling for PDF | Comes with WeasyPrint. Needed for logo embedding in cover page. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| WeasyPrint | ReportLab | ReportLab uses imperative Python API (no HTML/CSS). Much harder to maintain templates. No web preview reuse. WeasyPrint wins for HTML-based reports. |
| WeasyPrint | wkhtmltopdf | Requires headless WebKit. Abandoned upstream. WeasyPrint is actively maintained, pure Python rendering. |
| WeasyPrint | Puppeteer/Playwright | Requires headless Chrome (~400MB). Overkill for this use case. WeasyPrint is lighter and Python-native. |
| matplotlib | plotly | Plotly is JS-first. Kaleido (server-side export) adds complexity. matplotlib is lighter, produces clean SVG directly. |
| matplotlib | manual SVG | Writing SVG by hand works for simple shapes but breaks down for sparklines and data-driven charts. matplotlib handles axes, scaling, and antialiasing. |
| Jinja2 | string formatting | Not viable for 11-section PDF template with conditionals, loops, and layout. Jinja2 is the standard for complex HTML templates. |

**Installation (backend):**
```bash
pip install weasyprint>=68.0 matplotlib>=3.10.0
```

Add to `backend/requirements.txt`:
```
weasyprint>=68.0
matplotlib>=3.10.0
```

**Docker system dependencies** (add to `backend/Dockerfile` before `pip install`):
```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz-subset0 \
    libcairo2 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    fonts-inter \
    && rm -rf /var/lib/apt/lists/*
```

**Frontend (new shadcn components per UI-SPEC):**
```bash
npx shadcn@latest add checkbox sheet
```

## Architecture Patterns

### Recommended Project Structure
```
backend/app/
  models/
    report.py              # Report + SecurityScore SQLAlchemy models
  repositories/
    report_repo.py         # Report CRUD + list queries (async)
    score_repo.py          # SecurityScore CRUD (async)
  services/
    report_service.py      # Report generation orchestrator (data aggregation + AI prefill)
    report_data_service.py # Collects 30-day data from all monitor repos
    score_service.py       # Weighted score calculation logic
    pdf_service.py         # WeasyPrint rendering (HTML template -> PDF bytes)
    chart_service.py       # matplotlib SVG generation (sparklines, gauge, bars)
  api/
    reports.py             # REST endpoints for reports CRUD + PDF export
    scores.py              # REST endpoint for score display + recalculate
  monitors/
    score_calculator.py    # Celery task for daily score calculation (06:30 UTC)
  templates/
    report/
      base.html            # Jinja2 base template with @page rules, fonts, footer
      cover.html            # Cover page template (logo, client, score gauge)
      sections/             # Per-section partials (uptime.html, ssl.html, etc.)
      styles.css            # Print-optimized CSS (light theme, D-13 colors)

frontend/src/
  pages/
    ReportsPage.tsx         # Report list with filters
    ReportEditorPage.tsx    # Editor + preview pane
  components/features/
    reports/
      ReportCard.tsx
      GenerateReportDialog.tsx
      ReportSectionEditor.tsx
      ScoreGauge.tsx         # Circular gauge (reused in dashboard)
      ScoreBreakdown.tsx     # Category progress bars
      PdfPreviewPane.tsx     # iframe/HTML preview
      ReportActionBar.tsx    # Sticky action bar
    dashboard/
      ScoreCircle.tsx        # 32px compact circle for collapsed row
  api/
    reports.ts              # Report API client functions
```

### Pattern 1: Report Data Aggregation Service
**What:** A dedicated service that collects 30-day windowed data from all existing monitor repositories and formats it for report consumption.
**When to use:** When generating a new report or recalculating preview data.
**Example:**
```python
# Source: Project pattern from dashboard.py aggregation logic
class ReportDataService:
    """Collects 30-day windowed data from all monitor repos."""

    def __init__(self, session: AsyncSession):
        self.monitor_repo = MonitorRepository(session)
        self.cve_repo = CveRepository(session)
        self.log_repo = LogRepository(session)
        self.cf_repo = CloudflareRepository(session)
        self.ai_summary_repo = AiSummaryRepository(session)
        self.alert_repo = AlertRepository(session)

    async def collect_report_data(
        self, client_id: int, period_start: datetime, period_end: datetime
    ) -> dict:
        """Aggregate all monitor data for the report period."""
        # Reuse existing repo methods with time windows
        uptime_pct = await self.monitor_repo.get_uptime_percentage(
            client_id, hours=720  # 30 days
        )
        sparkline = await self.monitor_repo.get_sparkline_data(
            client_id, hours=720, limit=30  # daily points
        )
        # ... collect from all repos
        return {
            "uptime": {"percentage": uptime_pct, "sparkline": sparkline, ...},
            "ssl": {...},
            "domain": {...},
            "blacklist": {...},
            "logs": {...},
            "cves": {...},
            "cloudflare": {...},
            "ai_summaries": [...],
        }
```

### Pattern 2: PDF Render Pipeline (HTML Template Reuse for Preview)
**What:** Same Jinja2 HTML template renders both the browser preview (served as HTML) and the PDF export (via WeasyPrint). One template, two output paths.
**When to use:** For preview endpoint and PDF export endpoint.
**Example:**
```python
# Source: WeasyPrint official docs (doc.courtbouillon.org)
from weasyprint import HTML, CSS
from jinja2 import Environment, FileSystemLoader

class PdfService:
    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader("app/templates/report")
        )

    def render_html(self, report_data: dict) -> str:
        """Render report as HTML string (for preview)."""
        template = self.env.get_template("base.html")
        return template.render(**report_data)

    def render_pdf(self, report_data: dict) -> bytes:
        """Render report as PDF bytes (for export)."""
        html_string = self.render_html(report_data)
        return HTML(
            string=html_string,
            base_url="app/templates/report/"
        ).write_pdf(
            stylesheets=[CSS(filename="app/templates/report/styles.css")]
        )
```

### Pattern 3: Weighted Score Calculation with Penalties
**What:** Score starts at weighted average of subcategory scores (0-100 each), then applies penalty deductions with a floor of 0.
**When to use:** Daily Celery task at 06:30 UTC and on-demand when generating a report.
**Example:**
```python
# Source: D-09 weights, D-10 penalties from CONTEXT.md
CATEGORY_WEIGHTS = {
    "cve": 0.25,        # Vulnerabilities
    "logs": 0.25,       # Log analysis / attacks
    "uptime": 0.20,     # Uptime & performance
    "ssl_domain": 0.15, # SSL & domain
    "blacklist": 0.15,  # Blacklist & IP reputation
}

PENALTIES = [
    {"condition": "has_critical_cve", "points": 15, "reason": "CVE critica aberta"},
    {"condition": "endpoint_down_now", "points": 10, "reason": "Endpoint fora do ar"},
    {"condition": "ssl_expiring_7d", "points": 10, "reason": "SSL expirando em menos de 7 dias"},
]

def calculate_score(category_scores: dict, active_penalties: list[dict]) -> dict:
    """Calculate weighted score with penalty deductions."""
    weighted = sum(
        category_scores[cat] * weight
        for cat, weight in CATEGORY_WEIGHTS.items()
    )
    total_penalty = sum(p["points"] for p in active_penalties)
    total = max(0, round(weighted - total_penalty))

    if total >= 90: level = "excellent"
    elif total >= 70: level = "good"
    elif total >= 50: level = "attention"
    else: level = "critical"

    return {"total": total, "level": level, "penalties": active_penalties}
```

### Pattern 4: Server-Side Chart Generation (Inline SVG)
**What:** matplotlib generates charts as SVG strings in memory (BytesIO), embedded directly in the HTML template. No file system, no external URLs.
**When to use:** For sparklines, circular gauge, severity bars in the PDF/preview.
**Example:**
```python
# Source: matplotlib docs (matplotlib.org/stable/api/backend_svg_api.html)
import matplotlib
matplotlib.use("Agg")  # Headless backend — MUST be before pyplot import
import matplotlib.pyplot as plt
from io import BytesIO

def render_sparkline_svg(data_points: list[dict], width=200, height=40) -> str:
    """Generate an inline SVG sparkline from uptime data."""
    fig, ax = plt.subplots(figsize=(width/72, height/72), dpi=72)
    ax.plot(
        [p["time"] for p in data_points],
        [p["ms"] for p in data_points],
        color="#0066FF", linewidth=1.5
    )
    ax.set_axis_off()
    fig.patch.set_alpha(0)

    buf = BytesIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
    plt.close(fig)

    buf.seek(0)
    svg_string = buf.getvalue().decode("utf-8")
    # Strip XML declaration for inline embedding
    return svg_string.split("?>", 1)[-1] if "?>" in svg_string else svg_string
```

### Pattern 5: AI Report Prefill (Reuse Anthropic SDK)
**What:** Reuse the existing `ai_summary_service.py` pattern to generate report-specific text for executive summary and recommendations sections.
**When to use:** During report generation when AI prefill toggle is on.
**Example:**
```python
# Source: Project pattern from ai_summary_service.py
def generate_report_executive_summary(report_data: dict, client_name: str) -> str | None:
    """Generate executive summary draft for report."""
    client = _get_client()
    if not client:
        return None

    system_prompt = (
        "Voce e um analista de seguranca cibernetica escrevendo o resumo executivo "
        "de um relatorio mensal de seguranca para um cliente. Escreva em portugues "
        "brasileiro, tom profissional. Estruture em: visao geral da postura de "
        "seguranca, principais achados positivos, pontos de atencao, e proximos "
        "passos recomendados. Maximo 3 paragrafos."
    )

    user_message = (
        f"Cliente: {client_name}\n"
        f"Periodo: ultimos 30 dias\n"
        f"Security Score: {report_data['score']['total']}/100 ({report_data['score']['level']})\n"
        f"Uptime: {report_data['uptime']['percentage']}%\n"
        f"CVEs: {json.dumps(report_data['cves']['summary'])}\n"
        f"Deteccoes de ataque: {report_data['logs']['detection_count']}\n"
        f"SSL status: {report_data['ssl']['status']}\n"
        f"Blacklist status: {report_data['blacklist']['status']}\n"
    )

    message = client.messages.create(
        model=settings.ANTHROPIC_MODEL_DAILY,  # Sonnet for quality
        max_tokens=1000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )
    return message.content[0].text
```

### Pattern 6: Celery Task for Daily Score Calculation
**What:** Follows the same Celery task pattern established in Phase 2/3 monitors. Uses sync DB session.
**When to use:** Runs at 06:30 UTC daily (after AI summary at 06:00 UTC).
**Example:**
```python
# Source: Project pattern from monitors/ai_summary.py
@celery_app.task(name="app.monitors.score_calculator.calculate_all_scores")
def calculate_all_scores():
    """Calculate security score for all clients. Runs at 06:30 UTC."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for client in clients:
            _calculate_client_score(db, client)
```

### Anti-Patterns to Avoid
- **Client-side PDF generation (jsPDF/html2pdf.js):** These produce low-quality PDFs with no page break control, poor font handling, and no print CSS support. Server-side WeasyPrint produces professional output.
- **Storing rendered HTML in the database:** Store structured data (section content strings + enabled flags), not rendered HTML. Template rendering is cheap and should happen at preview/export time.
- **One monolithic report generation endpoint:** Split data aggregation, AI prefill, and PDF rendering into separate services. The generation endpoint orchestrates them.
- **Inline styles in Jinja2 templates:** Use a separate CSS file. WeasyPrint CSS is standard CSS with @page rules. Separating styles enables easier maintenance and consistent preview/PDF rendering.
- **Generating charts as PNG for PDF:** Use SVG. PNG rasterizes at fixed resolution and looks blurry when printed. SVG scales perfectly at any print resolution.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| PDF generation from HTML | Custom PDF byte manipulation | WeasyPrint `HTML(string=...).write_pdf()` | PDF format is complex (fonts, embedded images, page layout). WeasyPrint handles all edge cases. |
| Chart rendering | Manual SVG path calculations | matplotlib with Agg backend + BytesIO | Axes, scaling, antialiasing, data normalization are non-trivial. matplotlib handles them correctly. |
| HTML template rendering | f-strings or string concatenation | Jinja2 templates with inheritance | 11 sections with conditionals, loops, and layout. Template engine handles escaping, inheritance, partials. |
| Circular gauge SVG | Drawing arcs manually | matplotlib pie/donut chart or SVG arc helper | Circular arc math (stroke-dasharray, stroke-dashoffset, rotation) is error-prone. Use a proven approach. |
| Page numbering in PDF | Manual tracking | WeasyPrint CSS `@page { @bottom-center { content: counter(page) "/" counter(pages) } }` | WeasyPrint handles page counters natively via CSS. |
| Font embedding | Manual font subsetting | WeasyPrint + `@font-face` in CSS | WeasyPrint embeds fonts automatically when declared via CSS `@font-face` or system fonts. |
| AI text generation | LLM prompt chaining | Anthropic SDK `messages.create()` (already integrated) | Pattern established in Phase 3. Reuse `_get_client()` helper and error handling. |

**Key insight:** The PDF generation pipeline has three distinct concerns: data collection (repos), content rendering (Jinja2 + matplotlib), and PDF conversion (WeasyPrint). Each is a solved problem with a standard library. Hand-rolling any of them introduces bugs in edge cases (page breaks, Unicode, chart scaling) that the standard tools handle correctly.

## Common Pitfalls

### Pitfall 1: WeasyPrint System Dependencies Missing in Docker
**What goes wrong:** `pip install weasyprint` succeeds but `import weasyprint` fails at runtime with missing shared library errors (libpango, libcairo).
**Why it happens:** WeasyPrint depends on system C libraries (Pango, Cairo, GDK-PixBuf) that are not installable via pip. The `python:3.14-slim` base image does not include them.
**How to avoid:** Add `apt-get install` step in Dockerfile BEFORE `pip install`. The required packages are: `libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 libcairo2 libgdk-pixbuf2.0-0 libffi-dev`.
**Warning signs:** ImportError mentioning gobject, pango, or cairo when running WeasyPrint in Docker.

### Pitfall 2: matplotlib Display Backend in Docker
**What goes wrong:** `import matplotlib.pyplot as plt` raises error about missing display or X server.
**Why it happens:** The default matplotlib backend tries to connect to a GUI display. Docker containers have no display.
**How to avoid:** Set `matplotlib.use("Agg")` BEFORE importing pyplot. Or set environment variable `MPLBACKEND=Agg` in Dockerfile/docker-compose.
**Warning signs:** RuntimeError about "Tcl wasn't installed properly" or "no display name and no $DISPLAY environment variable".

### Pitfall 3: Sync vs Async Database Access in Celery Tasks
**What goes wrong:** Score calculation Celery task fails because it tries to use async session in a sync context.
**Why it happens:** Celery workers run synchronously. The project uses `database_sync.py` with `get_sync_db()` for Celery tasks (established in Phase 2), but new developers might accidentally import the async repos.
**How to avoid:** Score calculator Celery task MUST use `get_sync_db()` and raw SQLAlchemy sync queries (same pattern as `monitors/ai_summary.py`). API endpoints use async repos normally.
**Warning signs:** "cannot reuse already awaited coroutine" or "no running event loop" errors in Celery worker.

### Pitfall 4: WeasyPrint CSS Differences from Browser CSS
**What goes wrong:** HTML preview looks correct in the browser but the PDF layout breaks (wrong fonts, missing flexbox, broken floats).
**Why it happens:** WeasyPrint has its own CSS engine (not WebKit/Blink). Some CSS features work differently. Flexbox support exists but is described as "not deeply tested" in complex layouts.
**How to avoid:** Keep CSS layout simple. Prefer CSS Grid over complex flexbox nesting. Test with `@media print` rules. Use explicit widths, not auto-sizing. Test PDF output early and iteratively.
**Warning signs:** Elements overlapping, content cut off at page edges, fonts falling back to serif.

### Pitfall 5: Report Data Consistency Window
**What goes wrong:** Report shows data that has changed since the operator started editing. Security score recalculates and the report shows a stale score.
**Why it happens:** Report data is collected at generation time but the report may be edited over hours/days.
**How to avoid:** Store a snapshot of the security score and data at report generation time. The report's `security_score` field is the score AT generation time, not a live reference. On-demand score recalculation updates the stored snapshot.
**Warning signs:** Score in PDF does not match what operator saw in editor.

### Pitfall 6: Large PDF Blocking the API Request
**What goes wrong:** PDF generation takes 5-10 seconds (chart rendering + WeasyPrint conversion). The API request times out or blocks the event loop.
**Why it happens:** WeasyPrint PDF rendering is CPU-bound and synchronous.
**How to avoid:** Run PDF rendering in a thread pool using `asyncio.to_thread()` or `run_in_executor()` to avoid blocking the FastAPI async event loop. For very large reports, consider generating via Celery task and polling for completion.
**Warning signs:** Other API endpoints become slow while a PDF is being generated.

### Pitfall 7: Font Not Available in Docker for PDF
**What goes wrong:** PDF text renders in a fallback serif font instead of Inter.
**Why it happens:** Docker container does not have the Inter font installed. WeasyPrint looks for system fonts or fonts declared via CSS `@font-face`.
**How to avoid:** Install `fonts-inter` via apt-get in Dockerfile (Debian package exists). Or download Inter TTF files and reference via CSS `@font-face` with a local path. The `base_url` parameter in WeasyPrint resolves relative font paths.
**Warning signs:** PDF looks correct in local development (Inter installed on host) but uses wrong font in Docker.

## Subcategory Score Formulas

The following are recommended formulas for each category score (0-100 each), to be weighted by D-09 percentages.

### CVE Category (25%)
```
base = 100
for each active CVE:
  if cvss_severity == "critical": base -= 25
  elif cvss_severity == "high": base -= 15
  elif cvss_severity == "medium": base -= 5
  elif cvss_severity == "low": base -= 2
score = max(0, base)
```

### Logs/Attacks Category (25%)
```
# Based on detection counts in 30-day window
critical_count = detections where severity == "critical"
high_count = detections where severity == "high"
info_count = detections where severity == "info"

if critical_count == 0 and high_count == 0 and info_count == 0:
    score = 100
elif critical_count > 0:
    score = max(0, 30 - (critical_count * 5))
elif high_count > 0:
    score = max(20, 70 - (high_count * 10))
else:
    score = max(60, 95 - (info_count * 2))
```

### Uptime Category (20%)
```
# Direct mapping from uptime percentage
uptime_pct = get_uptime_percentage(client_id, hours=720)  # 30 days
if uptime_pct >= 99.9: score = 100
elif uptime_pct >= 99.5: score = 95
elif uptime_pct >= 99.0: score = 85
elif uptime_pct >= 95.0: score = 60
elif uptime_pct >= 90.0: score = 30
else: score = 0
```

### SSL & Domain Category (15%)
```
score = 100
# SSL check
ssl_days = days until SSL expiry
if ssl_days < 0: score -= 50  # expired
elif ssl_days < 7: score -= 30
elif ssl_days < 14: score -= 15
elif ssl_days < 30: score -= 5

# Domain check
domain_days = days until domain expiry
if domain_days < 0: score -= 50
elif domain_days < 14: score -= 30
elif domain_days < 30: score -= 10
elif domain_days < 60: score -= 5

score = max(0, score)
```

### Blacklist Category (15%)
```
# Binary: listed or clean
if any_ip_listed: score = 0
else: score = 100
```

## Database Schema

### Report Model
```python
class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    period_start: Mapped[datetime.datetime] = mapped_column()
    period_end: Mapped[datetime.datetime] = mapped_column()
    status: Mapped[str] = mapped_column(
        String(20), default="draft"  # "draft" | "published"
    )
    security_score: Mapped[int | None] = mapped_column(nullable=True)
    score_breakdown: Mapped[dict | None] = mapped_column(
        type_=JSON, nullable=True
    )  # {categories: [...], penalties: [...]}
    sections: Mapped[dict] = mapped_column(
        type_=JSON
    )  # [{key, heading, enabled, content, ai_generated}, ...]
    created_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime | None] = mapped_column(
        onupdate=func.now(), nullable=True
    )

    client: Mapped["Client"] = relationship(back_populates="reports")
```

### SecurityScore Model
```python
class SecurityScore(Base):
    __tablename__ = "security_scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    total: Mapped[int] = mapped_column()  # 0-100
    level: Mapped[str] = mapped_column(String(20))  # excellent/good/attention/critical
    categories: Mapped[dict] = mapped_column(
        type_=JSON
    )  # [{key, name, weight, score}, ...]
    penalties: Mapped[list] = mapped_column(
        type_=JSON
    )  # [{reason, points}, ...]
    calculated_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now()
    )

    client: Mapped["Client"] = relationship()
```

**Key design decisions:**
- Report `sections` stored as JSON column (list of objects). This avoids a separate `report_sections` table and simplifies CRUD. 11 sections is a fixed, small number.
- `SecurityScore` is a separate table (not embedded in Report) because it is calculated independently (daily task) and displayed on the dashboard. Reports snapshot the score at generation time into `security_score` + `score_breakdown`.
- The `score_breakdown` on Report is a snapshot of the score at generation time. The `security_scores` table tracks the live/latest score.

## API Structure

### Report Endpoints
```
POST   /api/reports/               # Generate new report (collects data, optional AI prefill)
GET    /api/reports/               # List reports (filter by client_id, status)
GET    /api/reports/{id}           # Get single report with sections
PATCH  /api/reports/{id}           # Update report (sections, status)
DELETE /api/reports/{id}           # Delete report
GET    /api/reports/{id}/preview   # Render HTML preview (same template as PDF)
GET    /api/reports/{id}/pdf       # Generate and stream PDF file
```

### Score Endpoints
```
GET    /api/scores/{client_id}              # Get latest score with breakdown
POST   /api/scores/{client_id}/recalculate  # Trigger on-demand recalculation
```

### Dashboard Extension
```
GET    /api/dashboard/                      # Existing — add security_score field to response
```

## Preview Implementation

**Recommendation: Server-side HTML rendering, displayed in client-side iframe.**

The preview endpoint (`GET /api/reports/{id}/preview`) renders the same Jinja2 HTML template used for PDF generation and returns the HTML string. The frontend displays it in an `<iframe srcDoc={html}>` with the light theme CSS applied. This guarantees the preview matches the PDF output because both use the same template.

**Why not client-side rendering:**
- The PDF template uses CSS `@page` rules, page breaks, and print-specific styling that browsers interpret differently than WeasyPrint
- Server-side rendering ensures the preview is an accurate representation of the PDF
- The HTML template references server-side assets (fonts, logo)

**Debounce strategy:** When operator edits a section, save the draft (PATCH), then re-fetch preview HTML after 500ms debounce. The preview is a lightweight HTML render (no PDF conversion needed), so it is fast.

## Code Examples

Verified patterns from official sources and project conventions:

### WeasyPrint PDF Generation
```python
# Source: doc.courtbouillon.org/weasyprint/stable/api_reference.html
from weasyprint import HTML, CSS

def generate_pdf(html_content: str, css_path: str) -> bytes:
    """Convert HTML string to PDF bytes."""
    return HTML(
        string=html_content,
        base_url="app/templates/report/"
    ).write_pdf(
        stylesheets=[CSS(filename=css_path)]
    )
```

### matplotlib Inline SVG (Agg Backend)
```python
# Source: matplotlib.org/stable/users/explain/figure/backends.html
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from io import BytesIO

def gauge_svg(score: int, level_color: str) -> str:
    """Render circular gauge as inline SVG string."""
    fig, ax = plt.subplots(figsize=(2, 2), subplot_kw={"projection": "polar"})
    # Gauge rendering logic...
    buf = BytesIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue().decode("utf-8").split("?>", 1)[-1]
```

### Jinja2 Template with WeasyPrint @page Rules
```html
<!-- Source: WeasyPrint docs + project conventions -->
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<style>
  @page {
    size: A4;
    margin: 2cm 2.5cm;
    @bottom-center {
      content: "Gerado por Cyphron — {{ generated_date }}";
      font-size: 9pt;
      color: #64748b;
    }
    @bottom-right {
      content: counter(page) "/" counter(pages);
      font-size: 9pt;
      color: #64748b;
    }
  }
  body {
    font-family: "Inter", sans-serif;
    font-size: 11pt;
    color: #0A1024;
    line-height: 1.5;
  }
  .section-heading {
    font-size: 14pt;
    font-weight: 600;
    border-left: 3px solid #0066FF;
    padding-left: 12px;
    margin-bottom: 12px;
    page-break-after: avoid;
  }
  .page-break { page-break-before: always; }
</style>
</head>
<body>
  {% include "cover.html" %}
  {% for section in sections %}
    {% if section.enabled %}
      <div class="page-break"></div>
      {% include "sections/" + section.key + ".html" %}
    {% endif %}
  {% endfor %}
</body>
</html>
```

### FastAPI Streaming PDF Response
```python
# Source: FastAPI docs + project convention
from fastapi.responses import StreamingResponse
from io import BytesIO

@router.get("/{report_id}/pdf")
async def export_pdf(
    report_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = await report_repo.get_by_id(report_id)
    if not report:
        raise HTTPException(404, "Relatorio nao encontrado")

    # Run PDF generation in thread pool (CPU-bound)
    pdf_bytes = await asyncio.to_thread(
        pdf_service.render_pdf, report
    )

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="relatorio-{report.client.name}-{report.period_start.strftime("%Y-%m")}.pdf"'
        },
    )
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| wkhtmltopdf (headless WebKit) | WeasyPrint 68.x (pure Python CSS engine) | 2023-2024 (wkhtmltopdf archived) | No headless browser needed. Better CSS support. Active maintenance. |
| ReportLab imperative API | HTML/CSS to PDF via WeasyPrint | Gradual 2020-2024 | HTML templates are easier to design, maintain, and preview. |
| Client-side PDF (jsPDF) | Server-side PDF | Industry standard | Professional reports need print CSS, page breaks, font embedding. |
| plotly + kaleido for charts | matplotlib + Agg backend for SVG | Stable approach | matplotlib is lighter, produces clean SVG, no JS runtime needed. |
| WeasyPrint without grid/flexbox | WeasyPrint 68.x with grid + flexbox | v62+ (2024) | Modern layouts possible. Grid page breaks supported since late 2025. |

**Deprecated/outdated:**
- **wkhtmltopdf**: Archived, no longer maintained. Do not use for new projects.
- **xhtml2pdf**: Limited CSS support, poor maintenance. WeasyPrint supersedes it.
- **WeasyPrint < 53**: Lacked flexbox. Current v68.1 supports flexbox and grid.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| Config file | `backend/pytest.ini` (if exists) or pyproject.toml |
| Quick run command | `cd backend && python -m pytest tests/test_reports.py tests/test_scores.py -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -x -q --timeout=30` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REPT-01 | Report generation aggregates 30d data | integration | `pytest tests/test_reports.py::test_generate_report -x` | Wave 0 |
| REPT-02 | Report section editing (PATCH) | integration | `pytest tests/test_reports.py::test_update_report_sections -x` | Wave 0 |
| REPT-03 | PDF export returns valid bytes | integration | `pytest tests/test_reports.py::test_export_pdf -x` | Wave 0 |
| REPT-04 | Report includes security score | unit | `pytest tests/test_scores.py::test_score_in_report -x` | Wave 0 |
| SCOR-01 | Score calculation weighted formula | unit | `pytest tests/test_scores.py::test_score_calculation -x` | Wave 0 |
| SCOR-02 | Score in dashboard response | integration | `pytest tests/test_dashboard.py::test_dashboard_includes_score -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_reports.py tests/test_scores.py -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x -q --timeout=30`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_reports.py` -- covers REPT-01, REPT-02, REPT-03, REPT-04
- [ ] `tests/test_scores.py` -- covers SCOR-01, SCOR-02
- [ ] `tests/test_score_calculator.py` -- covers Celery score task
- [ ] `tests/test_chart_service.py` -- covers SVG chart generation
- [ ] WeasyPrint system deps in test environment (may need to mock PDF rendering in CI)

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend | Yes | 3.14 (from Dockerfile) | -- |
| PostgreSQL | Data storage | Yes | 16 (from docker-compose) | -- |
| Redis | Celery broker | Yes | 7 (from docker-compose) | -- |
| Celery | Score task | Yes | >=5.5.3 (from requirements) | -- |
| WeasyPrint | PDF generation | No | -- | Must install (pip + apt system deps) |
| matplotlib | Chart generation | No | -- | Must install (pip) |
| Pango/Cairo (system) | WeasyPrint runtime | No | -- | Must install via apt in Dockerfile |
| Inter font | PDF typography | No | -- | Must install `fonts-inter` in Dockerfile or bundle TTF |
| Anthropic SDK | AI prefill | Yes | >=0.86.0 (from requirements) | -- |
| Node.js / npm | Frontend | Yes | (from package.json scripts) | -- |

**Missing dependencies with no fallback:**
- WeasyPrint + system deps (Pango, Cairo) -- must be added to requirements.txt and Dockerfile
- matplotlib -- must be added to requirements.txt
- Inter font -- must be installed in Docker image

**Missing dependencies with fallback:**
- None -- all missing dependencies must be installed

## Open Questions

1. **Inter font package availability in Debian bookworm (python:3.14-slim base)**
   - What we know: `fonts-inter` exists in recent Debian repos. python:3.14-slim is based on Debian bookworm.
   - What's unclear: Whether `fonts-inter` is in bookworm's apt cache by default or needs a repo addition.
   - Recommendation: Try `apt-get install fonts-inter` in Dockerfile. If not available, download Inter TTF from Google Fonts and bundle in the Docker image via `COPY` + CSS `@font-face`.

2. **WeasyPrint performance for 11-section report with charts**
   - What we know: WeasyPrint renders a typical 10-page report in 1-3 seconds. Charts are inline SVG (no network fetches).
   - What's unclear: Exact rendering time for a report with 5+ SVG charts and 11 sections on the Docker container.
   - Recommendation: Use `asyncio.to_thread()` for PDF rendering to avoid blocking the event loop. Monitor and optimize if >5s.

3. **Circular gauge chart approach**
   - What we know: matplotlib can render polar/donut charts. SVG `circle` with `stroke-dasharray` is another option.
   - What's unclear: Which approach produces the cleanest SVG for both browser preview and PDF.
   - Recommendation: Use matplotlib polar chart for the gauge. It handles anti-aliasing and produces clean SVG. If the output is too complex, fall back to a hand-crafted SVG `circle` element (simpler for a single gauge).

## Sources

### Primary (HIGH confidence)
- [WeasyPrint 68.1 official docs](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) -- installation, system deps, API reference
- [WeasyPrint API Reference](https://doc.courtbouillon.org/weasyprint/stable/api_reference.html) -- HTML class, write_pdf(), CSS class
- [matplotlib backends documentation](https://matplotlib.org/stable/users/explain/figure/backends.html) -- Agg backend for headless rendering
- [matplotlib savefig API](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.savefig.html) -- SVG output to BytesIO
- Project codebase: `backend/app/services/ai_summary_service.py` -- Anthropic SDK integration pattern
- Project codebase: `backend/app/monitors/ai_summary.py` -- Celery task pattern with sync DB
- Project codebase: `backend/app/api/dashboard.py` -- Data aggregation helper functions
- PyPI: weasyprint 68.1, matplotlib 3.10.8, jinja2 3.1.6 -- versions verified via `pip index versions`

### Secondary (MEDIUM confidence)
- [WeasyPrint Docker forums](https://forums.docker.com/t/adding-weasyprint-in-docker/137634) -- Community-verified Dockerfile patterns
- [WeasyPrint changelog](https://doc.courtbouillon.org/weasyprint/stable/changelog.html) -- Grid/flexbox support timeline
- [SecurityScorecard methodology](https://support.securityscorecard.com/hc/en-us/articles/8366223642651-How-SecurityScorecard-calculates-your-scores) -- Industry scoring patterns

### Tertiary (LOW confidence)
- Inter font availability in Debian bookworm -- needs Docker build verification

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- WeasyPrint, matplotlib, Jinja2 are well-documented, actively maintained, versions verified against registry
- Architecture: HIGH -- Follows established project patterns (repos, services, Celery tasks, API routes). Same layered architecture as Phase 1-3.
- Pitfalls: HIGH -- WeasyPrint Docker deps and matplotlib backend issues are well-documented and widely reported. Score calculation is custom but the formula is locked by CONTEXT.md.
- Subcategory formulas: MEDIUM -- Formulas are reasonable and based on industry patterns but are custom implementations. May need tuning after real-world testing.

**Research date:** 2026-03-23
**Valid until:** 2026-04-23 (30 days -- stable stack, no fast-moving dependencies)
