# Requirements — Milestone v3.0 Production Deploy

**Defined:** 2026-04-15
**Goal:** Colocar o Cyphron em producao no dominio cyphronsec.com com infra serverless/managed, observabilidade, e Stripe pronto para ativacao pos-CNPJ.

## Domain & DNS

- [ ] **DNS-01**: Dominio cyphronsec.com registrado e apontando para Cloudflare DNS
- [ ] **DNS-02**: SSL certificado provisionado automaticamente via Cloudflare
- [ ] **DNS-03**: WAF basico ativo via Cloudflare free tier (protecao DDoS + bot management)

## Backend Deploy

- [ ] **BACK-01**: Dockerfile de producao para FastAPI backend com healthcheck
- [ ] **BACK-02**: Backend deployado no Fly.io com env vars de producao
- [ ] **BACK-03**: Celery worker deployado como processo separado no Fly.io
- [ ] **BACK-04**: Celery beat deployado como processo separado no Fly.io
- [ ] **BACK-05**: Supabase production project configurado (separado de dev)
- [ ] **BACK-06**: Upstash Redis configurado como broker do Celery
- [ ] **BACK-07**: Alembic migrations rodam no deploy (com STRIPE_PRICE_ID_COMPLETO injetado)

## Frontend Deploy

- [ ] **FRONT-01**: Frontend deployado na Vercel via git push
- [ ] **FRONT-02**: Dominio cyphronsec.com conectado a Vercel
- [ ] **FRONT-03**: Environment variables de producao configuradas (API URL, Supabase keys)

## CI/CD

- [ ] **CICD-01**: GitHub Actions workflow: lint + type-check no PR
- [ ] **CICD-02**: Deploy automatico do frontend na Vercel via push to main
- [ ] **CICD-03**: Deploy automatico do backend no Fly.io via push to main

## Observability

- [x] **OBS-01**: Sentry configurado para erros de backend (FastAPI)
- [x] **OBS-02**: Sentry configurado para erros de frontend (React)
- [ ] **OBS-03**: Better Stack uptime check no endpoint /health do backend
- [ ] **OBS-04**: Better Stack uptime check na landing page frontend

## Production Hardening

- [x] **HARD-01**: Rate limiting de producao: login 5 tentativas / 15min
- [ ] **HARD-02**: CORS configurado para aceitar apenas cyphronsec.com
- [ ] **HARD-03**: Variaveis sensiveis em secrets (nao .env commitado)
- [ ] **HARD-04**: Stripe live mode keys configuradas (ativaveis pos-CNPJ)

## Validation

- [ ] **VAL-01**: Smoke test E2E: landing page carrega, formulario de contato funciona
- [ ] **VAL-02**: Smoke test E2E: login de operador funciona em producao
- [ ] **VAL-03**: Smoke test E2E: monitores executam e geram alertas
- [ ] **VAL-04**: Smoke test E2E: login de cliente funciona (Supabase Auth)

## Documentation

- [ ] **DOC-01**: Runbook de operacao (como reiniciar, ver logs, rollback)
- [ ] **DOC-02**: Guia de env vars (quais existem, onde ficam, como rotacionar)

---

## Traceability

| REQ-ID | Phase | Status |
|--------|-------|--------|
| DNS-01 | Phase 16 | Pending |
| DNS-02 | Phase 16 | Pending |
| DNS-03 | Phase 16 | Pending |
| BACK-01 | Phase 16 | Pending |
| BACK-02 | Phase 16 | Pending |
| BACK-03 | Phase 16 | Pending |
| BACK-04 | Phase 16 | Pending |
| BACK-05 | Phase 16 | Pending |
| BACK-06 | Phase 16 | Pending |
| BACK-07 | Phase 17 | Pending |
| FRONT-01 | Phase 17 | Pending |
| FRONT-02 | Phase 17 | Pending |
| FRONT-03 | Phase 17 | Pending |
| CICD-01 | Phase 17 | Pending |
| CICD-02 | Phase 17 | Pending |
| CICD-03 | Phase 17 | Pending |
| OBS-01 | Phase 18 | Complete |
| OBS-02 | Phase 18 | Complete |
| OBS-03 | Phase 18 | Pending |
| OBS-04 | Phase 18 | Pending |
| HARD-01 | Phase 18 | Complete |
| HARD-02 | Phase 18 | Pending |
| HARD-03 | Phase 18 | Pending |
| HARD-04 | Phase 18 | Pending |
| VAL-01 | Phase 19 | Pending |
| VAL-02 | Phase 19 | Pending |
| VAL-03 | Phase 19 | Pending |
| VAL-04 | Phase 19 | Pending |
| DOC-01 | Phase 19 | Pending |
| DOC-02 | Phase 19 | Pending |

## Future Requirements

- Cloudflare Access (CF Access) para proteger rotas /admin — apos deploy estabilizar
- Status page publica via Better Stack
- Staging environment separado (fly.io staging + vercel preview)

## Out of Scope

- Stripe PIX automatico — depende de CNPJ verificado pela Stripe (5-10 dias uteis)
- Multi-region deploy — desnecessario para 1-5 clientes iniciais
- Kubernetes/ECS — complexidade desnecessaria, Fly.io suficiente
- Monitoramento do Cyphron pelo Cyphron — conflito de interesse operacional
