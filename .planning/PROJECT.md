# Cyphron — Monitoramento Continuo de Seguranca

## What This Is

Servico de monitoramento continuo de seguranca web, operado por Henrique (especialista em ciberseguranca), que monitora sites e aplicacoes de clientes PMEs brasileiros 24/7 — detectando anomalias, vulnerabilidades e ataques — e entrega alertas com recomendacao clara, relatorios PDF mensais com score de seguranca unificado, e documentacao que serve como evidencia de conformidade LGPD. O painel e restrito ao operador; clientes recebem relatorios e alertas por canais seguros.

## Core Value

Operador (Henrique) monitora multiplos clientes em um unico dashboard seguro e gera relatorios profissionais que demonstram diligencia tecnica perante a LGPD, justificando a cobranca mensal.

## Current Milestone: v3.0 SaaS Self-Service

**Goal:** Transformar o Cyphron de ferramenta interna (operador ve tudo) para plataforma SaaS multi-tenant onde cada empresa acessa seu proprio dashboard com analises de IA e sugestoes de remediacao, sem intermediario tecnico.

**Target features:**
- Multi-tenancy com isolamento de dados (cada empresa ve so os proprios dados)
- Cadastro self-service (signup, escolha de plano, onboarding automatizado)
- Dashboard do cliente com resumos AI "mastigados" e sugestoes de remediacao
- Sistema de planos/billing (basico self-service / enterprise com onboarding)
- Painel admin para Henrique (metricas da plataforma, gestao de planos, SEM acesso a dados de seguranca dos clientes)
- Site marketing + app no mesmo dominio (cyphron.com.br → /login → /dashboard)
- UX simples focada em PMEs sem time tecnico

## Requirements

### Validated

- ✓ Autenticacao para operadores (login, logout, sessao persistente) — v1.0
- ✓ Dashboard interno multi-cliente com cards de status e centro de notificacoes — v1.0
- ✓ Gerenciamento de clientes (CRUD com dominios e endpoints) — v1.0
- ✓ Monitoramento de uptime com sparkline e alertas de threshold — v1.0
- ✓ Monitoramento de SSL e dominio com alertas de expiracao (30/14/7 dias) — v1.0
- ✓ Verificacao de blacklists DNSBL (15 providers) — v1.0
- ✓ Alertas automaticos (dashboard + Telegram) com dedup/escalacao/anti-flapping — v1.0
- ✓ Ingestao de logs (nginx/Apache/Cloudflare) com deteccao de ataques (SQLi, XSS, brute force, traversal, SSRF) — v1.0
- ✓ Fingerprinting de tecnologias e scan de CVEs via NVD — v1.0
- ✓ Integracao Cloudflare (WAF, DDoS, bots, bandwidth) — v1.0
- ✓ Resumos AI (OpenRouter) com analise de anomalias — v1.0
- ✓ Relatorios PDF profissionais com 11 secoes e AI prefill — v1.0
- ✓ Score de seguranca unificado 0-100 (uptime, SSL, CVEs, blacklist, anomalias) — v1.0
- ✓ PDF com marca Cyphron (logo rhino), secao LGPD (Art. 46/48/37/50), grafico de tendencia do score — Phase 7
- ✓ Envio de relatorio por email com template HTML profissional e PDF anexado — Phase 7
- ✓ Geracao automatica mensal de relatorios via Celery Beat (1o dia do mes, 08:00 UTC) — Phase 7

- ✓ Multi-tenancy com isolamento RLS em 16 tabelas + ClientUser bridge model — Phase 9
- ✓ Autenticacao dual separada: operador (cookie) vs cliente (Supabase JWT) — Phase 9
- ✓ Signup self-service de cliente com criacao atomica Client+ClientUser — Phase 9
- ✓ Frontend de auth do cliente (login/signup/reset) com Supabase Auth — Phase 9
- ✓ Celery tenant hardening com assert client_id em todos monitors — Phase 9

### Active

See: .planning/REQUIREMENTS.md (v2.0 requirements with REQ-IDs)

