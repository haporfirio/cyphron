# Phase 17: Frontend Deploy & CI/CD - Research

**Researched:** 2026-04-16
**Domain:** Frontend deploy (Vercel custom domain) + GitHub Actions CI/CD (lint/type-check on PR, Fly.io deploy on push)
**Confidence:** HIGH (todos os pontos críticos verificados em docs oficiais Vercel/Fly.io/GitHub)

## Summary

Esta fase fecha o gap operacional do v3.0 Production Deploy: o frontend já está rodando em `cyphron.vercel.app` com auto-deploy nativo da Vercel, mas falta (1) ligar o domínio raiz `cyphronsec.com` à Vercel via Cloudflare DNS, (2) ampliar CORS do backend para aceitar o novo domínio, (3) criar workflows GitHub Actions para CI (lint/type-check em PR) e CD backend (`flyctl deploy` em push para `master`), e (4) validar end-to-end que a migration 018 (`STRIPE_PRICE_ID_COMPLETO`) roda no `release_command` do Fly.io.

A Fase 16 já estabeleceu o precedente de Cloudflare DNS apontando para Fly.io (subdomínio `api.` proxied), incluindo a peculiaridade do SSL mode "Full" (não "Full Strict") por causa do cert Let's Encrypt do Fly. Esta fase aplica padrão semelhante para o apex `cyphronsec.com` apontando para Vercel — com diferença crítica: **proxy Cloudflare DESLIGADO** (cinza) para o apex, porque a Vercel emite seu próprio cert e proxy duplo causa loop de redirect ou falha de emissão de cert.

A maior parte das decisões de arquitetura já está fechada no CONTEXT.md (D-01 a D-14). Esta pesquisa preenche detalhes operacionais: comandos exatos, action versions a pinar, gotchas de monorepo (`backend/fly.toml` em subdiretório), e estratégia de validação Nyquist.

**Primary recommendation:** Implementar nesta ordem para minimizar risco:
1. CORS update + deploy backend (libera `cyphronsec.com` antes de bater nele)
2. Vercel domain add → Cloudflare DNS (apex A record + www CNAME, ambos cinza)
3. Smoke test manual `curl` apontando para `cyphronsec.com`
4. Workflows GitHub Actions (CI primeiro, depois CD backend) — somente após smoke test passar para evitar loop de deploys quebrados.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01 Domínio raiz vs subdomínio:** Apex `cyphronsec.com` aponta para Vercel; `www` redireciona via Vercel para apex. Cloudflare DNS records criados manualmente (A para apex apontando IP fornecido pela Vercel; CNAME para www → `cname.vercel-dns.com`). **Cloudflare Proxy DESLIGADO (cinza/DNS only)** em ambos. Cloudflare SSL Mode: `Full`.
- **D-02 CORS backend pós-domínio:** Adicionar `https://cyphronsec.com` e `https://www.cyphronsec.com` em `allow_origins` mantendo `https://cyphron.vercel.app` como fallback de transição e `http://localhost:5173`/`5175` em dev. HARD-02 (CORS estrito) deferido para Fase 18.
- **D-03 GH Actions estrutura:** `.github/workflows/ci.yml` (PR trigger) + `.github/workflows/deploy-backend.yml` (push master trigger). NÃO criar `deploy-frontend.yml`.
- **D-04 Auto-deploy frontend = Vercel nativo:** já funciona, zero config; CICD-02 considerado satisfeito; documentar isso explicitamente no SUMMARY.
- **D-05 Lint backend = `ruff check backend/`:** falha o job em issues. NÃO rodar `ruff format --check`.
- **D-06 Type-check frontend = `npm run build`:** mesmo comando que Vercel roda (`tsc -b && vite build`).
- **D-07 Lint frontend = `npm run lint`:** falha o job em erros eslint.
- **D-08 Tests backend no CI = `pytest backend/tests/`:** falha o PR; **não bloqueante** se flakey, adicionar `continue-on-error: true` se necessário.
- **D-09 Secrets necessários:** `FLY_API_TOKEN` (escopo deploy). NÃO adicionar `SUPABASE_SERVICE_KEY`. Vercel tokens não necessários (D-04).
- **D-10 Migrations no deploy:** `release_command = 'alembic upgrade head'` já no `fly.toml`. `STRIPE_PRICE_ID_COMPLETO` já como Fly secret. Migration 018 lê env var dentro de `upgrade()`.
- **D-11 Smoke test pós-deploy:** `curl -fsS https://cyphronsec.com | grep -q "Cyphron"` + `curl -fsS https://api.cyphronsec.com/health | grep -q "ok"`. Manual, anotar no SUMMARY.
- **D-12 Branch alvo:** `master`. CI em `pull_request`, CD em `push: branches: [master]`. Sem tags/releases.
- **D-13 Concorrência:** `concurrency: { group: deploy-backend, cancel-in-progress: false }` (esperar, não cancelar).
- **D-14 Rollback:** Fly via `fly releases rollback`, Vercel via dashboard. Documentar no SUMMARY. Sem rollback automático.

### Claude's Discretion

- Estrutura interna dos workflows YAML (steps, action versions específicas — sugestão: `actions/checkout@v4`, `actions/setup-node@v4`, `actions/setup-python@v5`, `superfly/flyctl-actions/setup-flyctl@master`)
- Cache de dependências (npm, pip) — incluir se trivial, omitir se complicar
- Matrix builds (Python/Node versions) — não necessário, fixar Python 3.12 e Node 22

### Deferred Ideas (OUT OF SCOPE)

