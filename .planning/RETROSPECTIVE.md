# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — MVP

**Shipped:** 2026-03-24
**Phases:** 4 | **Plans:** 23 | **Tasks:** 46

### What Was Built
- Plataforma completa de monitoramento de segurança com auth, dashboard multi-cliente, e gerenciamento de clientes
- Pipeline de monitoramento automatizado: uptime, SSL, domínio, blacklist com alertas inteligentes (dedup, escalação, anti-flapping, Telegram)
- Análise de logs com detecção de 6 tipos de ataque (SQLi, XSS, brute force, traversal, SSRF, malicious UA) + geo anomalias
- CVE scanning via fingerprinting de tecnologias + NVD lookup
- Integração Cloudflare (WAF, DDoS, bots) + resumos AI via OpenRouter
- Relatórios PDF profissionais com 11 seções, AI prefill, e score de segurança 0-100

### What Worked
- Coarse granularity (4 fases para 47 requisitos) manteve o foco e evitou overhead de planejamento
- TDD nos módulos críticos (attack detector, score calculation) pegou bugs cedo
- Lazy imports resolveram problemas de dependências pesadas (matplotlib, weasyprint) sem refactor grande
- Padrão de seed data + visual verification checkpoint em cada fase garantiu integração contínua
- Celery sync DB engine pattern reutilizado consistentemente entre fases 2-4

### What Was Inefficient
- Phase 3 precisou de 9 planos (vs 4-5 nas outras fases) — escopo muito grande para uma fase
- Gap closure plans (04-03, 04-04) foram necessários após UAT — importações lazy e sparkline bucketing deveriam ter sido pegos antes
- ROADMAP.md ficou desatualizado em alguns checkboxes durante execução (Phase 3 mostrava 5/9 quando estava completa)
- Algumas decisões inline nos components (API functions) precisaram ser movidas para módulos shared depois

### Patterns Established
- Lazy import pattern para deps pesados: `_get_plt()` returns tuple, imports dentro de method body
- Celery task pattern: `get_sync_db()`, iterate clients, sync DB operations
- Alert lifecycle: create → dedup check → escalation → auto-resolve → anti-flapping → dispatch
- Frontend conditional rendering: check for null/undefined data before showing blocks (cf_data, ai_summary, security_score)
- Seed data approach: cada fase adiciona seus dados ao seed script existente
- Portuguese copy throughout UI per project convention

### Key Lessons
1. Fases com mais de 6-7 planos deveriam ser divididas — Phase 3 (9 planos) era grande demais
2. UAT deveria rodar ANTES de marcar fase como completa, não depois — evita gap closure plans
3. Import chains em Python com deps pesados precisam ser lazy desde o início
4. Manter ROADMAP.md atualizado durante execução evita confusão no state tracking

### Cost Observations
- Model mix: ~60% sonnet, ~30% opus, ~10% haiku
- Sessions: ~10 sessions across 5 days
- Notable: 23 planos em 5 dias = ~4.6 planos/dia de média

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | ~10 | 4 | First milestone — established all base patterns |

### Cumulative Quality

| Milestone | Tests | Coverage | LOC |
|-----------|-------|----------|-----|
| v1.0 | 44+ | Partial | ~24.9K |

### Top Lessons (Verified Across Milestones)

1. Coarse granularity (4-5 fases/milestone) funciona bem para projeto bootstrapped com 1 dev
2. Lazy imports são essenciais quando FastAPI + Celery compartilham o mesmo codebase