### Out of Scope

- White-label para consultores — Fase futura do negocio
- Site institucional — codebase separada, nao faz parte deste milestone
- Tiers de preco (basico/business/enterprise) — apos 3-5 clientes ativos
- App mobile — web dashboard responsivo suficiente para operador solo
- SIEM-grade log correlation — foco em website monitoring para PMEs
- Expansao mercado americano — Fase 3 do negocio, apos estabilizar receita Brasil

## Context

**Shipped:** v1.0 MVP em 5 dias (2026-03-19 a 2026-03-24), 133 commits, ~24.9K LOC
**Stack:** FastAPI + SQLAlchemy async + Celery Beat + React 19 + Vite + shadcn/ui
**AI:** OpenRouter (migrado de Anthropic SDK)
**Modelo de negocio:** Servico direto — R$ 3.000-4.500 setup + R$ 600/mes por cliente
**LGPD:** Principal argumento de venda — relatorio mensal como evidencia de medidas tecnicas (Art. 46, 50)
**Seguranca:** Codigo atual foi vibecoded, hardening obrigatorio antes de dados reais
**Acesso:** Cloudflare Tunnel + Access planejado (zero-trust, sem portas expostas)
**Banco:** Migracao para Supabase decidida (banco gerenciado)
**Operador unico:** Henrique opera sozinho; parcerias sao canais complementares, nao base do negocio

## Constraints

- **Stack backend**: Python + FastAPI + Celery (estabelecido no v1.0)
- **Frontend**: React + Vite + shadcn/ui (estabelecido no v1.0)
- **Banco**: Supabase (decisao do Henrique — banco gerenciado)
- **Hosting**: VPS Hetzner + Cloudflare Tunnel
- **Escala**: 1-5 clientes diretos (Fase 1 do negocio)
- **Operador**: Henrique solo (nao mais parceria como premissa)
- **Budget**: Bootstrap, custos operacionais baixos
- **Seguranca**: Hardening obrigatorio antes de qualquer dado real de cliente
- **LGPD**: Relatorio deve servir como evidencia documental de medidas tecnicas

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Ferramenta interna (nao SaaS) | Validar conceito com poucos clientes antes de multi-tenancy | ✓ Good — foco correto para MVP, agora evoluindo para SaaS |
| SaaS self-service multi-tenant | Professor Rafael Santos (FIAP) validou; elimina risco juridico de acessar dados de terceiros, escala melhor, PMEs preferem autonomia | — Pending |
| UX simples para PMEs | Rafael recomendou; diferencial e IA mastigada sem time tecnico | — Pending |
| Site + app mesmo dominio | Padrao SaaS: marketing → signup → dashboard no mesmo dominio | — Pending |
| Todos os 4 monitoramentos no MVP | Cliente precisa perceber valor completo para justificar MRR | ✓ Good — 47 requisitos entregues |
| Relatorios semi-automaticos | Balanceia automacao com qualidade — operador faz curadoria final | ✓ Good — AI prefill + edicao manual |
| Dashboard + Telegram para alertas | Simplicidade no MVP | ✓ Good — Telegram implementado |
| FastAPI + Celery + React | Stack full-stack Python + moderno JS | ✓ Good — 24.9K LOC em 5 dias |
| OpenRouter para AI | Flexibilidade de modelos, nao ficar preso a um provider | ✓ Good — migrado sem problemas |
| Supabase para banco | Banco gerenciado, backups automaticos, sem manter Postgres | — Pending |
| Cloudflare Tunnel + Access | Zero-trust, painel invisivel na internet | — Pending |
| VPS Hetzner para deploy | Custo-beneficio, Europa (GDPR-friendly) | — Pending |
| Negocio independente | Cyphron nao depende de nenhum parceiro para operar | ✓ Good — decisao estrategica |
| LGPD como diferencial | Relatorio mensal como evidencia de conformidade | ✓ Good — secao LGPD com Art. 46/48/37/50 implementada |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-06 after Phase 9 (multi-tenant-foundation) completion*
