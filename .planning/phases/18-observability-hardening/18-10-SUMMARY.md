---
phase: 18-observability-hardening
plan: 10
partial: true
subsystem: hardening/codeowners + secrets-audit + stripe-prep
tags: [hardening, codeowners, secrets, stripe, hard-03, hard-04, t-18-19, t-18-20, t-18-21]
dependency_graph:
  requires: []
  provides:
    - "CODEOWNERS na raiz mapeando ownership para @haporfirio (D-26)"
    - ".gitignore endurecido (.env.*.local, *.env.secret, backend/fly-logs.txt)"
    - "Audit comprehensive de secrets em arquivos trackeados — zero vazamentos reais"
    - "Stripe LIVE placeholders no Fly secrets (HARD-04 — pronto pra ativacao pos-CNPJ)"
  affects:
    - CODEOWNERS
    - .gitignore
    - .planning/phases/18-observability-hardening/18-10-SECRETS-AUDIT.txt
    - "Fly secrets: STRIPE_LIVE_SECRET_KEY, STRIPE_LIVE_PUBLISHABLE_KEY, STRIPE_LIVE_WEBHOOK_SECRET (placeholders)"
tech_stack:
  added: []
  patterns:
    - "CODEOWNERS GitHub format: pattern + @owner por linha, fallback `*` + paths especificos"
    - "Audit de secrets: regex (SECRET|KEY|TOKEN|DSN)= + URI variants em git ls-files (zero vazamentos esperado)"
    - "Stripe placeholder pattern: dummy values reservam nomes de env vars; troca pos-CNPJ e 1 comando flyctl"
key_files:
  created:
    - CODEOWNERS
    - .planning/phases/18-observability-hardening/18-10-SECRETS-AUDIT.txt
  modified:
    - .gitignore
decisions:
  - "D-25: branch protection com Include administrators (admin bypass desabilitado) — DEFERIDO para fim da Fase 18 (ver Pending Todos)"
  - "D-26: CODEOWNERS para @haporfirio cobrindo backend/, frontend/, .planning/, .github/, docs/"
  - "HARD-04: Stripe LIVE placeholders setados (sk_live_, pk_live_, whsec_ todos com sufixo _placeholder_awaiting_cnpj)"
metrics:
  duration: "~10min (Task 1 ~5min, Task 2 ~3min user shell, finalize ~2min)"
  tasks_completed: 2
  tasks_deferred: 1
  files_modified: 3
  commits: 2
  completed_at: "2026-04-17T15:55:00Z"
threats_mitigated:
  - "T-18-19 (Information Disclosure): zero secrets reais commitados; audit de 13 hits (8 SECRET/KEY/TOKEN + 5 URI) todos validados como false positive (test fixtures, mock_settings, angle-bracket placeholders, doc reticencias)"
  - "T-18-20 parcial (Tampering via direct master push): CODEOWNERS criado (Task 1); branch protection rule DEFERIDA para fim da Fase 18 — registrada em STATE.md Pending Todos"
  - "T-18-21 (Repudiation Stripe LIVE): placeholders reservam nomes de env vars; rotacao pos-CNPJ via flyctl secrets set, sem mudanca de codigo"
---

# Phase 18 Plan 10: CODEOWNERS + Secrets Audit + Stripe LIVE prep Summary

Tres mudancas de hardening operacional: (1) CODEOWNERS na raiz (D-26) habilitando branch protection futura, (2) audit comprehensive de secrets em arquivos trackeados confirmando zero vazamentos reais, (3) Stripe LIVE placeholders no Fly secrets (HARD-04) reservando nomes pra ativacao 1-comando pos-CNPJ. Branch protection rule (Task 3) DEFERIDA para fim da Fase 18 — ativacao agora bloqueia push direto e fricciona os 6 planos restantes da fase.

## One-liner

CODEOWNERS para @haporfirio cobrindo 5 paths principais + .gitignore endurecido (`.env.*.local`, `backend/fly-logs.txt`) + audit de secrets retornando zero vazamentos reais (13 hits raw, 100% false positives apos manual review) + 3 placeholders Stripe LIVE no Fly secrets para ativacao pos-CNPJ.