- Sentry frontend/backend (OBS-01, OBS-02) — Fase 18
- Better Stack uptime (OBS-03, OBS-04) — Fase 18
- CORS estrito apenas cyphronsec.com (HARD-02) — pós-validação
- Rate limiting de produção (HARD-01) — Fase 18
- Stripe live keys (HARD-04) — aguarda CNPJ
- Cloudflare Access JWT validation (CF_AUD_TAG) — bloqueado por Zero Trust pago
- Smoke test E2E automatizado (Playwright na CI)
- Lint format check (`ruff format`)
- Vercel deploy via GH Actions
- Matrix CI (múltiplas versões Python/Node)

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FRONT-01 | Frontend deployado na Vercel via git push | **Já feito** (cyphron.vercel.app live com auto-deploy). Documentar no SUMMARY como "concluído pré-fase via integração nativa Vercel-GitHub". |
| FRONT-02 | Domínio cyphronsec.com conectado à Vercel | Vercel UI → Settings → Domains → Add `cyphronsec.com` + `www.cyphronsec.com`. Cloudflare DNS: A record apex → IP Anycast fornecido pela Vercel (ler em Vercel project settings, geralmente `76.76.21.21` mas pode variar por plano), CNAME `www` → `cname.vercel-dns.com`. Ambos cinza (DNS only). Verificação Vercel ≤ 5 min após DNS propagar. SSL Let's Encrypt automático. |
| FRONT-03 | Env vars de produção configuradas | **Já feito** (`VITE_API_URL=https://api.cyphronsec.com`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`). Validar via inspeção do Network tab da landing após deploy. |
| CICD-01 | GH Actions workflow lint + type-check em PR | Workflow `ci.yml` com 2 jobs: `frontend-lint` (npm ci, npm run lint, npm run build) e `backend-lint` (pip install ruff, ruff check). Ambos com cache nativo (`actions/setup-node@v4 cache: 'npm' cache-dependency-path: frontend/package-lock.json` + `actions/setup-python@v5 cache: 'pip'`). |
| CICD-02 | Deploy automático frontend Vercel via push master | **Satisfeito por D-04** — Vercel nativo já cobre; documentar explicitamente. |
| CICD-03 | Deploy automático backend Fly.io via push master | Workflow `deploy-backend.yml` com `superfly/flyctl-actions/setup-flyctl@master` + `flyctl deploy --remote-only --config backend/fly.toml`. Concurrency group `deploy-backend` sem cancel-in-progress (D-13). Path filter `paths: ['backend/**', '.github/workflows/deploy-backend.yml']`. |
| BACK-07 | Alembic migrations rodam no deploy com STRIPE_PRICE_ID_COMPLETO | Já configurado (Fase 16). Validação: após primeiro deploy automático via GH Actions, rodar `fly logs --no-tail -a cyphron-backend` e procurar log `018: Updated plans.stripe_price_id for slug='completo' -> price_xxx`. Confirmar idempotência: segundo deploy log deve mostrar mesmo UPDATE (no-op SQL é seguro). |

</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Custom domain DNS resolution | CDN/Edge (Cloudflare DNS) | — | Cloudflare é a authority DNS; Vercel só recebe tráfego depois que DNS aponta para seus IPs |
| SSL termination apex | Frontend Server (Vercel) | — | Vercel emite Let's Encrypt automaticamente quando domínio é verificado e proxy Cloudflare está OFF |
| Frontend serving | CDN/Edge (Vercel) | — | Static assets via Vercel Edge Network |
| Backend API serving | API/Backend (Fly.io) | CDN/Edge (Cloudflare proxy ON em api.) | Fly hospeda; Cloudflare proxy em `api.` para WAF/DDoS (já em produção desde Fase 16) |
| CORS validation | API/Backend (FastAPI) | — | `CORSMiddleware` no `main.py`; navegador valida com base no header |
| Lint/type-check | CI (GitHub Actions) | — | Pre-merge gate, roda em PR |
| Build artifacts | CI (GitHub Actions) | Frontend Server (Vercel build runner) | Vercel builda na sua infra; GH Actions valida que build local não quebra antes do merge |
| Deploy backend | CI (GitHub Actions → Fly.io API) | API/Backend (Fly.io) | GH Actions chama `flyctl deploy --remote-only`; build acontece nos remote builders Fly |
| DB migrations | API/Backend (Fly.io release_command) | — | `alembic upgrade head` roda em release machine antes do swap |
| Secret injection | CI (GitHub Secrets → flyctl) + Fly Vault (env vars) | — | `FLY_API_TOKEN` no GH Secrets autentica deploy; `STRIPE_PRICE_ID_COMPLETO` etc são Fly secrets injetados como env vars no release_command |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `actions/checkout` | `@v4` | Clone repo no runner | Action oficial GitHub; v4 estável e amplamente compatível [VERIFIED: Context7 /actions/checkout]. v5/v6 disponíveis (v6 usa Node 24, lançada nov/2025) [VERIFIED: WebSearch], mas v4 ainda é referência de zero-fricção; evitar instabilidade até maior adoção. |
| `actions/setup-node` | `@v4` | Instala Node + cache npm nativo | Suporta `cache: 'npm'` + `cache-dependency-path` para monorepo [VERIFIED: docs oficiais setup-node] |
| `actions/setup-python` | `@v5` | Instala Python + cache pip nativo | `cache: 'pip'` automático; estável [VERIFIED: GitHub docs] |
| `superfly/flyctl-actions/setup-flyctl` | `@master` | Instala flyctl no runner | Action oficial Fly.io; recomendada (a `flyctl-actions@master` legacy roda dentro de Docker e é mais lenta) [VERIFIED: github.com/superfly/flyctl-actions] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `astral-sh/ruff-action` | `@v3` | Action oficial Astral para ruff | Alternativa mais limpa a `pip install ruff` + `ruff check` — gerencia versão automaticamente, suporta `src: "./backend"` [VERIFIED: github.com/astral-sh/ruff-action]. **Recomendação:** começar com `pip install ruff` (D-05 já assume isso) por simplicidade; migrar para action se houver dor. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `superfly/flyctl-actions/setup-flyctl@master` | Pinar versão específica (`with: { version: '0.0.462' }`) | Mais seguro contra breaking changes em edge releases [CITED: github.com/superfly/flyctl-actions README]. Tradeoff: requer manutenção manual. **Decisão:** começar com `@master` (CONTEXT D-claude-discretion permite); pinar se houver incidente. |
| Auth token amplo (`flyctl auth token`) | Deploy token escopado (`fly tokens create deploy -x 999999h -a cyphron-backend`) | Deploy token é melhor prática (least privilege) — autoriza apenas 1 app específico [VERIFIED: fly.io/docs/launch/continuous-deployment-with-github-actions]. **Recomendação forte:** usar deploy token escopado em vez de auth token global; documento adiante. |
| `flyctl deploy --remote-only` | Build local no runner + push image | `--remote-only` usa Fly remote builders (mais rápido, sem precisar buildx no runner) [VERIFIED: docs oficiais Fly] |
| `pip install ruff` | `astral-sh/ruff-action@v3` | Action oficial gerencia versão e cache; pip funciona mas é mais verboso |

**Installation (não há instalação local — tudo é YAML em `.github/workflows/`):**

```bash
# Verificação local de versões usadas:
fly version          # confirmar flyctl local instalado para gerar deploy token
gh secret set FLY_API_TOKEN --body "$(fly tokens create deploy -x 999999h -a cyphron-backend)"
```

**Version verification:** Confirmadas em 2026-04-16 via Context7 (`/actions/checkout` v5+v6 disponíveis, v4 estável; `/actions/cache` v5.0.3) e WebSearch (`actions/setup-python` v5 estável, v6 também disponível; `astral-sh/ruff-action` v3 atual). [VERIFIED: Context7 + WebSearch April 2026]

## Architecture Patterns

### System Architecture Diagram

```
                            ┌──────────────────────────────────┐
                            │   GitHub repo (master branch)    │
                            └────────────┬─────────────────────┘
                                         │
                ┌────────────────────────┼────────────────────────┐
                │ push to master         │ pull_request           │
                ▼                        ▼                        ▼
   ┌─────────────────────┐  ┌──────────────────────┐  ┌─────────────────────┐
   │  Vercel webhook     │  │ GH Actions ci.yml    │  │ GH Actions          │
   │  (auto-deploy       │  │ (lint+type-check)    │  │ deploy-backend.yml  │
   │   nativo, D-04)     │  │                      │  │ (push trigger only) │
   └──────────┬──────────┘  └──────────┬───────────┘  └──────────┬──────────┘
              │                         │                          │
              ▼                         ▼                          ▼
   ┌─────────────────────┐  ┌──────────────────────┐  ┌─────────────────────┐
   │ Vercel build runner │  │ ubuntu-latest runner │  │ flyctl deploy       │
   │ tsc -b && vite      │  │ - frontend: npm ci,  │  │ --remote-only       │
   │ build               │  │   lint, build        │  │ --config            │
   │                     │  │ - backend: ruff,     │  │   backend/fly.toml  │
   │                     │  │   pytest             │  │                     │
   └──────────┬──────────┘  └──────────┬───────────┘  └──────────┬──────────┘
              │                         │                          │
              │ deploy                  │ status check             │ pushes image to
              ▼                         ▼                          ▼ Fly registry
   ┌─────────────────────┐  ┌──────────────────────┐  ┌─────────────────────┐
   │ Vercel Edge Network │  │ GitHub PR UI         │  │ Fly.io GRU          │
   │ cyphronsec.com      │  │ ✓/✗ checks           │  │ release_command:    │
   │ (apex, A record →   │  │                      │  │ alembic upgrade head│
   │  Vercel IP)         │  │                      │  │ → Supabase          │
   └──────────┬──────────┘  └──────────────────────┘  └──────────┬──────────┘
              │                                                    │
              │ HTTPS request to API                               │ swap web/worker/beat
              ▼                                                    ▼
   ┌──────────────────────────────────────────────────────────────────────┐
   │ Backend api.cyphronsec.com (Cloudflare proxy ON, CF→Fly→FastAPI)     │
   │ CORSMiddleware aceita: cyphronsec.com, www, vercel.app (transição)   │
   └──────────────────────────────────────────────────────────────────────┘
```

**Data flow para uma requisição típica do usuário:**
1. User → `https://cyphronsec.com` → Cloudflare DNS resolve → IP Vercel (proxy OFF, ida direta)
2. Vercel Edge serve `index.html` + assets
3. JS bundle faz `fetch("https://api.cyphronsec.com/...")` → Cloudflare DNS resolve → CF proxy → Fly.io
4. FastAPI valida CORS (`Origin: https://cyphronsec.com` está em `allow_origins`) → resposta

### Recommended Project Structure

```
.github/
└── workflows/
    ├── ci.yml                  # PR trigger: lint + type-check (frontend + backend)
    └── deploy-backend.yml      # push master trigger: flyctl deploy
backend/
├── fly.toml                    # já existe, release_command configurado
├── Dockerfile                  # já existe
├── pyproject.toml              # ruff config (line-length=120)
└── app/
    └── main.py                 # CORSMiddleware (atualizar allow_origins)
frontend/
├── package.json                # scripts: dev, build, lint, preview
├── vite.config.ts              # already configured
└── package-lock.json           # CRITICAL: necessário para cache npm GH Actions
```

### Pattern 1: Monorepo Fly.io deploy via GH Actions

**What:** `fly.toml` em subdiretório `backend/` requer flag `--config` no comando deploy.
**When to use:** Sempre que o repo não é single-app na raiz.
**Example:**

```yaml
# .github/workflows/deploy-backend.yml
name: Deploy Backend
on:
  push:
    branches: [master]
    paths: ['backend/**', '.github/workflows/deploy-backend.yml']

concurrency:
  group: deploy-backend
  cancel-in-progress: false  # D-13: esperar, não cancelar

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

**Source:** [VERIFIED: fly.io/docs/launch/monorepo + fly.io/docs/launch/continuous-deployment-with-github-actions]

> **Importante sobre paths:** Quando rodando do diretório raiz do repo, `--config backend/fly.toml` resolve corretamente. O `Dockerfile` referenciado em `[build]` do `fly.toml` (linha `dockerfile = 'Dockerfile'`) é resolvido **relativo ao próprio fly.toml**, ou seja, busca `backend/Dockerfile`. Isto já funciona com a config atual sem alterações.

### Pattern 2: Vercel apex + www domain via Cloudflare DNS

**What:** Apex domain serve direto via Vercel; `www` redireciona para apex.
**When to use:** Quando user prefere `cyphronsec.com` em vez de `www.cyphronsec.com` (D-01).
**Example (Cloudflare DNS records):**

```
Type    Name    Content                       Proxy
A       @       <IP fornecido por Vercel>     DNS only (cinza)
CNAME   www     cname.vercel-dns.com          DNS only (cinza)
```

**No Vercel UI:**
1. Project → Settings → Domains → Add `cyphronsec.com`
2. Vercel mostra: "Add A record `@` → <IP específico do projeto>"
3. Add `www.cyphronsec.com` (Vercel pergunta se quer redirect → sim, para apex)

**Source:** [CITED: vercel.com/docs/domains/working-with-domains/add-a-domain]

> **Crítico (CONTEXT D-01):** O IP exato a usar **não é universalmente `76.76.21.21`** — Vercel agora atribui IPs Anycast por projeto/plano [CITED: vercel.com/kb/guide/a-record-and-caa-with-vercel]. Sempre ler o IP no painel da Vercel após adicionar o domínio. Se Vercel mostrar `76.76.21.21`, é o IP geral; se mostrar outro, usar esse.

### Pattern 3: GH Actions cache em monorepo (npm + pip)

**What:** Cache de dependências para PR runs serem rápidos (<2 min em vez de >5 min).
**When to use:** Sempre. Cache é gratuito e nativo nas actions oficiais.
**Example:**

```yaml
# Frontend job
- uses: actions/setup-node@v4
  with:
    node-version: '22'
    cache: 'npm'
    cache-dependency-path: frontend/package-lock.json  # CRITICAL para monorepo

# Backend job
- uses: actions/setup-python@v5
  with:
    python-version: '3.12'
    cache: 'pip'  # auto-detecta requirements.txt em working-directory
    cache-dependency-path: backend/requirements.txt
```

**Source:** [VERIFIED: actions/setup-node README; actions/setup-python README]

### Anti-Patterns to Avoid

- **`npm install` no CI em vez de `npm ci`:** `npm install` pode atualizar `package-lock.json`, gerar instalações não-determinísticas. Sempre `npm ci` (lê lockfile literalmente, falha se desatualizado). **Status:** D-Claude-Discretion já indica `npm ci`, manter.
- **Cloudflare proxy ON no apex apontando para Vercel:** causa redirect loop ou falha de emissão de cert Vercel [VERIFIED: vercel.com/kb/guide/resolve-err-too-many-redirects-when-using-cloudflare-proxy-with-vercel]. D-01 já bloqueou (proxy OFF).
- **Auth token global do Fly em vez de deploy token escopado:** mais permissões do que necessário; se vazar, atacante deploya em qualquer app. Usar `fly tokens create deploy -x 999999h -a cyphron-backend` [VERIFIED: fly.io docs].
- **Não pinar action versions:** `@master` em actions de terceiros = supply chain risk. Para `superfly/flyctl-actions` o próprio README sugere `@master` mas a doc Fly recomenda pinar versão. **Decisão:** começar `@master` (CONTEXT permite), aceitar risco baixo.
- **Branch protection sem required status checks ainda:** habilitar nesta fase é tentador mas requer que workflow rode pelo menos 1x antes para aparecer na lista. **Recomendação:** habilitar na próxima fase (18) após CI estar verde por 1 semana.
- **Vercel auto-deploy + GH Actions deploy frontend = deploy duplicado:** D-04 já bloqueou; não criar `deploy-frontend.yml`. Vercel webhook dispara em **toda** push para a default branch (incluindo pushes de outras Actions, a menos que `[skip ci]` no commit message — Vercel respeita isso).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Deploy frontend automático | Workflow `deploy-frontend.yml` com `vercel CLI` | Vercel native git integration | Já funciona, preview deploys grátis em PR, zero config |
| flyctl install no runner | Script bash com `curl install.fly.io` | `superfly/flyctl-actions/setup-flyctl@master` | Cache nativo, mantida pelo Fly |
| Build de Docker image localmente no runner | `docker build` + `docker push` | `flyctl deploy --remote-only` | Fly remote builders são mais rápidos e padronizados |
| Lock npm cache manual | `actions/cache@v4` configurado para `~/.npm` | `actions/setup-node@v4` com `cache: 'npm'` | Built-in, key correta automaticamente |
| Cert SSL para apex | Cert manager / acme.sh | Vercel emite Let's Encrypt automático | Apenas DNS correto + proxy OFF; Vercel cuida do resto em <5 min |
| DNS validation rotacionado para Fly | Cron job atualizando DNS | Já configurado na Fase 16 (subdomínio `api.`) | Não confundir: `api.cyphronsec.com` = Cloudflare proxy ON + DNS challenge TXT (Fase 16). `cyphronsec.com` = proxy OFF, sem DNS challenge (Vercel emite cert HTTP-01 sozinho). |
| Smoke test framework | Playwright/Cypress instalado no CI | `curl -fsS ... \| grep -q ...` manual D-11 | Overkill agora; 2 comandos bash são suficientes para validar deploy |

**Key insight:** Plataformas managed (Vercel + Fly.io) já cobrem 80% do trabalho. Resista à tentação de "ter controle" criando workflows redundantes. Cada workflow extra é manutenção extra.

## Runtime State Inventory

> Esta fase é PARCIAL — frontend já live em Vercel, backend já live em Fly. Revisão de runtime state.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| **Stored data** | Supabase production database tem 22 tabelas (Fase 16). Migration 018 atualizou `plans.stripe_price_id` para slug='completo' usando STRIPE_PRICE_ID_COMPLETO (test key) | Nenhuma — migration é idempotente, futuros deploys re-rodam o UPDATE com mesmo valor (no-op semântico) |
| **Live service config** | Vercel project `cyphron` configurado com 3 env vars: `VITE_API_URL=https://api.cyphronsec.com`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`. Domínios atualmente: `cyphron.vercel.app` (default) | **Add domains via Vercel UI:** `cyphronsec.com`, `www.cyphronsec.com`. Não exportadas para git, configuradas via dashboard. |
| **Live service config (Cloudflare)** | DNS zone `cyphronsec.com` no Cloudflare. Já tem: A `@` (se houver), CNAME `api` → cyphron-backend.fly.dev (Proxied), TXT `_fly-ownership.api`, CNAME `_acme-challenge.api` (DNS only) | **Add records:** A `@` → IP Vercel (DNS only), CNAME `www` → `cname.vercel-dns.com` (DNS only). Verificar se já existe A `@` orphan e remover/atualizar. |
| **OS-registered state** | Nenhum — esta fase é cloud-only (GH Actions, Vercel, Fly, Cloudflare) | None |
| **Secrets/env vars** | Fly secrets: 14 já configurados na Fase 16 (DATABASE_URL, REDIS_URL, Supabase keys, STRIPE_PRICE_ID_COMPLETO, etc). GitHub Secrets: nenhum ainda | **Add to GitHub Secrets:** `FLY_API_TOKEN` (gerado via `fly tokens create deploy -x 999999h -a cyphron-backend`). Não adicionar `SUPABASE_SERVICE_KEY` (D-09). |
| **Build artifacts** | Vercel mantém deploys históricos para rollback. Fly mantém últimas N images no registry para `fly releases rollback` | Nenhuma ação — funcionalidade nativa, ambos cuidam |

**Nothing found in OS-registered state:** Verified — toda infra desta fase é gerenciada via APIs (GitHub, Vercel dashboard, Cloudflare DNS, Fly CLI).

## Common Pitfalls

### Pitfall 1: Cert Vercel não emite por causa de A record errado

**What goes wrong:** Vercel mostra "Failed to generate cert" ou "Invalid Configuration" no painel após adicionar domínio.
**Why it happens:** A record aponta para IP errado, ou Cloudflare proxy está ON (cinza/laranja errado), ou DNS ainda propagando.
**How to avoid:**
1. Sempre copiar o IP exato do painel Vercel (não assumir `76.76.21.21`)
2. Confirmar Cloudflare proxy OFF (cinza) **antes** de adicionar domínio na Vercel
3. Aguardar 5-10 min após mudança DNS antes de re-tentar verificação Vercel
**Warning signs:** Painel Vercel mostra "Invalid Configuration"; `dig cyphronsec.com` retorna IP que não bate com Vercel; `curl -I https://cyphronsec.com` dá SSL handshake fail.

### Pitfall 2: `flyctl deploy` falha porque `fly.toml` não encontrado

**What goes wrong:** `Error: Could not find App configuration file. Run 'fly launch'...`
**Why it happens:** Deploy rodando da raiz do repo sem `--config backend/fly.toml`.
**How to avoid:** Sempre incluir `--config backend/fly.toml` quando o `fly.toml` está em subdiretório [VERIFIED: fly.io/docs/launch/monorepo].
**Warning signs:** Workflow falha na primeira tentativa de deploy com erro "configuration file not found".

### Pitfall 3: Cache npm não invalida após mudar `package.json`

**What goes wrong:** PR adiciona dep nova, build local funciona, CI usa cache stale e falha com module not found.
**Why it happens:** `cache-dependency-path` aponta para `package.json` em vez de `package-lock.json`. Hash do lock muda quando deps mudam, hash do package.json não muda em todo update.
**How to avoid:** Sempre `cache-dependency-path: frontend/package-lock.json` (não `package.json`).
**Warning signs:** PR adiciona dep e CI falha com "Cannot find module X" mesmo com `npm ci` rodando.

### Pitfall 4: Vercel deploya commit incompleto durante migration race

**What goes wrong:** Push para master dispara Vercel (frontend) E GH Actions (backend) em paralelo. Frontend novo bate em backend antigo (sem migration nova).
**Why it happens:** Vercel build (~1 min) é mais rápido que Fly build + release_command (~3-5 min). Frontend novo pode esperar JSON shape que migration ainda não criou.
**How to avoid:** Para esta fase específica, não há gap (migration 018 só popula coluna existente). Para futuras phases com schema changes breaking, considerar feature flags ou desligar Vercel auto-deploy temporariamente.
**Warning signs:** Erros 500 / 422 em produção logo após push, que somem após Fly terminar deploy.

### Pitfall 5: `FLY_API_TOKEN` expira ou é revogado

**What goes wrong:** Deploy passa a falhar com 401 Unauthorized depois de meses funcionando.
**Why it happens:** Auth tokens (não deploy tokens) expiram em ~1 ano por default; deploy tokens com `-x 999999h` praticamente não expiram.
**How to avoid:**
- Usar `fly tokens create deploy -x 999999h -a cyphron-backend` (não `fly auth token`)
- Documentar no SUMMARY como rotacionar quando precisar
- Setup notification no Fly dashboard se possível
**Warning signs:** GH Actions logs mostram `Error: 401: Unauthorized`. Resposta: gerar novo token, atualizar GH Secret.

### Pitfall 6: Migration 018 vira no-op silencioso em produção

**What goes wrong:** Deploy "passa" mas `plans.stripe_price_id` continua NULL para `slug='completo'`.
**Why it happens:** `STRIPE_PRICE_ID_COMPLETO` env var não está setada como Fly secret OU está com string vazia. Migration tem early-return se `not price_id` (linha 47-52 do `018_seed_stripe_price_id.py`).
**How to avoid:**
1. Confirmar via `fly secrets list -a cyphron-backend` que `STRIPE_PRICE_ID_COMPLETO` aparece
2. Pós-deploy, rodar `fly logs --no-tail -a cyphron-backend | grep "018:"` e procurar `Updated plans.stripe_price_id` (se aparece "skipping seed", env var está vazia)
3. Validação SQL: `SELECT slug, stripe_price_id FROM plans WHERE slug = 'completo';` deve retornar valor não-NULL
**Warning signs:** No log de deploy aparece `018: STRIPE_PRICE_ID_COMPLETO env var not set; skipping seed`.

### Pitfall 7: Deploy duplicado por Vercel reagir a push de GH Actions

**What goes wrong:** GH Actions faz commit (ex: bot atualiza changelog) → Vercel deploya 2x (uma pelo seu webhook, outra pelo commit do bot) → counter de deploys infla.
**Why it happens:** Vercel deploya em **toda** push para default branch [CITED: vercel.com/docs/git/vercel-for-github].
**How to avoid:** Para esta fase NÃO se aplica (workflows não fazem commits). Se no futuro algum bot fizer commit, prefixar mensagem com `[skip ci]` ou usar GitHub App token (não dispara webhooks).
**Warning signs:** N/A nesta fase.

## Code Examples

### Vercel custom domain - Cloudflare DNS records

```
# Cloudflare DNS dashboard (zone: cyphronsec.com)
# Records ANTES desta fase (Fase 16):
CNAME   api                cyphron-backend.fly.dev          Proxied
TXT     _fly-ownership.api app-pqee52k                       DNS only
CNAME   _acme-challenge.api api.cyphronsec.com.pqee52k.flydns.net  DNS only

# Records ADICIONADOS nesta fase (Fase 17):
A       @                  <IP-from-Vercel>                  DNS only (cinza!)
CNAME   www                cname.vercel-dns.com              DNS only (cinza!)
```

> Source: [CITED: vercel.com/docs/domains/working-with-domains/add-a-domain]

### CORS update em `backend/app/main.py`

```python
# backend/app/main.py linhas 65-71 (atual)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5175"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Cookie", "Authorization"],
)

# Substituir por (D-02):
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cyphronsec.com",
        "https://www.cyphronsec.com",
        "https://cyphron.vercel.app",      # fallback transição
        "http://localhost:5173",            # vite dev
        "http://localhost:5175",            # storybook ou alt port
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "Cookie", "Authorization"],
)
```

> **Nota:** `settings.FRONTEND_URL` continua sendo `https://cyphronsec.com` (já no `fly.toml [env]`), mas hardcodar no `allow_origins` é mais explícito e robusto. Tokens/sessions ativas NÃO são invalidados por mudança de CORS — CORS é validação por request.

### Validação CORS via curl

```bash
# Antes do deploy do backend (deve falhar/retornar nada):
curl -i -H "Origin: https://cyphronsec.com" \
     -H "Access-Control-Request-Method: GET" \
     -X OPTIONS \
     https://api.cyphronsec.com/health

# Depois do deploy (Access-Control-Allow-Origin deve aparecer):
curl -i -H "Origin: https://cyphronsec.com" \
     -H "Access-Control-Request-Method: GET" \
     -X OPTIONS \
     https://api.cyphronsec.com/health 2>&1 | grep -i "access-control"
# Esperado: Access-Control-Allow-Origin: https://cyphronsec.com
```

### Workflow CI completo

```yaml
# .github/workflows/ci.yml
name: CI

on:
  pull_request:
    branches: [master]

jobs:
  frontend-lint:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '22'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      - run: npm ci
      - run: npm run lint
      - run: npm run build
        env:
          VITE_API_URL: https://api.cyphronsec.com
          VITE_SUPABASE_URL: ${{ secrets.VITE_SUPABASE_URL_PUBLIC }}
          VITE_SUPABASE_ANON_KEY: ${{ secrets.VITE_SUPABASE_ANON_KEY_PUBLIC }}

  backend-lint:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: 'pip'
          cache-dependency-path: backend/requirements.txt
      - run: pip install ruff
      - run: ruff check .

  backend-tests:
    runs-on: ubuntu-latest
    continue-on-error: true  # D-08: não bloqueante se flakey
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: 'pip'
          cache-dependency-path: backend/requirements.txt
      - run: pip install -r requirements.txt
      - run: pytest tests/ -x --timeout=30
        env:
          DATABASE_URL: ${{ secrets.TEST_DATABASE_URL }}
          # ... outros env vars de teste
```

> **Decisão de implementação:** As env vars `VITE_*` no build podem usar valores placeholder ou serem omitidas (Vite faz inline mas com `undefined` se ausentes — build não falha, apenas warning). Para CI puro, basta `npm run build` sem env vars.

### Workflow CD backend completo

```yaml
# .github/workflows/deploy-backend.yml
name: Deploy Backend

on:
  push:
    branches: [master]
    paths:
      - 'backend/**'
      - '.github/workflows/deploy-backend.yml'

concurrency:
  group: deploy-backend
  cancel-in-progress: false  # D-13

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

> Source: [VERIFIED: fly.io/docs/launch/continuous-deployment-with-github-actions + fly.io/docs/launch/monorepo]

### Gerar deploy token escopado para `FLY_API_TOKEN`

```bash
# Local, com flyctl autenticado:
fly tokens create deploy -x 999999h -a cyphron-backend
# Output: FlyV1 fm2_... (copiar inteiro, incluindo "FlyV1 ")

# Adicionar no GitHub via UI ou CLI:
gh secret set FLY_API_TOKEN --body "FlyV1 fm2_..."
```

> Source: [VERIFIED: fly.io/docs/launch/continuous-deployment-with-github-actions]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `actions/checkout@v3` | `@v4` (estável) ou `@v6` (Node 24, latest) | v4 standard ~2024; v6 lançada nov/2025 | v4 ainda 100% safe; v6 traz Node 24 runtime |
| `actions/setup-python@v4` | `@v5` (cache nativo) ou `@v6` | v5 ~2024 | v5 tem cache built-in, evita workflow externo |
| `actions/setup-node@v3` | `@v4` (cache built-in melhorado) | v4 ~2024 | Cache npm/yarn/pnpm sem config extra |
| Build Docker local + push | `flyctl deploy --remote-only` | desde sempre | Mais rápido, padronizado, sem buildx no runner |
| `flyctl auth token` (global) | `fly tokens create deploy -x 999999h -a APP` | recomendado por Fly desde 2024 | Least privilege; token só deploya 1 app |
| Cloudflare proxy ON em apex Vercel | Proxy OFF + Vercel cuida do SSL | sempre foi a regra Vercel | Evita redirect loop / cert fail |

**Deprecated/outdated:**
- `actions/cache@v3` standalone para npm: substituído por `setup-node@v4 cache: 'npm'`
- `flyctl-actions@master` (versão Docker antiga): usar `setup-flyctl@master` (mais rápido)
- IPs Vercel hardcoded como `76.76.21.21` em todos os projetos: hoje é Anycast por projeto, ler do dashboard

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Vercel preview deploys nativos cobrem necessidade de validação visual em PR (CICD-02) | D-04 / Architecture | Baixo — se não cobrir, criar deploy-frontend.yml depois é trivial |
| A2 | `STRIPE_PRICE_ID_COMPLETO` continua sendo Fly secret válido (test key) e migration 018 vai logar `Updated plans.stripe_price_id` no próximo deploy | BACK-07 validação | Médio — se env var foi removida, migration vira no-op silencioso. Mitigação: validar via `fly secrets list` e log grep |
| A3 | Cloudflare zone `cyphronsec.com` está em conta Cloudflare ativa do user e ele tem permissão para adicionar A/CNAME records | FRONT-02 | Alto se errado — bloqueia fase. Mitigação: confirmar com user antes de planejar |
| A4 | Vercel project `cyphron` já existe e user tem permissão para adicionar custom domain | FRONT-02 | Alto se errado — bloqueia fase. Mitigação: confirmar (memory `project_phase17_partial.md` indica que sim) |
| A5 | `pytest backend/tests/` roda hoje localmente sem env vars críticas faltando | D-08 | Médio — se faltar, CI falha mesmo com `continue-on-error: true` aparecendo vermelho. Mitigação: rodar local primeiro, anotar env vars necessárias |
| A6 | Cloudflare SSL Mode `Full` (definido na Fase 16 para `api.`) é compatível com proxy OFF no apex (cert vem da Vercel direto) | D-01 | Baixo — SSL Mode no Cloudflare só afeta records proxied; records DNS-only ignoram esta config |
| A7 | `gh` CLI está instalado/autenticado no ambiente do user para `gh secret set` | Plan execution | Baixo — alternativa: adicionar via UI GitHub (Settings → Secrets) |

**Se esta tabela tiver itens de risco Médio/Alto:** Discuss-phase deve confirmar com user A3, A4 antes de iniciar plans.

## Open Questions

1. **Branch protection nesta fase ou na 18?**
   - What we know: GH Actions checks só aparecem na lista de "required status checks" depois de rodarem ≥1x.
   - What's unclear: User quer habilitar branch protection agora (forçando PRs e checks) ou deferir para depois?
   - Recommendation: Deferir para Fase 18 — habilitar nesta fase pode bloquear merges se workflow tiver bug inicial. Documentar como "next step" no SUMMARY.

2. **Pinar `superfly/flyctl-actions/setup-flyctl` em versão específica?**
   - What we know: Doc oficial Fly recomenda pin para produção; CONTEXT D-Claude-Discretion permite `@master`.
   - What's unclear: Tolerância do user para risco de breaking change em edge release.
   - Recommendation: Começar `@master` (simpler), criar issue/follow-up para pinar se houver incidente.

3. **Vercel auto-redirect www → apex já configurado?**
   - What we know: Vercel docs dizem que ao adicionar `www.` Vercel pergunta se quer redirect, e geralmente faz auto.
   - What's unclear: Comportamento exato precisa ser verificado no UI no momento de adicionar.
   - Recommendation: Plan deve incluir step explícito "verificar que `www.cyphronsec.com` redireciona para apex via 308 ou 301".

4. **Existe `package-lock.json` commitado em `frontend/`?**
   - What we know: `cache: 'npm'` requer lockfile presente.
   - What's unclear: gitignore pode estar excluindo (improvável mas possível).
   - Recommendation: Plan deve verificar `git ls-files frontend/package-lock.json` retorna o arquivo. Se faltar, adicionar como pré-step.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `flyctl` (local) | Gerar deploy token | ✓ (Fase 16) | latest (Windows install via PowerShell) | UI Fly.io dashboard → Tokens |
| `gh` CLI (local) | Adicionar GH Secret | ?  (não verificado) | — | Adicionar via Settings → Secrets na UI GitHub |
| GitHub Actions runner ubuntu-latest | CI/CD execution | ✓ (gratuito public/private com limites) | hosted | Self-hosted runner (não necessário) |
| Cloudflare DNS access | Adicionar A/CNAME records | ✓ (user tem conta, Fase 16 confirmou) | — | Mover DNS para outro provider (overkill) |
| Vercel dashboard access | Adicionar custom domain | ✓ (user já fez deploy frontend lá) | — | Vercel CLI `vercel domains add` |
| `curl` (local ou shell) | Smoke tests D-11 | ✓ (Windows tem via Git Bash) | qualquer | `wget` ou Postman |

**Missing dependencies with no fallback:** Nenhuma — toda infra está acessível.

**Missing dependencies with fallback:** `gh` CLI provavelmente não instalado (Windows). Fallback: GitHub UI.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | (1) Bash + curl para smoke tests; (2) GH Actions próprio para validar workflows; (3) `fly logs` + grep para validar release_command; (4) SQL query Supabase para validar BACK-07 |
| Config file | None — validação é manual + observabilidade nativa |
| Quick run command | `curl -fsS https://cyphronsec.com >/dev/null && curl -fsS https://api.cyphronsec.com/health` |
| Full suite command | Ver tabela "Phase Requirements → Test Map" abaixo |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FRONT-02 | `cyphronsec.com` resolve e serve frontend Cyphron | smoke | `curl -fsS https://cyphronsec.com \| grep -qi "cyphron"` | ✅ (manual) |
| FRONT-02 | `www.cyphronsec.com` redireciona para apex | smoke | `curl -sI https://www.cyphronsec.com \| grep -E "^(HTTP/2 30[18]\|location: https://cyphronsec.com)"` | ✅ (manual) |
| FRONT-02 | SSL cert válido emitido pela Vercel (Let's Encrypt) | smoke | `curl -vI https://cyphronsec.com 2>&1 \| grep -E "(subject:.*cyphron\|issuer.*Let's Encrypt)"` | ✅ (manual) |
| FRONT-03 | Frontend chama API correta (api.cyphronsec.com) | manual | DevTools Network tab → confirmar requests para `https://api.cyphronsec.com/*` | ❌ manual-only (browser) |
| CICD-01 | PR dispara workflow e mostra status | automated | Abrir PR de teste, verificar checks aparecem | ✅ (GH UI) |
| CICD-01 | Frontend lint falha bloqueia merge | automated | Push branch com erro eslint, esperar status fail | ✅ (GH UI) |
| CICD-01 | Backend ruff falha bloqueia merge | automated | Push branch com erro ruff, esperar status fail | ✅ (GH UI) |
| CICD-03 | Push to master deploya backend automaticamente | automated | Commit trivial em `backend/`, observar workflow run completar success | ✅ (GH UI + `fly status`) |
| CICD-03 | Concorrência sem cancel: 2 pushes seguidos = 1 deploy + 1 esperando | automated | 2 commits rápidos, observar workflow runs (segundo "queued") | ✅ (GH UI) |
| BACK-07 | Migration 018 roda no release_command | log-grep | `fly logs --no-tail -a cyphron-backend \| grep "018: Updated plans.stripe_price_id"` | ✅ |
| BACK-07 | `plans.stripe_price_id` populado em produção | sql | Supabase SQL Editor: `SELECT slug, stripe_price_id FROM plans WHERE slug='completo';` (não-NULL) | ✅ (Supabase UI) |
| BACK-07 (idempotência) | 2º deploy roda migration sem quebrar | log-grep | Após segundo deploy: log mostra mesma mensagem; SQL mostra mesmo valor | ✅ |
| D-02 (CORS) | Backend aceita Origin cyphronsec.com | curl | `curl -i -H "Origin: https://cyphronsec.com" -X OPTIONS https://api.cyphronsec.com/health \| grep "Access-Control-Allow-Origin: https://cyphronsec.com"` | ✅ |

### Sampling Rate

- **Per task commit:** Para tasks que tocam workflows ou backend, push para branch de teste e observar GH Actions UI.
- **Per wave merge:** Após PR principal mergir para master, rodar smoke tests D-11 (`curl` em frontend + backend) imediatamente.
- **Phase gate:** Antes de `/gsd-verify-work`, rodar **toda a tabela "Phase Requirements → Test Map"** manualmente, anotar resultados no SUMMARY.

### Wave 0 Gaps

- [ ] Criar `.github/workflows/` directory (não existe ainda)
- [ ] Verificar `frontend/package-lock.json` está commitado (necessário para cache npm)
- [ ] Confirmar `backend/requirements.txt` está atualizado (necessário para cache pip)
- [ ] Documentar como rodar smoke tests no Windows (Git Bash vs PowerShell `Invoke-WebRequest`)

*(Sem framework instalado a adicionar — toda validação é via tooling existente: curl, fly, supabase UI, GH UI)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V1 Architecture | yes | Defense in depth: CORS allowlist + Cloudflare WAF (api) + Vercel platform protections (frontend) |
| V2 Authentication | partial | `FLY_API_TOKEN` é credential — usar deploy token escopado (`fly tokens create deploy -a APP`), não auth token global [VERIFIED: fly.io docs] |
| V3 Session Management | no | Phase é infra, não session |
| V4 Access Control | yes | GitHub branch protection (deferida) restringe quem pode mergear; deploy token só pode deploy 1 app |
| V5 Input Validation | partial | CORS allow_origins é validação de input (Origin header) — usar lista exata, não regex genérica |
| V6 Cryptography | yes | TLS 1.2+ via Vercel/Let's Encrypt e Cloudflare/Fly — managed, não hand-roll |
| V7 Error Handling | yes | `generic_exception_handler` em `main.py` já retorna 500 genérico em prod (sem stack trace para client) — manter |
| V10 Malicious Code | yes | Pinar action versions evita supply chain attacks via tags reescritas. Status: `actions/*@v4` (pinado), `superfly/flyctl-actions/setup-flyctl@master` (não pinado, aceitar risco) |
| V14 Configuration | yes | Secrets em GitHub Secrets / Fly secrets, nunca em git. `STRIPE_PRICE_ID_COMPLETO` é Fly secret, não env var hardcoded. |

### Known Threat Patterns for {GitHub Actions + Fly + Vercel + Cloudflare DNS}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| `FLY_API_TOKEN` vazado em log/branch | Information Disclosure / Elevation of Privilege | Usar deploy token escopado (limite blast radius). Rotacionar imediatamente se vazar. GH Actions automaticamente mascara secrets em logs. |
| Action de terceiros comprometida (supply chain) | Tampering / Elevation of Privilege | Pinar versão (commit SHA ideal); para `superfly/flyctl-actions/setup-flyctl@master` aceitar risco baixo (Fly oficial, mas considerar pinar versão se incidente histórico) |
| CORS overly permissive (`allow_origins=["*"]`) | Information Disclosure | Lista explícita (D-02 já segue padrão); HARD-02 fechará para apenas cyphronsec.com após validação |
| DNS hijack do `cyphronsec.com` | Spoofing / Tampering | Cloudflare 2FA obrigatório na conta DNS; DNSSEC habilitado (verificar status Cloudflare) |
| Vercel project hijack | Tampering | Vercel 2FA obrigatório; review acessos de team membres regularmente |
| Migration acidentalmente destrutiva no release_command | Tampering / Denial of Service | `alembic upgrade head` é additive-only por convenção; revisar PRs com `op.drop_*` ou `op.alter_*` críticos |
| Push direto para master sem CI | (não aplicável até branch protection ON) | Deferido para Fase 18 (habilitar required status checks) |

## Sources

### Primary (HIGH confidence)
- Context7 `/actions/checkout` — versions v4/v5/v6 confirmadas
- Context7 `/actions/cache` — v5.0.3 latest
- [Fly.io: Continuous Deployment with GitHub Actions](https://fly.io/docs/launch/continuous-deployment-with-github-actions/) — workflow oficial, deploy token recommendation
- [Fly.io: Deploy from Monorepo](https://fly.io/docs/launch/monorepo/) — `--config backend/fly.toml` pattern
- [GitHub: superfly/flyctl-actions README](https://github.com/superfly/flyctl-actions) — setup-flyctl vs flyctl-actions
- [Vercel: Adding & Configuring a Custom Domain](https://vercel.com/docs/domains/working-with-domains/add-a-domain) — UI flow + DNS records
- [Vercel KB: Cloudflare with Vercel](https://vercel.com/kb/guide/cloudflare-with-vercel) — official "don't proxy" guidance
- [Vercel KB: A Record and CAA](https://vercel.com/kb/guide/a-record-and-caa-with-vercel) — IP Anycast por projeto, não hardcoded
- [Vercel: Deploying GitHub Projects](https://vercel.com/docs/git/vercel-for-github) — auto-deploy behavior em push
- [Vercel KB: Resolve err_too_many_redirects with Cloudflare](https://vercel.com/kb/guide/resolve-err-too-many-redirects-when-using-cloudflare-proxy-with-vercel) — proxy + Vercel = loop
- [GitHub Actions: setup-node monorepo cache](https://github.com/actions/setup-node/blob/main/docs/advanced-usage.md) — `cache-dependency-path` para subdir
- [GitHub: astral-sh/ruff-action](https://github.com/astral-sh/ruff-action) — `src:` parameter para subdir

### Secondary (MEDIUM confidence)
- [GitHub Changelog: setup-node monorepo support](https://github.blog/changelog/2021-09-07-github-actions-setup-node-supports-dependency-caching-for-projects-with-monorepo-and-pnpm-package-manager/) — histórico do feature
- [GitHub Docs: branch protection rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- Phase 16 `16-04-SUMMARY.md` — precedente de Cloudflare DNS, SSL Full mode, gotchas Fly

### Tertiary (LOW confidence)
- WebSearch results sobre versões "v6" das actions — citado mas validação manual recomendada antes de adotar v6 em workflows críticos. **Recomendação:** começar com v4 (pinned, conhecido), migrar quando necessário.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — todas action versions verificadas em Context7 ou docs oficiais
- Architecture: HIGH — patterns são canônicos (Vercel custom domain, Fly monorepo deploy)
- Pitfalls: HIGH — todos com fonte verificada (Vercel KB) ou precedente direto (Fase 16)
- Validation: HIGH — comandos curl/fly testáveis localmente

**Research date:** 2026-04-16
**Valid until:** 2026-05-16 (30 dias — infra mudanças são lentas; Vercel/Fly raramente mudam DNS recommendations)

---
*Phase: 17-frontend-deploy-ci-cd*
