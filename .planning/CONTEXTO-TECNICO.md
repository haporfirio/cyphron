# Cyphron — Contexto Técnico

> Documento de referência para desenvolvimento. Descreve o estado real do código, a stack, e o que precisa ser feito.
> Última atualização: 2026-03-25

---

## Stack atual (real)

| Camada | Tecnologia | Observação |
|--------|-----------|------------|
| **Frontend** | React 19 + TypeScript + Vite 8 | SPA, NÃO é Next.js |
| **UI** | TailwindCSS 4 + shadcn/ui + Radix UI | Tema escuro, Geist font |
| **State** | Zustand + TanStack React Query | Zustand para estado local, React Query para cache de API |
| **Backend** | Python + FastAPI + Uvicorn | API REST assíncrona |
| **ORM** | SQLAlchemy 2.0 (async) + Alembic | Migrations versionadas |
| **Task queue** | Celery 5.5 + Redis 7 | Worker + Beat (scheduler) |
| **Banco de dados** | PostgreSQL 16 | Local via Docker (migração para Supabase planejada) |
| **Cache/Broker** | Redis 7 Alpine | Broker do Celery + cache de dedup |
| **PDF** | WeasyPrint + Matplotlib | Geração de relatórios e gráficos |
| **IA** | OpenAI SDK (via OpenRouter) | Resumos e análise de alertas |
| **Containerização** | Docker Compose | Postgres + Redis + Celery Worker + Celery Beat |
| **Versionamento** | Git | Branch: master |

### Dependências externas (APIs)

| API | Uso | Chave necessária |
|-----|-----|-----------------|
| NVD (NIST) | Consulta de CVEs | NVD_API_KEY (opcional, rate limit sem) |
| Cloudflare | WAF, DDoS, bot, bandwidth | Token + Zone ID por cliente |
| OpenRouter | Resumos IA (LLM) | OPENROUTER_API_KEY |
| GeoIP (MaxMind) | Geolocalização de IPs em logs | Arquivo GeoLite2-Country.mmdb local |
| DNSBL (15 provedores) | Verificação de blacklist de IP | Nenhuma (DNS público) |
| WHOIS | Expiração de domínio | Nenhuma |
| SMTP | Envio de email de alertas | Configuração SMTP |

## Estrutura do projeto