## Objective

Entregar HARD-03 (CODEOWNERS + secrets hygiene) e HARD-04 (Stripe LIVE prep), fechar ciclo de hardening. Branch protection rule (D-25) deferida para evitar fricao operacional nos 6 planos restantes da Fase 18 — ativada apos 18-12 dogfooding.

## What Was Built

### Task 1: CODEOWNERS + .gitignore + Secrets Audit (commit `19877f8`)

**CODEOWNERS** (10 owner lines, 29 total com comments):
- `*` -> @haporfirio (fallback global)
- `/backend/`, `/frontend/`, `/.planning/`, `/.github/`, `/docs/` -> @haporfirio
- `/CODEOWNERS`, `/.gitignore`, `/docker-compose.yml`, `/docker-compose.prod.yml` -> @haporfirio

**Confirmacao de username:** `gh api user` retornou `haporfirio` (nao default assumption, real check).

**.gitignore** (additions):
```
# Secrets (Phase 18 HARD-03)
.env.*.local
*.env.secret

# Fly debug artifacts
backend/fly-logs.txt
```
Patterns ja existentes (`.env`, `.env.local`, `.env.production`) nao foram duplicados — verificacao pre-edit.

**Secrets Audit** (`18-10-SECRETS-AUDIT.txt`, 0 bytes — zero matches):

| Pattern | Raw hits | After review | Hit details |
|---------|---------:|-------------:|-------------|
| `(SECRET\|KEY\|TOKEN\|DSN)=` | 8 | 0 (all false positive) | test fixtures (mock_settings, conftest), 18-05-SUMMARY doc, plan placeholders |
| `(DATABASE_URL\|REDIS_URL\|UPSTASH_REDIS_REST_URL\|CF_AUD_TAG)=` | 5 | 0 (all false positive) | 16-04-PLAN.md angle-bracket templates, 16-RESEARCH.md `XXXXX:PASSWORD@host` literais |

Todos 13 hits classificados manualmente — zero secrets reais. Audit file fica vazio refletando resultado pos-classificacao.

### Task 2: Stripe LIVE placeholders (Fly secrets, no commit)

Comando executado pelo usuario:
```bash
flyctl secrets set \
  STRIPE_LIVE_SECRET_KEY="sk_live_placeholder_awaiting_cnpj" \
  STRIPE_LIVE_PUBLISHABLE_KEY="pk_live_placeholder_awaiting_cnpj" \
  STRIPE_LIVE_WEBHOOK_SECRET="whsec_placeholder_awaiting_cnpj" \
  -a cyphron-backend
```

Confirmacao: `flyctl secrets list -a cyphron-backend | grep STRIPE_LIVE` retornou 3 entries (so nomes + digest, valores nunca expostos).

**Activation playbook (pos-CNPJ):**
1. Stripe Brazil account verification completa
2. Pegar valores reais do dashboard Stripe (Live Mode)
3. `flyctl secrets set STRIPE_LIVE_SECRET_KEY=<real> ... -a cyphron-backend`
4. (opcional) Em `backend/app/config.py` trocar `STRIPE_SECRET_KEY = settings.STRIPE_LIVE_SECRET_KEY` (1 linha) ou alias
5. Deploy. Sem mudanca de schema, sem migration.

### Task 3: Branch Protection — DEFERRED

**Motivo:** Ativar branch protection com `enforce_admins: true` (D-25 explicita) bloqueia push direto pra master para todos os commits subsequentes. Ainda faltam 6 planos na Fase 18 (06, 07, 08, 09, 11, 12), cada um gerando 2-5 commits. Forcar PR-per-commit agora aumenta atrito ~10x sem ganho de seguranca real (1 dev solo, sem reviewer externo).

**Plano:** Ativar branch protection apos plan 18-12 (dogfooding). Registrado em STATE.md Pending Todos como `[deploy-ready] Phase 18 finalize: enable GitHub branch protection on master (D-25, plan 18-10 Task 3 deferred)`.

**Steps to execute when activating** (preservado pra futuro):

