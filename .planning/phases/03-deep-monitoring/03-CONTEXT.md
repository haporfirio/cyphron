# Phase 3: Deep Monitoring - Context

**Gathered:** 2026-03-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Sistema ingere access logs via API push, detecta padrões de ataque (SQLi, XSS, brute force, directory traversal, SSRF) e anomalias (rate spikes, geo suspeita, user-agents maliciosos), escaneia CVEs via fingerprinting ativo de tecnologias, puxa dados de segurança do Cloudflare, e gera resumos AI de anomalias via Claude API. Dashboard passa a exibir dados de log analysis, CVEs detectados, e métricas Cloudflare ao vivo.

</domain>

<decisions>
## Implementation Decisions

### Ingestão de logs
- **D-01:** API push endpoint — cada cliente configura rsyslog/filebeat no onboarding (~15min setup) apontando para endpoint HTTP POST do Cyphron. Logs chegam automaticamente, sem upload manual.
- **D-02:** Autenticação por API key única por cliente, gerada no cadastro. Simples de configurar, fácil de revogar.
- **D-03:** Formatos aceitos: nginx access log (combined/custom), Apache access log (combined/common), Cloudflare JSON nativo.
- **D-04:** Retenção de 90 dias para logs brutos. Após 90 dias, dados são purgados (resumos/alertas gerados permanecem).
- **D-05:** Storage no PostgreSQL — volume gerenciável com 1-5 clientes. Particionamento por mês se necessário.
- **D-06:** IPs armazenados normalmente sem anonimização — base legal é legítimo interesse (ferramenta interna de segurança, não SaaS público).

### Detecção de ataques e anomalias
- **D-07:** 3 níveis de severidade para detecções de log: INFO (rate spikes leves, geo suspeita), HIGH (patterns de ataque individuais), CRITICAL (brute force ativo, múltiplos patterns simultâneos). Diferente dos monitors simples (Phase 2) que usam só HIGH/CRITICAL.
- **D-08:** Rate spikes via baseline automático — sistema aprende volume normal nos primeiros 7 dias por cliente. Alerta quando volume excede 3x a média histórica em janela de 5 minutos.
- **D-09:** Geolocalização suspeita via lista de países esperados por cliente — operador configura países permitidos na edição do cliente. Acessos de fora da lista geram alerta.
- **D-10:** Mesmo pipeline de alertas da Phase 2 — novos alert_types (sqli, xss, brute_force, traversal, ssrf, rate_spike, geo_anomaly, malicious_ua). Usa mesma dedup, escalation, auto-resolve, anti-flapping e Telegram.

### CVE scanning + fingerprinting
- **D-11:** Fingerprinting ativo — analisa HTTP headers, HTML meta tags, JS libs detectáveis, E faz requests ativos a paths conhecidos (/wp-admin, /robots.txt, etc). Cobertura máxima.
- **D-12:** Fonte CVE: NVD API direta (NIST). Gratuita, oficial, atualizada. Rate limit gerenciável com 1-5 clientes.
- **D-13:** Frequência de scan: 1x por semana. Operador pode forçar scan manual.
- **D-14:** Dashboard: card colapsado mostra contagem por severidade (ex: "2 críticos, 5 altos"). Card expandido lista cada CVE com CVSS score, tecnologia afetada e link NVD.

### Cloudflare integration
- **D-15:** Dados exibidos: WAF events, DDoS mitigation stats, bot scores, bandwidth/cache stats — todos os 4 módulos.
- **D-16:** Seção Cloudflare oculta para clientes sem CF configurado — sem placeholder vazio, sem mensagem "não configurado".
- **D-17:** API token por cliente — operador cadastra token read-only do Cloudflare na página de edição do cliente.

### AI summaries
- **D-18:** Claude API (Haiku/Sonnet) via Anthropic SDK. Budget-friendly, boa qualidade de resumo.
- **D-19:** Dois modos: (1) on-demand por anomalia — gera summary quando ataque/rate spike/CVE crítico é detectado, aparece no detalhe do alerta; (2) summary diário agendado — consolida eventos das últimas 24h por cliente, aparece como card no dashboard.
- **D-20:** Summaries ficam disponíveis para inclusão em relatórios (Phase 4).