```
cyphron/
├── docker-compose.yml          # Postgres + Redis + Celery
├── backend/
│   ├── app/
│   │   ├── api/                # Endpoints FastAPI
│   │   │   ├── auth.py         # Login, logout, sessão
│   │   │   ├── clients.py      # CRUD de clientes
│   │   │   ├── dashboard.py    # Dados consolidados do dashboard
│   │   │   ├── alerts.py       # CRUD + filtros de alertas
│   │   │   ├── reports.py      # CRUD + PDF export de relatórios
│   │   │   ├── scores.py       # Security score
│   │   │   ├── monitors.py     # Triggers manuais (CVE scan, etc.)
│   │   │   ├── log_ingest.py   # Ingestão de logs (API key auth)
│   │   │   ├── settings.py     # Config do operador (Telegram, etc.)
│   │   │   └── deps.py         # Dependências compartilhadas
│   │   ├── models/             # SQLAlchemy models (18 tabelas)
│   │   │   ├── user.py, session.py, client.py
│   │   │   ├── alert.py, monitor_result.py, monitor_config.py
│   │   │   ├── access_log.py, log_detection.py
│   │   │   ├── technology.py, cve_finding.py
│   │   │   ├── cloudflare_snapshot.py, ai_summary.py
│   │   │   ├── report.py, security_score.py
│   │   │   └── operator_settings.py
│   │   ├── monitors/           # Tarefas Celery de monitoramento
│   │   │   ├── uptime.py       # Check HTTP a cada 3 min
│   │   │   ├── ssl_monitor.py  # Check SSL diário 03:00 UTC
│   │   │   ├── domain_monitor.py # Check WHOIS diário 03:30 UTC
│   │   │   ├── blacklist.py    # Check DNSBL horário
│   │   │   ├── cve_scanner.py  # Scan semanal (Mon 04:00 UTC)
│   │   │   ├── log_analyzer.py # Detecção a cada 5 min
│   │   │   ├── cloudflare_monitor.py # Pull horário
│   │   │   ├── ai_summary.py   # Resumo diário 06:00 UTC
│   │   │   ├── score_calculator.py # Score diário 06:30 UTC
│   │   │   └── maintenance.py  # Purge de logs e monitor results
│   │   ├── services/           # Lógica de negócio
│   │   │   ├── alert_service.py, auth_service.py, client_service.py
│   │   │   ├── monitor_service.py, cve_service.py
│   │   │   ├── ai_summary_service.py, score_service.py
│   │   │   ├── report_service.py, report_data_service.py
│   │   │   ├── pdf_service.py, chart_service.py
│   │   │   ├── attack_detector.py, log_parser.py
│   │   │   ├── fingerprint_service.py, geoip_service.py
│   │   │   ├── cloudflare_service.py, telegram_service.py
│   │   │   └── ...
│   │   ├── repositories/       # Camada de acesso ao banco
│   │   └── celery_app.py       # Config Celery + Beat schedule
│   └── alembic/                # Migrations
├── frontend/
│   ├── src/
│   │   ├── pages/              # 9 páginas
│   │   │   ├── DashboardPage, AlertsPage, AlertDetailPage
│   │   │   ├── ClientsPage, ReportsPage, SettingsPage
│   │   │   └── LoginPage, ForgotPasswordPage, ResetPasswordPage
│   │   ├── components/
│   │   │   ├── features/       # Componentes por domínio
│   │   │   │   ├── dashboard/  # ClientRow, StatusIndicator, SecurityScoreCard, etc.
│   │   │   │   ├── alerts/     # AlertList, AlertTypeFilter, AlertTimeline, etc.
│   │   │   │   ├── clients/    # ClientList, ApiKeySection, CveScanConfigSection, etc.
│   │   │   │   ├── reports/    # ReportList, ReportEditor, SectionEditor, PreviewDialog
│   │   │   │   └── settings/   # TelegramSettings
│   │   │   ├── layout/         # Navbar
│   │   │   └── ui/             # shadcn/ui primitivos
│   │   ├── api/                # Clientes HTTP (fetch wrappers)
│   │   ├── types/              # TypeScript interfaces
│   │   └── styles/             # globals.css (Tailwind)
│   └── package.json
└── .planning/                  # Docs de planejamento (GSD)
```

## Módulos funcionando (v1.0 completo)

| Módulo | Backend | Frontend | Celery Task | Status |
|--------|---------|----------|-------------|--------|
| Autenticação | auth.py | LoginPage, ForgotPassword | — | Funcional |
| Gestão de clientes | clients.py | ClientsPage | — | Funcional |
| Dashboard multi-cliente | dashboard.py | DashboardPage | — | Funcional |
| Uptime monitoring | uptime.py | UptimeSparkline, MonitorMetric | A cada 3 min | Funcional |
| SSL monitoring | ssl_monitor.py | MonitorMetric | Diário 03:00 | Funcional |
| Domain monitoring | domain_monitor.py | MonitorMetric | Diário 03:30 | Funcional |
| Blacklist (DNSBL) | blacklist.py | MonitorMetric | Horário | Funcional |
| CVE scanning | cve_scanner.py | CveMonitorBlock | Semanal | Funcional |
| Log analysis | log_analyzer.py | LogAnalysisBlock | A cada 5 min | Funcional |
| Cloudflare integration | cloudflare_monitor.py | CloudflareSection | Horário | Funcional |
| AI summaries | ai_summary.py | AiSummaryCard | Diário 06:00 | Funcional |
| Security score | score_calculator.py | SecurityScoreCard | Diário 06:30 | Funcional |
| Relatórios PDF | reports.py + pdf_service.py | ReportsPage | — | Funcional |
| Alertas | alert_service.py | AlertsPage, AlertDetailPage | — | Funcional |
| Telegram alerts | telegram_service.py | TelegramSettings | — | Funcional |

## O que NÃO existe ainda

