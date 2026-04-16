# Phase 17: Frontend Deploy & CI/CD - Context

**Gathered:** 2026-04-16
**Status:** Ready for planning
**Source:** PRD Express Path (memory project_phase17_partial.md + ROADMAP.md + REQUIREMENTS.md)

<domain>
## Phase Boundary

**O que esta fase entrega:**

Frontend Cyphron live em `cyphronsec.com` (custom domain Vercel) + GitHub Actions CI/CD operacional para frontend e backend, com migrations Alembic rodando automaticamente no deploy do backend e injetando `STRIPE_PRICE_ID_COMPLETO` na tabela `plans`.

**Estado atual (PARCIAL):**

Já feito manualmente em 2026-04-16:
- Frontend importado na Vercel via integração nativa GitHub
- URL preview ativa: `https://cyphron.vercel.app`
- Auto-deploy nativo Vercel ativo no push para `master` (sem GH Actions ainda)
- Env vars de produção configuradas: `VITE_API_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
- `backend/fly.toml` já tem `release_command = 'alembic upgrade head'`
- Migration `018_seed_stripe_price_id.py` já existe e lê `STRIPE_PRICE_ID_COMPLETO` de env var (test key já configurada como Fly secret)

Pendente nesta fase:
- Conectar dominio raiz `cyphronsec.com` (e `www`) à Vercel
- Atualizar CORS do backend para aceitar `cyphronsec.com` (o atual aceita só `cyphron.vercel.app` e localhost)
- GitHub Actions: workflow CI (lint + type-check) em PR
- GitHub Actions: workflow CD backend (`flyctl deploy` em push para `master`)
- GitHub Actions: workflow CD frontend (decisão: complementar ou substituir o auto-deploy nativo Vercel)
- Smoke test E2E verificando `cyphronsec.com` → `api.cyphronsec.com` sem CORS
- Validar end-to-end: push novo commit → migrations rodam → frontend atualiza

**O que NÃO está nesta fase:**
- Sentry / Better Stack (Fase 18 ou Observability — REQ-IDs OBS-01 a OBS-04)
- Stripe live keys (HARD-04 — aguarda CNPJ)
- Hardening rate limit produção (HARD-01)
- Cloudflare Access pago (CF_AUD_TAG, CF_TEAM_DOMAIN)

</domain>

<decisions>
## Implementation Decisions

### D-01: Domínio raiz vs subdomínio
- Apex `cyphronsec.com` aponta para Vercel (não `www`)
- `www.cyphronsec.com` redireciona via Vercel para apex
- DNS no Cloudflare: registro `A` (ou `CNAME` flattening) para `cyphronsec.com` apontando para `cname.vercel-dns.com` ou IP que a Vercel fornecer
- Cloudflare Proxy: **DESLIGADO** (DNS only / cinza) — Vercel já faz CDN/SSL, proxy duplo causa loop SSL
- Cloudflare SSL Mode: deixar em `Full` (compatível com Vercel cert)

### D-02: CORS backend pós-domínio
- `backend/app/main.py` (ou `config.py`) deve incluir `https://cyphronsec.com` e `https://www.cyphronsec.com` em `CORSMiddleware allow_origins`
- Manter `https://cyphron.vercel.app` como fallback durante transição
- Manter `http://localhost:5173` em dev (controlado por env)
- HARD-02 (CORS estrito apenas para cyphronsec.com) é decisão **deferida** — nesta fase é aditivo, não exclusivo

### D-03: GH Actions estrutura de arquivos
- `.github/workflows/ci.yml` — roda em PR (lint frontend + type-check frontend + ruff backend + pytest backend opcional)
- `.github/workflows/deploy-backend.yml` — roda em push para `master`, faz `flyctl deploy --remote-only`
- `.github/workflows/deploy-frontend.yml` — opcional; decisão em D-04

### D-04: Auto-deploy frontend — Vercel nativo OU GitHub Actions?
- **Decisão: manter Vercel nativo** (já funciona, zero config)
- Não criar `deploy-frontend.yml` para evitar deploy duplicado
- Vantagem: preview deploys automáticos em PR (Vercel oferece nativo, GH Actions exige config)
- CICD-02 considerado satisfeito pelo Vercel nativo (documentar isso explicitamente no SUMMARY)

