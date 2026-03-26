# Cyphron — Monitoramento Contínuo de Segurança

## What This Is

Plataforma interna de monitoramento contínuo de segurança para clientes da parceria Henrique (cybersecurity) + Igor (IA + web dev). O Cyphron monitora sites e aplicações web dos clientes 24/7, detecta anomalias e ataques em logs de acesso, escaneia vulnerabilidades CVE, integra dados do Cloudflare, gera resumos AI das ameaças detectadas, e produz relatórios PDF profissionais com score de segurança unificado — transformando serviços de segurança pontuais em receita recorrente mensal (MRR).

## Core Value

Operadores (Henrique e Igor) conseguem monitorar múltiplos clientes em um único dashboard e gerar relatórios profissionais que justificam a cobrança mensal.

## Current State

**Shipped:** v1.0 MVP (2026-03-24)
**Codebase:** ~16.7K LOC Python + ~8.1K LOC TypeScript (~24.9K total)
**Stack:** FastAPI + SQLAlchemy (async) + Celery + React + Vite + shadcn/ui
**Requirements:** 47/47 v1 requirements implementados

## Requirements

### Validated

- ✓ Autenticação para operadores (login, logout, sessão persistente) — v1.0
- ✓ Dashboard interno multi-cliente com cards de status e centro de notificações — v1.0
- ✓ Gerenciamento de clientes (CRUD com domínios e endpoints) — v1.0
- ✓ Monitoramento de uptime com sparkline e alertas de threshold — v1.0
- ✓ Monitoramento de SSL e domínio com alertas de expiração (30/14/7 dias) — v1.0
- ✓ Verificação de blacklists DNSBL (15 providers) — v1.0
- ✓ Alertas automáticos (dashboard + Telegram) com dedup/escalação/anti-flapping — v1.0
- ✓ Ingestão de logs (nginx/Apache/Cloudflare) com detecção de ataques (SQLi, XSS, brute force, traversal, SSRF) — v1.0
- ✓ Fingerprinting de tecnologias e scan de CVEs via NVD — v1.0
- ✓ Integração Cloudflare (WAF, DDoS, bots, bandwidth) — v1.0
- ✓ Resumos AI (OpenRouter) com análise de anomalias — v1.0
- ✓ Relatórios PDF profissionais com 11 seções e AI prefill — v1.0
- ✓ Score de segurança unificado 0-100 (uptime, SSL, CVEs, blacklist, anomalias) — v1.0

### Active

- [ ] Suporte para 1-5 clientes simultâneos no MVP (validação em produção)
- [ ] Deploy em ambiente de produção (Supabase + hosting)
- [ ] Domínio WHOIS brasileiro (.com.br) — testing real em produção

### Out of Scope

- SaaS multi-tenant (cliente com login próprio) — v2, após validar como ferramenta interna
- Site portfólio/vitrine — Igor faz vendas presenciais por enquanto
- Alertas diretos ao cliente — modelo operador-centric: operador filtra falsos positivos
- Relatórios 100% automatizados — semi-auto no MVP, operador cuida do formato final
- App mobile — web dashboard responsivo suficiente para 2 operadores
- SIEM-grade log correlation — AIOps foca em website monitoring
- Compliance mapping (SOC2, ISO) — PMEs brasileiras não exigem

## Context

Shipped v1.0 MVP em 5 dias com 133 commits.
Tech stack: FastAPI, SQLAlchemy async, Celery Beat, React 19, Vite, shadcn/ui v4, Recharts, WeasyPrint, matplotlib.
AI via OpenRouter (migrado de Anthropic SDK direto).
4 fases: Foundation → Simple Monitors → Deep Monitoring → Reports & Score.
Próximo passo: deploy em produção e onboarding dos primeiros clientes.

## Constraints

- **Stack backend**: Python + FastAPI + Celery (estabelecido no v1.0)
- **Frontend**: React + Vite + shadcn/ui (estabelecido no v1.0)
- **Hosting**: Em decisão (Supabase para DB, hosting TBD)
- **Escala MVP**: 1-5 clientes (não precisa otimizar para centenas)
- **Operadores**: 2 usuários (Henrique + Igor)
- **Budget**: Startup bootstrapped, manter custos operacionais baixos

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Ferramenta interna (não SaaS) | Validar conceito com poucos clientes antes de multi-tenancy | ✓ Good — foco correto para MVP |
| Todos os 4 monitoramentos no MVP | Cliente precisa perceber valor completo para justificar MRR | ✓ Good — 47 requisitos entregues |
| Relatórios semi-automáticos | Balanceia automação com qualidade — operador faz curadoria final | ✓ Good — AI prefill + edição manual |
| Dashboard + Telegram para alertas | Simplicidade no MVP | ✓ Good — Telegram implementado |
| Sem site portfólio | Igor faz vendas presenciais | — Pending (reavaliar após primeiros clientes) |
| FastAPI + Celery + React | Stack full-stack Python + moderno JS | ✓ Good — 24.9K LOC em 5 dias |
| OpenRouter para AI | Flexibilidade de modelos, não ficar preso a um provider | ✓ Good — migrado sem problemas |
| Lazy imports (matplotlib, weasyprint) | Evitar carregar deps pesados na inicialização do FastAPI | ✓ Good — resolveu import chain issues |
| Score ponderado com penalidades | Reflete severidade real: CVE crítico = penalidade forte | ✓ Good — fórmula validada |
| Detecções agregadas por (type, source_ip) | Reduz alert noise | ✓ Good — anti-flapping efetivo |

---
*Last updated: 2026-03-25 after v1.0 milestone*