| Item | Por que é necessário | Prioridade |
|------|---------------------|------------|
| Hardening de segurança | Código foi vibecoded, precisa auditoria antes de dados reais | Crítica |
| Cloudflare Tunnel + Access | Painel não pode ficar exposto publicamente | Crítica |
| Migração Supabase | Decisão do Henrique — banco gerenciado | Alta |
| Relatório PDF polido | Template atual é funcional mas não profissional | Alta |
| Fluxo de onboarding | Processo estruturado para adicionar novo cliente | Alta |
| Envio automático de relatório | Relatório gerado mas não enviado automaticamente | Média |
| Notificação por email ao cliente | Alertas existem no dashboard mas não chegam no cliente | Média |
| Site institucional | Necessário para captura de clientes (SEO, ads) | Média (separado) |
| Multi-tenant / RLS | Necessário só na Fase 2 (plataforma) | Futura |
| White-label | Necessário só na Fase 2 | Futura |
| Testes automatizados | Existem stubs, faltam testes reais | Média |

## Banco de dados (18 tabelas)

```
User              → Operadores (login)
Session           → Sessões JWT
Client            → Clientes monitorados
MonitorConfig     → Config por cliente (intervalos, países, etc.)
MonitorResult     → Resultados de cada check (uptime, SSL, domain, blacklist)
Alert             → Alertas gerados (severity, status, tipo)
AccessLog         → Logs de acesso ingeridos
LogDetection      → Detecções em logs (SQLi, XSS, brute force, etc.)
Technology        → Tecnologias detectadas por cliente (WordPress, nginx, etc.)
CveFinding        → CVEs encontrados por cliente (CVSS, severity, link)
CloudflareSnapshot→ Snapshots horários de dados Cloudflare
AiSummary         → Resumos gerados por IA (diário + on-demand)
SecurityScore     → Score diário (0-100) com breakdown por categoria
Report            → Relatórios criados (draft/published)
ReportSection     → Seções dos relatórios (editáveis)
OperatorSettings  → Config do operador (Telegram token, etc.)
```

## Celery Beat Schedule (completo)

| Task | Frequência | Função |
|------|-----------|--------|
| check_all_endpoints | 3 min | Uptime HTTP check |
| check_all_ips | 1 hora | DNSBL blacklist |
| check_all_certificates | Diário 03:00 UTC | SSL expiry |
| check_all_domains | Diário 03:30 UTC | Domain WHOIS |
| check_rate_spikes | 5 min | Volume de requisições |
| check_brute_force | 5 min | Tentativas de auth |
| scan_all_cves | Semanal Mon 04:00 UTC | CVE via NVD |
| pull_all_cloudflare_data | 1 hora | Cloudflare API |
| generate_daily_summaries | Diário 06:00 UTC | Resumo IA |
| calculate_all_scores | Diário 06:30 UTC | Security score |
| purge_old_logs | Diário 03:00 UTC | Retenção 90 dias |
| purge_old_monitor_results | Diário 02:00 UTC | Retenção de results |

## Próximo milestone: "Cyphron Client-Ready"

Objetivo: preparar o Cyphron para operar com o primeiro cliente real, com segurança e profissionalismo.

### Fases sugeridas (ordem de prioridade)

**Fase 1 — Hardening de segurança**
- Auditoria de todos os endpoints (inputs, auth, autorização)
- Revisão do fluxo JWT (expiração, refresh, revogação)
- Headers HTTP de segurança (CSP, HSTS, X-Frame-Options)
- Rate limiting em endpoints sensíveis
- Verificar que secrets não estão hardcoded
- Isolamento de dados entre clientes (queries, Redis namespacing)
- Logs de auditoria para ações sensíveis

**Fase 2 — Infraestrutura de acesso**
- Setup Cloudflare Tunnel para o backend
- Setup Cloudflare Access para autenticação zero-trust
- Configuração de deploy em VPS (Hetzner)
- Migração do banco para Supabase

**Fase 3 — Relatório profissional**
- Redesign do template PDF (visual profissional, marca Cyphron)
- Seção de conformidade LGPD no relatório (mapeamento de artigos atendidos)
- Envio automático por email após geração

**Fase 4 — Operação com cliente**
- Fluxo de onboarding estruturado (checklist de configuração)
- Notificação de alertas ao cliente (email com recomendação em linguagem clara)
- Teste end-to-end com dados reais do primeiro cliente

### O que fica para DEPOIS deste milestone

- Site institucional (codebase separada)
- Multi-tenant / RLS (Fase 2 do negócio — plataforma)
- White-label
- Portal read-only do cliente
- Tiers de preço

---

*Este documento reflete o estado real do código em 2026-03-25 e complementa o CONCEITO.md (visão e modelo de negócio).*