### D-05: Lint backend (ruff)
- CI roda `ruff check backend/` — falha se houver issues
- NÃO roda `ruff format --check` nesta fase (deferido para evitar churn agora)
- Ruff já configurado em `backend/pyproject.toml` com `line-length = 120`

### D-06: Type-check frontend
- CI roda `npm run build` no frontend — `tsc -b && vite build` faz type-check completo + build
- Vantagem: mesmo comando que Vercel roda; se falhar local, falha em prod
- Não rodar `tsc -b` separado para evitar duplicação

### D-07: Lint frontend
- CI roda `npm run lint` — usa eslint configurado
- Falha o job se eslint reportar erros

### D-08: Tests backend no CI
- CI roda `pytest backend/tests/` com env vars de teste (Supabase ANON keys públicas, dummy STRIPE keys)
- Se `pytest` falhar, falha o PR
- **Não bloqueante para esta fase** se testes flakey — adicionar com `continue-on-error: true` se necessário, anotar no SUMMARY

### D-09: Secrets necessários no GitHub
- `FLY_API_TOKEN` — gerado via `fly auth token`, escopo de deploy
- (Opcional D-04) `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` — não necessários se Vercel nativo
- NÃO adicionar SUPABASE_SERVICE_KEY no CI (não é necessário para tests/deploy)

### D-10: Migrations no deploy do backend
- `fly.toml` já tem `release_command = 'alembic upgrade head'`
- Quando GH Actions rodar `flyctl deploy`, release_command roda automaticamente antes do swap
- `STRIPE_PRICE_ID_COMPLETO` já está como Fly secret (test key configurada na Fase 16)
- Migration 018 lê env var dentro de `upgrade()` (não at module load) — Fly injeta secrets como env vars no release_command machine
- BACK-07 considerado satisfeito; verificação: `fly logs` deve mostrar log "018: Updated plans.stripe_price_id"

### D-11: Smoke test pós-deploy
- Script bash simples: `curl -fsS https://cyphronsec.com | grep -q "Cyphron"` E `curl -fsS https://api.cyphronsec.com/health | grep -q "ok"`
- Rodar manualmente após o primeiro deploy completo, anotar no SUMMARY
- NÃO automatizar como GH Actions step nesta fase (Playwright é overkill agora)

### D-12: Branch alvo do CI/CD
- `master` é a branch principal
- CI roda em PR para `master` (`pull_request` trigger)
- CD roda em push para `master` (`push` trigger com `branches: [master]`)
- Não usar tags/releases nesta fase

### D-13: Concorrência de deploys
- Adicionar `concurrency: { group: deploy-backend, cancel-in-progress: false }` no workflow de deploy backend
- Evita race condition se 2 commits chegarem em sequência rápida; segundo espera, não cancela primeiro

### D-14: Rollback strategy
- Fly.io: `fly releases rollback -a cyphron-backend`
- Vercel: rollback via dashboard (1 clique)
- Documentar ambos no SUMMARY como "se quebrar, faça X"
- **Não implementar rollback automático** nesta fase

### Claude's Discretion
- Estrutura interna dos workflows YAML (steps, action versions específicas — usar `actions/checkout@v4`, `actions/setup-node@v4`, `actions/setup-python@v5`, `superfly/flyctl-actions/setup-flyctl@master`)
- Cache de dependências (npm, pip) — incluir se trivial, omitir se complicar
- Matrix builds (Python versions, Node versions) — não necessário, fixar 3.12 e 22

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Roadmap & Requirements
- `.planning/ROADMAP.md` — Phase 17 section (goal, depends_on, success_criteria, requirements)
- `.planning/REQUIREMENTS.md` — IDs FRONT-01/02/03, CICD-01/02/03, BACK-07
- `.planning/STATE.md` — current project status

### Backend deploy infra (existing)
- `backend/fly.toml` — Fly.io app config, release_command já configurado
- `backend/Dockerfile` — multi-stage com Playwright, PYTHONPATH, CRLF fix
- `backend/alembic/versions/018_seed_stripe_price_id.py` — migration que lê STRIPE_PRICE_ID_COMPLETO
- `backend/app/main.py` — FastAPI app, CORSMiddleware config
- `backend/app/config.py` — env var validation, BACKEND_URL/FRONTEND_URL