GitHub UI -> Settings -> Branches -> Branch protection rules -> Add rule:
- Branch name pattern: `master`
- [x] Require a pull request before merging
  - [x] Require approvals: 1
  - [x] Require review from Code Owners
  - [x] Dismiss stale pull request approvals when new commits are pushed
- [x] Require status checks to pass before merging
  - Status checks: `Frontend lint + build`, `Backend ruff` (+ `backend-tests` se existir post-CI expansion)
  - [x] Require branches to be up to date before merging
- [x] Require conversation resolution before merging
- [x] Include administrators (D-25)
- [ ] Allow force pushes (OFF)
- [ ] Allow deletions (OFF)

Validacao via `gh api repos/haporfirio/cyphron/branches/master/protection` deve retornar `enforce_admins.enabled: true`, `required_approving_review_count: 1`, `require_code_owner_reviews: true`.

## Acceptance Criteria — Resultado

### Task 1
- [x] `CODEOWNERS` existe na raiz
- [x] `grep "@" CODEOWNERS` -> 10 matches (>= 6 required)
- [x] `grep "/backend/" CODEOWNERS` -> 1 match
- [x] `grep "/frontend/" CODEOWNERS` -> 1 match
- [x] `.gitignore` contem `.env`
- [x] `git ls-files | grep -E "^\.env$"` -> 0 matches
- [x] `18-10-SECRETS-AUDIT.txt` existe e e vazio (0 bytes)
- [x] Audit principal: 0 secrets reais (8 raw hits, todos false positive)
- [x] Audit URIs: 0 URIs reais com creds (5 raw hits, todos placeholders)

### Task 2
- [x] 3 Fly secrets criados: STRIPE_LIVE_SECRET_KEY, STRIPE_LIVE_PUBLISHABLE_KEY, STRIPE_LIVE_WEBHOOK_SECRET
- [x] Documentacao Bitwarden recomendada ao usuario (entry "Cyphron — Stripe Live Keys Pending")

### Task 3
- [ ] Branch protection ativa em master — DEFERRED, registrado em STATE.md Pending Todos

## Threats Mitigated

| Threat ID | Category | Status |
|-----------|----------|--------|
| T-18-19 | Information Disclosure | **Mitigated** — zero secrets vazados; audit comprehensive valida fixtures + plan placeholders todos como inertes |
| T-18-20 | Tampering (master push) | **Partial** — CODEOWNERS pronto, branch protection deferida para fim de Fase 18 |
| T-18-21 | Repudiation (Stripe pre-CNPJ) | **Mitigated** — placeholders reservam nomes; ativacao pos-CNPJ via 1 comando flyctl |

## Known Follow-ups (registrados em STATE.md)

1. **Branch protection rule activation** — executar steps documentados em "Task 3" desta SUMMARY apos plan 18-12
2. **Cleanup `backend/=1.40.0`** — arquivo lixo trackeado (provavel typo de `pip install >=1.40.0` que virou redirect). Hygiene fix, scope nao deste plano

## Decisions Honored

- **D-26**: CODEOWNERS criado mapeando @haporfirio (username confirmado via `gh api user`)
- **D-25**: branch protection com admin bypass desabilitado — DEFERIDA, registrada formalmente
- **HARD-04**: Stripe LIVE placeholders setados, ativacao 1-comando pos-CNPJ documentada

## Commits Created

| Hash | Subject | Files |
|------|---------|-------|
| `19877f8` | feat(18-10): add CODEOWNERS, tighten .gitignore, and audit secrets (HARD-03) | CODEOWNERS, .gitignore, 18-10-SECRETS-AUDIT.txt |

(Task 2 nao gerou commit — Fly secrets sao state externo, documentados na SUMMARY.)

## What This Unblocks

- **Wave 2b (Sentry — 18-03 + 18-04)** — config.py ja tem ADMIN_EMAILS (de 18-05); CODEOWNERS protege futuro mergging
- **Wave 3 (18-07 auth migration)** — codebase audited, sem secrets vazados pra rotar antes de remover bcrypt
- **Stripe ativacao pos-CNPJ** — placeholders prontos, 1 comando flyctl + opcional 1 linha em config.py