### Claude's Discretion
- Implementação exata do parser de logs (nginx/Apache/Cloudflare)
- Regex patterns para detecção de SQLi, XSS, traversal, SSRF
- Thresholds de brute force (falhas por IP em janela de tempo)
- Lista de user-agents maliciosos conhecidos
- Base de paths conhecidos para fingerprinting ativo
- Prompt engineering para AI summaries (on-demand e diário)
- Estrutura de tabela para logs no PostgreSQL (particionamento, índices)
- Retry logic e error handling para NVD API e Cloudflare API
- Frequência de pull dos dados Cloudflare
- GeoIP database/service para resolução de IPs em países

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project requirements
- `.planning/REQUIREMENTS.md` — Requirements LOGS-01..10, VULN-01..03, TECH-01..02, AISM-01..02, CFIR-01..03
- `.planning/PROJECT.md` — Core value, constraints (Python+Celery backend, 2 operators, bootstrapped budget)
- `.planning/ROADMAP.md` — Phase 3 success criteria and dependency on Phase 2

### Prior phase context
- `.planning/phases/01-foundation/01-CONTEXT.md` — Dashboard layout (lista vertical expansível), theme (dark mode SOC), alert page design, client management UX
- `.planning/phases/02-simple-monitors/02-CONTEXT.md` — Alert pipeline (D-01..D-04: escalation, auto-resolve, anti-flapping), Telegram (D-10..D-13), dashboard live data (D-05..D-09), monitor config (D-14..D-15)

### Existing code (Phase 2 output)
- `backend/app/celery_app.py` — Celery app + Beat schedule (add new tasks here)
- `backend/app/services/monitor_service.py` — Alert dedup, escalation, auto-resolve, anti-flapping, Telegram dispatch (reuse for log alerts)
- `backend/app/models/monitor_result.py` — MonitorResult model (extend monitor_type for new types)
- `backend/app/models/monitor_config.py` — Per-client monitor config (extend for log/CVE/CF settings)
- `backend/app/models/alert.py` — Alert model with severity enum, status enum, alert_type, technical_data JSON
- `backend/app/monitors/` — Existing monitor tasks (pattern for new monitors)
- `backend/app/api/dashboard.py` — Dashboard endpoint (extend for CVE and CF data)
- `backend/app/api/monitors.py` — Monitor API routes
- `backend/app/services/telegram_service.py` — Telegram notification service
- `frontend/src/components/features/dashboard/` — Dashboard UI components (extend for new data)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **monitor_service.py**: Alert pipeline completo (dedup, escalation, auto-resolve, anti-flapping, Telegram) — log detections plugam diretamente via novos alert_types
- **MonitorResult model**: Já tem client_id, monitor_type, target, status, details JSON — extensível para log analysis e CVE results
- **MonitorConfig model**: Per-client config — extensível para log/CVE/Cloudflare settings
- **celery_app.py**: Beat schedule pronto — adicionar tasks para log processing, CVE scan, CF pull, AI summary
- **Alert model + repo + service**: Pipeline completo de alertas pronto para novos tipos
- **StatusIndicator component**: Suporta pending/ok/warn/crit — usável para CVE indicator

### Established Patterns
- **Repository pattern**: Models → Repo → Service → API router (async/await)
- **Monitor pattern**: Celery task → iterate clients → should_check_client() guard → store_result() → create alert if needed
- **Sync DB engine**: Celery workers usam driver psycopg sync (não asyncpg)
- **Dashboard health_status**: Dict com indicadores por tipo — extend com "cve" e "logs"

### Integration Points
- **Dashboard API** (`/api/dashboard/`): Adicionar indicadores CVE (substituir hardcoded "pending") e log anomaly stats
- **Client edit page**: Adicionar seções: países esperados (geo), API key de ingestão, token Cloudflare, config de CVE scan
- **Beat schedule**: Adicionar tasks para log processing periódico, CVE scan semanal, CF data pull, AI summary diário
- **Alert types**: Estender com sqli, xss, brute_force, traversal, ssrf, rate_spike, geo_anomaly, malicious_ua, cve_critical, cve_high

</code_context>

<specifics>
## Specific Ideas

- API push é filosófico: "automação máxima" — setup único no onboarding, depois roda sozinho. Evita gargalo de upload manual com múltiplos clientes.
- Scan ativo de fingerprinting: cobertura máxima, não só passive — requests a paths conhecidos (/wp-admin, /robots.txt, etc).
- Cloudflare mostra TUDO (WAF, DDoS, bots, bandwidth) — ferramenta de segurança precisa visão completa.
- AI summary duplo (on-demand + diário) — on-demand no alerta pra contexto imediato, diário no dashboard pra visão geral.
- Alert fatigue mitigado: INFO entra pra logs (mais granular) mas monitors simples mantêm só HIGH/CRITICAL.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-deep-monitoring*
*Context gathered: 2026-03-23*