### Frontend deploy infra (existing)
- `frontend/package.json` — scripts build/lint, deps com VITE_ prefixed env vars
- `frontend/vite.config.ts` — build output `dist/`, env handling

### Phase 16 context (precedente)
- `.planning/phases/16-infrastructure-foundation/16-04-SUMMARY.md` — backend Fly.io deploy completo, secrets configurados, gotchas Cloudflare/Lets Encrypt

### Memory references (não-code, contexto user)
- `memory/project_phase17_partial.md` — estado atual da Vercel, env vars, gotchas
- `memory/project_phase16_checkpoint.md` — backend production URLs, secrets
- `memory/project_deploy_stack.md` — escolha técnica (Vercel + Fly + Supabase + Cloudflare)
- `memory/project_cloudflare_narrative.md` — pitch Cloudflare amplification (não bloqueia esta fase)

</canonical_refs>

<specifics>
## Specific Ideas

### Comandos exatos esperados nos workflows

**CI workflow (`.github/workflows/ci.yml`):**
```yaml
on:
  pull_request:
    branches: [master]
jobs:
  frontend-lint:
    runs-on: ubuntu-latest
    defaults: { run: { working-directory: frontend } }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '22', cache: 'npm', cache-dependency-path: frontend/package-lock.json }
      - run: npm ci
      - run: npm run lint
      - run: npm run build
  backend-lint:
    runs-on: ubuntu-latest
    defaults: { run: { working-directory: backend } }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install ruff
      - run: ruff check .
```

**Backend CD (`.github/workflows/deploy-backend.yml`):**
```yaml
on:
  push:
    branches: [master]
    paths: ['backend/**', '.github/workflows/deploy-backend.yml']
concurrency:
  group: deploy-backend
  cancel-in-progress: false
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: superfly/flyctl-actions/setup-flyctl@master
      - run: flyctl deploy --remote-only --config backend/fly.toml
        env:
          FLY_API_TOKEN: ${{ secrets.FLY_API_TOKEN }}
```

### CORS update (backend/app/main.py)

Localizar `CORSMiddleware` e adicionar:
```python
allow_origins=[
    "https://cyphronsec.com",
    "https://www.cyphronsec.com",
    "https://cyphron.vercel.app",  # fallback transição
    "http://localhost:5173",        # dev
]
```

### Vercel domain steps (manual UI)

1. Vercel dashboard → projeto cyphron → Settings → Domains
2. Add domain → `cyphronsec.com`
3. Vercel mostra DNS records necessários (geralmente A record para `76.76.21.21`)
4. Cloudflare DNS → adicionar A record `cyphronsec.com` → IP fornecido (Proxy DESLIGADO)
5. Add domain → `www.cyphronsec.com` (Vercel auto-redirect para apex)
6. Cloudflare DNS → CNAME `www` → `cname.vercel-dns.com` (Proxy DESLIGADO)
7. Aguardar Vercel verificar (≤ 5 min)

### Secret no GitHub

Settings → Secrets and variables → Actions → New repository secret:
- Name: `FLY_API_TOKEN`
- Value: output de `fly auth token` (rodar local com `flyctl` autenticado)

</specifics>

<deferred>
## Deferred Ideas

- **Sentry frontend/backend** (OBS-01, OBS-02) — Fase 18 (Observability)
- **Better Stack uptime** (OBS-03, OBS-04) — Fase 18
- **CORS estrito apenas cyphronsec.com** (HARD-02) — pós-validação de produção, requer remover fallbacks
- **Rate limiting de produção** (HARD-01) — Fase 18 ou hardening pré-Stripe live
- **Stripe live keys** (HARD-04) — aguarda CNPJ
- **Cloudflare Access JWT validation** (CF_AUD_TAG) — bloqueado por Zero Trust pago
- **Smoke test automatizado E2E (Playwright na CI)** — overkill agora; manual via curl basta
- **Lint format check (ruff format)** — deferido para evitar churn em código existente
- **Vercel deploy via GH Actions** — Vercel nativo já cobre; D-04 fechado
- **Matrix CI (múltiplas versões Python/Node)** — não necessário, fixar 3.12 e 22

</deferred>

---

*Phase: 17-frontend-deploy-ci-cd*
*Context gathered: 2026-04-16 via PRD Express Path*
