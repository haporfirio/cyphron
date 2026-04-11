---
status: partial
phase: 14-product-completeness
source: [14-VERIFICATION.md]
started: 2026-04-10T23:15:00.000Z
updated: 2026-04-10T23:15:00.000Z
---

## Current Test

[awaiting human testing]

## Tests

### 1. Smoke test /admin/relatorios
expected: Pagina carrega lista de reports (ou empty state) sem 500; criar um report novo via CreateReportDialog funciona; download de PDF retorna arquivo valido.
context: Durante smoke test 14-04, console mostrou `:5173/api/reports/:1 Failed to load resource: 500` paralelo ao erro do Stripe. Inspecao de codigo (ReportRepository.list_reports ja usa joinedload) sugere erro transiente, mas precisa re-teste.
result: [pending]

### 2. Login cliente pos-pagamento Stripe + acesso /dashboard
expected: Cliente logado (via Supabase Auth) apos pagamento consegue acessar /dashboard sem ser redirecionado para /subscription-inactive; subscription mostra status active; pode navegar /dashboard/vulnerabilidades e /dashboard/resumos-ai.
context: Step pulado durante smoke test 14-04 — critical path subscription+webhook ja foi validado via check_subs.py (status=active, stripe_sub=sub_1TKqIV2NGen5Ua6OLiCDjXb3). Mecanica de login cliente e da Fase 9.
result: [pending]

### 3. Trigger manual Monthly Advisor end-to-end
expected: Admin clica "Disparar Advisor" em AdminClients, Celery worker processa (verifica logs), AiSummary row criada com summary_type='monthly_advisor', cliente ve advisor content em /dashboard/resumos-ai (nao empty state).
context: 14-02 validou pipeline via unit/integration tests com Gemini mockado. Precisa de teste real com Gemini API + Celery worker + DB write.
result: [pending]

### 4. Pagina /dashboard/vulnerabilidades com dados reais
expected: Cliente autenticado ve lista de CVEs agrupada por tecnologia, com filtros funcionais, severity ordering correto, NVD links abrem, remediation template aparece inline.
context: 14-01 build OK e tests OK mas inspecao visual nao foi feita. Precisa cliente com CveFindings reais populados no banco.
result: [pending]

### 5. Migration 018 em ambiente limpo (docker/CI)
expected: Docker compose fresh build + alembic upgrade head com STRIPE_PRICE_ID_COMPLETO injetada via env popula plans.stripe_price_id corretamente.
context: Migration usa os.getenv() puro (nao carrega .env via pydantic). No dev local precisou passar env var inline no comando. Deploy precisa injetar antes do upgrade ou migration vira no-op.
result: [pending]

## Summary

total: 5
passed: 0
issues: 0
pending: 5
skipped: 0
blocked: 0

## Gaps

- [follow-up] No "Novo cliente" button on /admin/clientes page — must add client via backend or seed. Origin: Phase 14-04 smoke test attempted to create new client for clean test, had to reuse existing pending client. severity: minor
- [investigate] /api/reports/ 500 seen during 14-04 smoke test — possible 14-03 regression OR transient env issue. severity: medium until retested via Test 1 above.
- [deploy-ready] CI/CD must inject STRIPE_PRICE_ID_COMPLETO before `alembic upgrade head` (verified via Test 5 above). severity: blocker for production deploy
