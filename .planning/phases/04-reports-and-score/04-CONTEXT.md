# Phase 4: Reports and Score - Context

**Gathered:** 2026-03-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Operadores geram relatórios PDF profissionais com security score unificado (0-100) por cliente que justificam a cobrança mensal. Sistema agrega dados de todos os monitors (uptime, SSL, domínio, blacklist, logs, CVEs, Cloudflare), calcula score, pré-preenche template com AI, operador edita/customiza e exporta PDF. Relatório é o produto entregável ao cliente.

</domain>

<decisions>
## Implementation Decisions

### Conteúdo do relatório
- **D-01:** Relatório completo por monitor — 11 seções: Resumo Executivo, Security Score, Uptime & Performance, Certificados SSL, Expiração de Domínios, Blacklist / Reputação IP, Análise de Logs & Ataques, Vulnerabilidades (CVEs), Cloudflare Security, Resumo AI, Recomendações
- **D-02:** Período de dados: últimos 30 dias — alinhado com ciclo de cobrança mensal. Operador gera 1x/mês por cliente
- **D-03:** Seção Cloudflare omitida para clientes sem CF configurado — consistente com Phase 3 (D-16: oculta no dashboard)
- **D-04:** Idioma do relatório: Português BR. Termos técnicos em inglês quando necessário (CVE, CVSS, DNSBL, etc)

### Editor do operador
- **D-05:** Campos estruturados — cada seção tem textarea editável pré-preenchida com dados do sistema. Operador ajusta textos, adiciona observações, habilita/desabilita seções com checkboxes. Sem rich text — texto simples com formatação automática no PDF
- **D-06:** Rascunho salvo no banco com status draft/published. Operador pode pausar e voltar. Histórico de relatórios gerados por cliente
- **D-07:** AI gera rascunho do resumo executivo e recomendações — Claude (Anthropic SDK já integrado, Phase 3) gera texto baseado nos dados do período. Operador revisa e ajusta
- **D-08:** Preview inline na página — botão "Pré-visualizar" mostra como fica o PDF renderizado antes de exportar

### Cálculo do security score
- **D-09:** Pesos por impacto de segurança: Vulnerabilidades (CVEs) 25%, Análise de Logs/Ataques 25%, Uptime & Performance 20%, SSL & Domínio 15%, Blacklist & Reputação IP 15%
- **D-10:** Penalidades extras: CVE crítica aberta -15pts, endpoint down agora -10pts, SSL expirando <7d -10pts
- **D-11:** 4 níveis com cores: Excelente (90-100 #22c55e), Bom (70-89 #0066FF), Atenção (50-69 #f59e0b), Crítico (0-49 #ef4444)
- **D-12:** Recalculado diariamente às 06:30 UTC (após AI summary diário) + on-demand ao gerar relatório. Dashboard sempre mostra último score calculado

### Visual e branding do PDF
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project requirements
- `.planning/REQUIREMENTS.md` — Requirements REPT-01..04, SCOR-01..02
- `.planning/PROJECT.md` — Core value (relatórios profissionais justificam cobrança), constraints (Python+Celery, bootstrapped budget)
- `.planning/ROADMAP.md` — Phase 4 success criteria and dependency on Phase 3

### Prior phase context
- `.planning/phases/01-foundation/01-CONTEXT.md` — Dashboard layout (lista vertical expansível), theme (dark mode #0A1024), alert page design, navegação [Dashboard][Clientes][Alertas]
- `.planning/phases/02-simple-monitors/02-CONTEXT.md` — Alert pipeline (escalation, auto-resolve, anti-flapping), dashboard live data (sparklines, metrics), thresholds de cor
- `.planning/phases/03-deep-monitoring/03-CONTEXT.md` — Log ingest, CVE scanning, Cloudflare integration, AI summaries (on-demand + daily, D-20: disponível para relatórios)

### Existing code (Phase 3 output) — data sources for reports
- `backend/app/api/dashboard.py` — Aggregation logic for all monitors (helper functions: _uptime_indicator, _ssl_indicator, _cve_indicator, _logs_indicator, etc.) — REUSE for report data
- `backend/app/models/` — All data models: Client, MonitorResult, Alert, CveFinding, LogDetection, CloudflareSnapshot, AiSummary, Technology
- `backend/app/repositories/` — Async repositories: monitor_repo (get_uptime_percentage, get_sparkline_data), cve_repo, log_repo, ai_summary_repo, alert_repo
- `backend/app/services/ai_summary_service.py` — Anthropic SDK integration (reuse for report AI prefill)
- `backend/app/celery_app.py` — Beat schedule (add score calculation task at 06:30 UTC)
- `backend/app/monitors/` — Celery task patterns (follow for score calculation task)
- `backend/requirements.txt` — NO PDF library yet — needs WeasyPrint or similar added
- `frontend/src/types/index.ts` — DashboardClient type with health_status, cve_data, log_data, cloudflare_data, ai_summary
- `frontend/src/components/features/dashboard/` — UI patterns: MonitorGrid, MonitorMetric, CveMonitorBlock, LogAnalysisBlock, AiSummaryCard
- `frontend/src/api/` — API client pattern: apiClient<T>(url, options)
- `docker-compose.yml` — PostgreSQL 16, Redis 7, Celery Worker/Beat — PDF lib system deps need Docker validation

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **dashboard.py aggregation**: Helper functions (_uptime_indicator, _ssl_indicator, etc.) — mesma lógica de agregação alimenta os relatórios
- **Repositories async**: get_uptime_percentage(), get_sparkline_data(), get_detection_count_by_severity() — queries prontas para período customizável
- **ai_summary_service.py**: Anthropic SDK wrapper com Haiku/Sonnet — reutilizar para gerar resumo executivo e recomendações do relatório
- **Celery Beat schedule**: Infraestrutura pronta para adicionar task de cálculo de score diário
- **shadcn/ui components**: card, tabs, dialog, accordion, textarea, switch, badge — base para editor de relatório
- **DashboardClient type**: Interface TypeScript completa com todos os dados de monitor — base para ReportData type

### Established Patterns
- **Repository pattern**: Models → Repo → Service → API router (async/await)
- **Celery task pattern**: task → iterate clients → check guard → process → store result
- **Sync DB engine**: Celery workers usam psycopg sync (não asyncpg)
- **Frontend pages**: React Router page com hooks (useQuery/useMutation), componentes em features/

### Integration Points
- **Dashboard API**: Reutilizar lógica de agregação para endpoint de geração de relatório
- **Celery Beat**: Adicionar score calculation task (06:30 UTC daily)
- **Navbar**: Adicionar item "Relatórios" na navegação principal [Dashboard][Clientes][Alertas][Relatórios]
- **Client page**: Vincular relatórios ao cliente (histórico de relatórios por cliente)
- **Docker**: Adicionar system deps do WeasyPrint (cairo, pango, fontconfig) no Dockerfile

</code_context>

<specifics>
## Specific Ideas

- PDF é a cara do serviço pro cliente — tema claro profissional, fundo branco, otimizado pra impressão. Dashboard é dark (ferramenta interna), PDF é light (entregável ao cliente). "Toda consultoria séria (Deloitte, PwC, CrowdStrike) entrega relatório em tema claro."
- AI prefill economiza tempo do operador — sistema gera rascunho inteligente, operador só revisa e ajusta. Semi-automático conforme definido no PROJECT.md
- Score com pesos reais de segurança — CVEs e ataques pesam mais que uptime. Score reflete prioridade real de segurança, não distribuição genérica
- Relatório mensal alinhado com ciclo de cobrança — 1 relatório/mês por cliente justifica o MRR

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 04-reports-and-score*
*Context gathered: 2026-03-23*
