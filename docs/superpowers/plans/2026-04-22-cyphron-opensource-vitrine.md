# CYPHRON → Open Source Vitrine — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publicar o repositório `cyphron` como vitrine profissional open source (B+): landing viva em `cyphronsec.com`, app fora do ar, GitHub público, infra paga desligada, zero risco de vazamento de segredos.

**Architecture:** Migração em 14 fases estritamente ordenadas (conforme spec). Landing page permanece no Vercel free. Backend/workers desligados na Fly. Rotas `/admin` e `/dashboard` saem do build de produção. Repo público no GitHub com README, Loom, LICENSE MIT. Nenhum dado real ou segredo válido no history.

**Tech Stack:** Git + `git filter-repo`, `gitleaks`, `trufflehog`, Vercel CLI, Fly.io CLI, Supabase CLI, Cloudflare Dashboard, React/Vite (frontend), Docker Compose (smoke test local).

**Spec base:** [`docs/superpowers/specs/2026-04-22-cyphron-opensource-vitrine-design.md`](../specs/2026-04-22-cyphron-opensource-vitrine-design.md)

**Princípios:**
- **Ordenação estrita** — pular/interleavar fases aumenta risco de exposição. A spec é explícita.
- **Testabilidade** — a maioria das tarefas é operacional (config, rotação, tear-down). Onde TDD faz sentido (frontend, docker compose local), aplicar. Onde não, usar *verification steps* com critério de sucesso objetivo.
- **Commits frequentes** — cada fase fecha com commit + push. Operações destrutivas (`filter-repo`, tear-down) fazem em branch/clone separado primeiro.
- **Fallback explícito** — History rewrite tem escape hatch (fresh squash) se `filter-repo` produzir resíduo.

**Estimativa de esforço:** 3–5 dias corridos, considerando 6–7h/dia disponíveis (mas com blocos de espera inevitáveis em fases de rotação de credenciais e QA pós-publicação).

---

## Mapa de arquivos afetados

**Criar:**
- `LICENSE` — MIT license
- `SECURITY.md` — política de report (repo é portfolio)
- `CONTRIBUTING.md` — política de não-contribuição
- `CODEOWNERS` — @haporfirio only
- `README.md` (reescrever do zero em inglês)
- `scripts/scan-secrets.sh` — wrapper rodando gitleaks + trufflehog
- `.secrets-rotation.md` (local, gitignored) — checklist de rotação
- `scrub-terms.txt` (local, gitignored) — lista de termos pro sweep

**Modificar:**
- `frontend/src/App.tsx` ou router principal — remover rotas `/admin/*`, `/dashboard/*`
- `frontend/src/components/landing/Hero.tsx` (e outros CTA components) — CTAs "Login"/"Sign up" → "View on GitHub"
- `frontend/vite.config.ts` — confirmar que rotas removidas não são incluídas no build
- `.env.example` — atualizar placeholders conforme secrets rotacionados
- `.gitignore` — adicionar `scrub-terms.txt`, `.secrets-rotation.md`, outros locais
- `docker-compose.yml` / `docker-compose.dev.yml` — garantir que sobem com só `.env.example`
- `.planning/**/*.md` — scrub de referências pessoais
- Arquivo de seeds (backend) — substituir dados reais por sintéticos

**Remover:**
- Arquivos de deploy da Fly/Supabase/Upstash que contenham secrets hardcoded (mesmo vazio ou placeholder) — validar

**Não tocar:**
- `backend/` core logic — expõe como está, é evidência de skill
- `.planning/phases/` structure — só conteúdo, estrutura preserva narrativa SDLC

---

## Fase 0 — Baseline e pré-requisitos

**Objetivo:** Working tree limpa, tag de baseline, mirror clone pronto pra operações destrutivas.

### Task 0.1: Limpar working tree atual

**Files:**
- Modify: `.gitignore` (se necessário)

- [ ] **Step 1:** Rodar `git status` e identificar arquivos em working tree atual (há deletions e modifications pendentes da sessão anterior)
- [ ] **Step 2:** Decidir por arquivo: commitar, stashar ou descartar. Critério — se a mudança é relevante pro trabalho, commitar; se é ruído, descartar com `git checkout --` ou remover arquivos órfãos
- [ ] **Step 3:** Rodar `git status` de novo. Expected: `nothing to commit, working tree clean`
- [ ] **Step 4:** Commit qualquer cleanup necessário + push

### Task 0.2: Criar tag de baseline

- [ ] **Step 1:** Rodar `git tag pre-oss-migration-baseline` no commit atual de master
- [ ] **Step 2:** Push da tag: `git push origin pre-oss-migration-baseline`
- [ ] **Step 3:** Verificar no GitHub que a tag apareceu — serve como ponto de retorno se algo der errado nas fases destrutivas

### Task 0.3: Criar mirror clone pra operações destrutivas

**Files:**
- Create: `../cyphron-mirror/` (fora do repo principal)

- [ ] **Step 1:** `cd ..` e rodar `git clone --mirror https://github.com/haporfirio/cyphron.git cyphron-mirror`
- [ ] **Step 2:** Verificar que `cyphron-mirror/` existe com estrutura de bare repo (pasta `refs/`, `objects/`, etc.)
- [ ] **Step 3:** Esse clone será usado nas Tasks de `filter-repo`. Documentar path no `.secrets-rotation.md` local

### Task 0.4: Batch update do .gitignore

**Files:**
- Modify: `.gitignore`

Antes de instalar ferramentas e criar arquivos locais, adicionar em um único commit todas as entradas que serão necessárias nas próximas fases. Reduz churn.

- [ ] **Step 1:** Abrir `.gitignore` e adicionar as seguintes entradas em um bloco só:

```
# OSS migration — local-only files, never committed
scrub-terms.txt
scrub-findings.txt
.secrets-rotation.md
gitleaks-report.json
trufflehog-report.json
```

- [ ] **Step 2:** Commit: `chore(gitignore): ignore OSS-migration local artifacts`
- [ ] **Step 3:** Push

### Task 0.5: Instalar ferramentas de scan

- [ ] **Step 1:** Verificar se `gitleaks` está instalado: `gitleaks version`. Se não, instalar (Windows: `scoop install gitleaks` ou baixar release do GitHub)
- [ ] **Step 2:** Verificar `trufflehog`: `trufflehog --version`. Se não, instalar (Windows: `scoop install trufflehog` ou baixar release)
- [ ] **Step 3:** Verificar `git filter-repo`: `git filter-repo --version`. Instalar via `pip install git-filter-repo` se ausente
- [ ] **Step 4:** Criar `scripts/scan-secrets.sh` wrapping ambos scans — será usado várias vezes:

```bash
#!/usr/bin/env bash
set -e
echo "=== gitleaks (full history) ==="
gitleaks detect --source . --log-opts="--all" --report-path=gitleaks-report.json || true
echo ""
echo "=== trufflehog (only verified) ==="
trufflehog git file://. --only-verified --json > trufflehog-report.json || true
echo ""
echo "Reports saved to gitleaks-report.json and trufflehog-report.json"
```

- [ ] **Step 5:** Adicionar `gitleaks-report.json` e `trufflehog-report.json` ao `.gitignore`
- [ ] **Step 6:** `chmod +x scripts/scan-secrets.sh`; commit + push

---

## Fase 1 — Secret rotation completa

**Objetivo:** TODAS as credenciais rotacionadas na origem. Valores antigos não funcionam mais, mesmo se vazarem.

### Task 1.1: Criar checklist de rotação local

**Files:**
- Create: `.secrets-rotation.md` (já gitignored via Task 0.4)

- [ ] **Step 1:** Criar o arquivo com checklist inicial:

```markdown
# Secret Rotation Checklist — 2026-04-22

Marcar cada item como [x] apenas quando rotacionado E validado no serviço.

## Credenciais
- [ ] Stripe — secret key, publishable key, webhook signing secret
- [ ] Supabase — service role key, anon key, DB password
- [ ] Gmail SMTP — App Password
- [ ] Upstash Redis — REST URL + token
- [ ] Cloudflare — API token global, CF Access client secret, Turnstile secret
- [ ] Fly.io — personal access token, app secrets (FLY_API_TOKEN)
- [ ] Sentry — DSN, auth token
- [ ] Better Stack — source token, heartbeat URLs
- [ ] NVD API key
- [ ] JWT_SECRET backend
```

- [ ] **Step 3:** Commit nada (arquivo é local). Continuar pras tarefas de rotação em paralelo se possível

### Task 1.2: Rotacionar Stripe

- [ ] **Step 1:** Dashboard Stripe → Developers → API keys → Roll secret key
- [ ] **Step 2:** Roll publishable key (pk_live_*)
- [ ] **Step 3:** Webhook endpoints → regenerate signing secret do endpoint ativo
- [ ] **Step 4:** Atualizar valores localmente em `.env` se ainda rodando dev local (não commitar)
- [ ] **Step 5:** Marcar `.secrets-rotation.md` com [x] Stripe

### Task 1.3: Rotacionar Supabase

- [ ] **Step 1:** Supabase Dashboard → Project Settings → API → Generate new anon key
- [ ] **Step 2:** Reset service role key
- [ ] **Step 3:** Database → reset password
- [ ] **Step 4:** Atualizar `.env` local com novos valores
- [ ] **Step 5:** Marcar checklist [x] Supabase

### Task 1.4: Rotacionar Gmail SMTP

- [ ] **Step 1:** Google Account → Security → App passwords → Revogar App Password atual do Cyphron
- [ ] **Step 2:** Gerar nova (se ainda necessária pra dev local)
- [ ] **Step 3:** Marcar checklist [x] Gmail SMTP

### Task 1.5: Rotacionar Upstash

- [ ] **Step 1:** Upstash Console → Redis DB → Settings → Rotate REST tokens
- [ ] **Step 2:** Marcar checklist [x] Upstash

### Task 1.6: Rotacionar Cloudflare

- [ ] **Step 1:** CF Dashboard → My Profile → API Tokens → revogar tokens atuais do projeto Cyphron
- [ ] **Step 2:** Zero Trust → Access → Applications → regenerate client secret da aplicação `/admin`
- [ ] **Step 3:** Turnstile → regenerate secret key do widget em uso
- [ ] **Step 4:** Marcar checklist [x] Cloudflare

### Task 1.7: Rotacionar Fly.io

- [ ] **Step 1:** `fly auth logout` + `fly auth login` (invalida token local antigo)
- [ ] **Step 2:** Dashboard Fly → Access Tokens → revogar tokens antigos
- [ ] **Step 3:** `fly secrets list -a <app>` — revisar. `fly secrets unset <KEY> -a <app>` e `fly secrets set <KEY>=<new-val> -a <app>` para cada segredo da app
- [ ] **Step 4:** Marcar [x] Fly.io

### Task 1.8: Rotacionar Sentry

- [ ] **Step 1:** Sentry → Settings → Projects → cyphron → Client Keys (DSN) → create new, revoke old
- [ ] **Step 2:** User settings → Auth Tokens → revogar
- [ ] **Step 3:** Marcar [x] Sentry

### Task 1.9: Rotacionar Better Stack

- [ ] **Step 1:** Better Stack → Sources → rotate source tokens
- [ ] **Step 2:** Heartbeats → rotate URLs
- [ ] **Step 3:** Marcar [x] Better Stack

### Task 1.10: Rotacionar NVD API key

- [ ] **Step 1:** NVD Portal → request new API key (deprecar antiga via suporte se necessário)
- [ ] **Step 2:** Marcar [x] NVD

### Task 1.11: Rotacionar JWT_SECRET backend

- [ ] **Step 1:** Gerar novo secret forte: `openssl rand -hex 32`
- [ ] **Step 2:** Atualizar `.env` local
- [ ] **Step 3:** Marcar [x] JWT_SECRET

### Task 1.12: Verificar checklist 100%

- [ ] **Step 1:** Revisar `.secrets-rotation.md` — TODAS linhas marcadas
- [ ] **Step 2:** **Bloqueio:** Não avançar para Fase 2 enquanto algum item estiver em aberto

---

## Fase 2 — Scan e history rewrite

**Objetivo:** History sem secrets válidos nem inválidos. Usar mirror clone pra força destrutiva segura.

### Task 2.1: Scan inicial na history atual

- [ ] **Step 1:** No repo principal, rodar `bash scripts/scan-secrets.sh`
- [ ] **Step 2:** Abrir `gitleaks-report.json` e `trufflehog-report.json`. Listar todos os findings em `.secrets-rotation.md` → seção "Findings"
- [ ] **Step 3:** Para cada finding, confirmar que já foi rotacionado na Fase 1. Se apareceu algum secret que não estava no checklist original, rotacionar agora e atualizar checklist

### Task 2.2: Rodar filter-repo no mirror

**Files:**
- Modify (no mirror): history inteira

- [ ] **Step 1:** `cd ../cyphron-mirror`
- [ ] **Step 2:** Identificar paths/padrões a purgar. Típico: `**/.env`, `**/secrets.json`, `**/*-secrets.yml`. Consultar `gitleaks-report.json` pros paths exatos
- [ ] **Step 3:** Criar `../replace-list.txt` com literais a substituir (valores de secrets específicos encontrados):

```
old_stripe_key==>REMOVED_STRIPE_KEY
old_supabase_service_role==>REMOVED_SUPABASE_KEY
```

- [ ] **Step 4:** Rodar: `git filter-repo --replace-text ../replace-list.txt --force`
- [ ] **Step 5:** Adicionalmente, se há arquivos inteiros que nunca deveriam ter existido: `git filter-repo --invert-paths --path .env --path .env.production --force`

### Task 2.3: Validar mirror pós-filter

- [ ] **Step 1:** Ainda em `cyphron-mirror/`: rodar `git log --oneline | head -20`. Verificar que commits recentes ainda existem com mensagens preservadas
- [ ] **Step 2:** Rodar `bash ../cyphron/scripts/scan-secrets.sh` (adaptar path). Expected: zero findings HIGH/CRITICAL
- [ ] **Step 3:** Se scan ainda reporta findings verified: avaliar se é falso positivo ou se precisa outra rodada de filter-repo com novos patterns
- [ ] **Step 4:** Se `git log` ficou quebrado OU scan persiste com findings verified: abortar filter-repo path e partir pro escape hatch (Task 2.5)

### Task 2.4: (Caminho default) Force-push do mirror

- [ ] **Step 1:** Confirmar que Task 2.3 saiu limpa
- [ ] **Step 2:** `cd cyphron-mirror && git push --force --all origin`
- [ ] **Step 3:** `git push --force --tags origin`
- [ ] **Step 4:** No GitHub, verificar que history reflete o rewrite (hashes mudaram, mas mensagens e estrutura preservadas)
- [ ] **Step 5:** **ANTES do reset** — no repo principal (`cyphron/`), rodar `git stash push -u -m "pre-rewrite-sync"` pra proteger qualquer mudança não-commitada
- [ ] **Step 6:** No repo principal: `git fetch origin` e `git reset --hard origin/master`
- [ ] **Step 7:** Se precisar recuperar trabalho stashado: `git stash list` + `git stash pop` (atenção: stash foi feito ANTES da history rewrite; reapplicar pode gerar conflitos; usar com cautela)

### Task 2.5: (Escape hatch) Fresh squash — EXECUTAR SOMENTE SE 2.3 FALHOU

- [ ] **Step 1:** Documentar em `.secrets-rotation.md` por que filter-repo falhou
- [ ] **Step 2:** Criar repo novo local: `git init cyphron-fresh && cp -r cyphron/* cyphron-fresh/ && cp -r cyphron/.github cyphron-fresh/` (excluir `.git`)
- [ ] **Step 3:** `cd cyphron-fresh && git add . && git commit -m "initial public release"`
- [ ] **Step 4:** Rodar scan de novo no fresh repo. Expected: limpo
- [ ] **Step 5:** Decisão sobre GitHub: renomear repo atual pra `cyphron-archive-private` e push do fresh como `cyphron`? OU force-push --root? Optar pelo primeiro — menos destrutivo, preserva analytics do repo original
- [ ] **Step 6:** Este caminho PERDE a narrativa dos 19 phases. Aceitar como custo.

### Task 2.6: Commit de cleanup no main repo

- [ ] **Step 1:** Rodar `bash scripts/scan-secrets.sh` uma vez no repo local pós-sync
- [ ] **Step 2:** Expected: zero findings verified
- [ ] **Step 3:** Se passou, commit `.gitignore` atualizado (se mudou) + push

---

## Fase 3 — Scrub de `.planning/`

**Objetivo:** Remover referências pessoais sem perder valor técnico dos docs de SDLC.

### Task 3.1: Criar scrub-terms.txt local

**Files:**
- Create: `scrub-terms.txt` (já gitignored via Task 0.4)

- [ ] **Step 1:** Criar o arquivo com termos a procurar. Exemplo:

```
[ex-partner]
[FIAP mentor]
[accelerator program]
Bluehost
[redacted-email]
+55
11.
```

*(Linhas com nomes, emails de terceiros, CNPJs reais, telefones — formato um termo por linha ou regex simples pra grep.)*

### Task 3.2: Sweep automatizado

- [ ] **Step 1:** Rodar `grep -rni -f scrub-terms.txt .planning/ > scrub-findings.txt`
- [ ] **Step 2:** Adicionar `scrub-findings.txt` ao `.gitignore`
- [ ] **Step 3:** Revisar o arquivo — listar número de ocorrências por termo

### Task 3.3: Substituições programáticas

- [ ] **Step 1:** Pra cada termo do scrub-terms.txt, rodar substituição controlada. Ex:
```bash
grep -rl "[ex-partner]" .planning/ | xargs sed -i 's/[ex-partner]/[ex-partner]/g'
```
- [ ] **Step 2:** Mapear substituições:
  - `[ex-partner]` → `[ex-partner]`
  - `[FIAP mentor]` → `[FIAP mentor]`
  - `[accelerator program]` → `[accelerator program]`
  - `Bluehost` → `[hosting vendor]`
  - Emails pessoais → `[redacted-email]`
  - CNPJs / telefones reais → `[redacted-id]`
- [ ] **Step 3:** Sobre `[FIAP mentor]`: **decisão travada** — substituir por `[FIAP mentor]`. Razão: regra da spec é "Henrique é o único nome próprio preservado". Citar [FIAP mentor] pode ser feito em post de LinkedIn separado (com consentimento explícito dele), não no repo público. Sem decisão adiada.
- [ ] **Step 4:** Rodar grep novamente pra confirmar que termos foram substituídos

### Task 3.4: Review manual de arquivos de alto sinal

Arquivos alvo: phase `CONTEXT.md`, `AUDIT.md`, `RETRO.md`, `DECISIONS.md`, `RESEARCH.md`.

- [ ] **Step 1:** Listar todos esses arquivos: `find .planning/ -iname '*CONTEXT*' -o -iname '*AUDIT*' -o -iname '*RETRO*' -o -iname '*DECISIONS*' -o -iname '*RESEARCH*'`
- [ ] **Step 2:** Abrir cada um e ler integralmente. Procurar:
  - Nomes próprios não listados no scrub-terms.txt
  - Relatos de conversas privadas
  - URLs internas com tokens
  - Valores monetários associados a pessoas físicas
- [ ] **Step 3:** Editar manualmente conforme necessário
- [ ] **Step 4:** Commit incremental: `chore(.planning): scrub pass 1 — automated sweep`

### Task 3.5: Spot-check 10%

- [ ] **Step 1:** Contar total de arquivos markdown em `.planning/`: `find .planning/ -name '*.md' | wc -l`
- [ ] **Step 2:** Calcular 10% (arredondar pra cima). Usar `find .planning/ -name '*.md' | shuf -n <N>` pra amostrar aleatoriamente
- [ ] **Step 3:** Ler integralmente cada arquivo da amostra. Qualquer nova referência pessoal encontrada: adicionar ao scrub-terms.txt e re-rodar Task 3.3 segmentado
- [ ] **Step 4:** Commit final: `chore(.planning): scrub spot-check + manual fixes`
- [ ] **Step 5:** Push

---

## Fase 4 — Frontend: remover rotas de app

**Objetivo:** Build de produção não serve `/admin/*` nem `/dashboard/*`. CTAs da landing apontam pro GitHub.

### Task 4.1: Mapear router atual

**Files:**
- Read: `frontend/src/App.tsx`, `frontend/src/main.tsx`, `frontend/src/router.tsx` (qualquer que defina rotas)

- [ ] **Step 1:** Abrir arquivo de router do frontend. Listar TODAS rotas definidas
- [ ] **Step 2:** Identificar rotas que pertencem a: landing (preservar), admin (remover), dashboard cliente (remover)
- [ ] **Step 3:** Documentar lista de rotas a remover em comentário temporário no topo do arquivo de router

### Task 4.2: Remover rotas de admin e dashboard do router

**Files:**
- Modify: arquivo de router principal

- [ ] **Step 1:** Comentar (não apagar ainda) todas rotas `/admin/*` e `/dashboard/*`
- [ ] **Step 2:** Build local: `cd frontend && npm run build`
- [ ] **Step 3:** Expected: build sucesso, sem erros de import órfão
- [ ] **Step 4:** Se build falhar por imports: identificar dependências (layouts, guards, shared components) que ficam órfãos e decidir:
  - Se só serviam admin/dashboard: não remover do código-fonte (portfolio preserva), só garantir que não entram no bundle de prod
  - Se são usados pela landing também: manter intactos
- [ ] **Step 5:** Remover definitivamente as rotas comentadas (agora com certeza de que build passa)

### Task 4.3: Catch-all 404 pra rotas removidas

**Files:**
- Modify: router

- [ ] **Step 1:** Adicionar rota `*` no final do switch com componente 404 simples apontando pra GitHub
- [ ] **Step 2:** Componente 404 minimo: "This route is part of the Cyphron app, which is no longer deployed. See the code on [GitHub](https://github.com/haporfirio/cyphron)."
- [ ] **Step 3:** Build + preview local: `npm run build && npm run preview`
- [ ] **Step 4:** Testar manualmente em browser: `localhost:4173/admin/login` → renderiza 404 com link. Landing `/` funciona normal

### Task 4.4: Reescrever CTAs da landing

**Files:**
- Modify: `frontend/src/components/landing/Hero.tsx`, outros CTA components

- [ ] **Step 1:** Grep por "Login", "Sign up", "Start free", "Começar grátis" em `frontend/src/components/landing/`
- [ ] **Step 2:** Para cada CTA encontrado, decidir:
  - Botão primário da Hero → "View on GitHub" (link externo `https://github.com/haporfirio/cyphron`)
  - Botão secundário → "Watch demo" (link pro Loom — placeholder até Fase 8)
  - CTAs inline (meio da página) → "See the code"
- [ ] **Step 3:** Atualizar hrefs pra URLs externas. Adicionar `rel="noopener noreferrer" target="_blank"` onde apropriado
- [ ] **Step 4:** Build + preview: clicar em cada CTA e confirmar destino correto

### Task 4.5: Commit frontend changes

- [ ] **Step 1:** `git add frontend/`
- [ ] **Step 2:** Commit: `feat(frontend): strip admin/dashboard routes, redirect CTAs to GitHub`
- [ ] **Step 3:** Push

---

## Fase 5 — Seeds, fixtures e dados sintéticos

**Objetivo:** Zero dado real de terceiro em qualquer arquivo commitado.

### Task 5.1: Audit de seeds do backend

**Files:**
- Read: `backend/**/seeds.py`, `backend/**/fixtures/*`, `backend/**/conftest.py`

- [ ] **Step 1:** Listar arquivos de seed: `find backend -iname '*seed*' -o -iname '*fixture*'`
- [ ] **Step 2:** Grep por patterns suspeitos dentro deles:
  - CPFs/CNPJs reais: `grep -rE '[0-9]{2}\.[0-9]{3}\.[0-9]{3}\/[0-9]{4}-[0-9]{2}' backend/`
  - Emails não-exemplo: `grep -rE '@(?!example\.com|test\.com|localhost)' backend/seeds backend/fixtures 2>/dev/null`

### Task 5.2: Substituir por dados sintéticos

- [ ] **Step 1:** Usar Faker ou literais claramente fake:
  - Emails → `test-user-{i}@example.com`
  - Nomes → `Test Client A`, `Demo Company LLC`
  - CNPJs → `00.000.000/0000-00` (inválido intencional) ou usar gerador
- [ ] **Step 2:** Rodar tests do backend pra garantir que mudanças não quebraram nada: `cd backend && pytest`
- [ ] **Step 3:** Commit: `chore(seeds): replace real data with synthetic fixtures`

---

## Fase 6 — Governance docs

**Objetivo:** LICENSE, SECURITY.md, CONTRIBUTING.md, CODEOWNERS no repo.

### Task 6.1: LICENSE (MIT)

**Files:**
- Create: `LICENSE`

- [ ] **Step 1:** Criar arquivo com texto MIT padrão, copyright `2024-2026 Henrique Almeida Porfirio`
- [ ] **Step 2:** Verificar ano: se primeiro commit do repo foi em 2024 ou 2025, ajustar range
- [ ] **Step 3:** Commit: `chore: add MIT license`

### Task 6.2: SECURITY.md

**Files:**
- Create: `SECURITY.md`

- [ ] **Step 1:** Conteúdo:

```markdown
# Security Policy

This repository is a portfolio artifact. The Cyphron app is no longer deployed or maintained as a commercial product.

## Reporting a Vulnerability

If you find a security issue in the code, please open a GitHub issue titled `SECURITY: <short description>`. There is no SLA, response time commitment, or bounty program.

For issues involving leaked credentials or personal data that should not be in the repository, contact the maintainer directly via GitHub profile email: see [@haporfirio](https://github.com/haporfirio).

## Scope

Accepted findings are informational only. Do not expect fixes unless the issue represents an active leak of real data.
```

- [ ] **Step 2:** Commit: `chore: add SECURITY.md`

### Task 6.3: CONTRIBUTING.md

**Files:**
- Create: `CONTRIBUTING.md`

- [ ] **Step 1:** Conteúdo curto e honesto:

```markdown
# Contributing

This repository is a **portfolio artifact**. It is not accepting contributions.

If you want to use parts of the code, fork it — the license (MIT) allows that. If you want to discuss the project, open an issue; replies are best-effort.

There is no roadmap, no backlog, no release cycle.
```

- [ ] **Step 2:** Commit: `chore: add CONTRIBUTING.md`

### Task 6.4: CODEOWNERS

**Files:**
- Create: `.github/CODEOWNERS`

- [ ] **Step 1:** Conteúdo:
```
* @haporfirio
```
- [ ] **Step 2:** Commit: `chore: add CODEOWNERS`

### Task 6.5: .env.example sanity check

**Files:**
- Modify: `.env.example` (backend e frontend)

- [ ] **Step 1:** Abrir `.env.example` (root ou subpastas) e garantir que todas envs referenciadas no código têm placeholder no `.env.example`
- [ ] **Step 2:** Placeholders devem ser claramente falsos: `STRIPE_SECRET_KEY=sk_test_placeholder`, `SUPABASE_URL=https://your-project.supabase.co`
- [ ] **Step 3:** Sem valores válidos, mesmo de "desenvolvimento"
- [ ] **Step 4:** Commit: `chore(env): ensure .env.example has placeholders for every required var`

---

## Fase 7 — README em inglês

**Objetivo:** README forte, honesto, que um recrutador Jr/estágio leia em 3min e queira clicar no Loom.

### Task 7.1: Outline do README

**Files:**
- Create/Replace: `README.md` (root)

- [ ] **Step 1:** Criar esqueleto com seções da spec (9 seções):

```markdown
# Cyphron

> Automated CVE surveillance & alerting platform for small IT service providers. Built solo, end-to-end, as a commercial attempt; now open-sourced as a portfolio artifact.

## Why this exists / Why it's open source now
TODO

## What it does
TODO

## Architecture
TODO

## Security posture
TODO

## How to run locally
TODO

## Project planning artifacts
TODO

## License
MIT — see [LICENSE](./LICENSE).

## Status
No longer maintained commercially. Portfolio artifact.
```

- [ ] **Step 2:** Commit o skeleton: `docs(readme): initial outline`

### Task 7.2: Preencher "Why" e "What it does"

- [ ] **Step 1:** "Why": 3-4 parágrafos. Começa com o pivot — "I built this as a solo attempt to commercialize an automated CVE surveillance tool for Brazilian small IT providers. Eighteen months in, I decided the bet wasn't aligned with my career goals — so I open-sourced it." Segue explicando o que se aprende abrindo
- [ ] **Step 2:** "What it does": bullet list de ~6 features concretas (CVE matching por cliente, alertas por email com cooldown, admin panel com billing, dashboard do cliente com wizard, Stripe integration, Cloudflare Access gating)
- [ ] **Step 3:** Incluir screenshot da landing como primeira imagem. Placeholder até Fase 8 pro vídeo
- [ ] **Step 4:** Commit: `docs(readme): why + what it does`

### Task 7.3: Preencher "Architecture"

- [ ] **Step 1:** Diagrama ASCII simples:

```
┌──────────┐       ┌──────────────┐       ┌─────────────┐
│  React   │ HTTPS │  FastAPI     │  SQL  │  Supabase   │
│  (Vite)  ├──────▶│  (async)     ├──────▶│  Postgres   │
└──────────┘       └──────┬───────┘       └─────────────┘
                          │
                          │ tasks
                          ▼
                   ┌──────────────┐       ┌─────────────┐
                   │  Celery      │       │  Upstash    │
                   │  workers     │◀─────▶│  Redis      │
                   └──────┬───────┘       └─────────────┘
                          │
                          │ CVE feeds
                          ▼
                   ┌──────────────┐
                   │  NVD API     │
                   └──────────────┘
```

- [ ] **Step 2:** Stack breakdown (bullet): React 18 + TypeScript + Vite / FastAPI + Python 3.11 / Postgres via Supabase / Redis via Upstash / Celery / Cloudflare Access + Turnstile / Fly.io (backend deploy) + Vercel (frontend deploy) / Sentry + Better Stack
- [ ] **Step 3:** Commit: `docs(readme): architecture section`

### Task 7.4: Preencher "Security posture" (seção gold)

- [ ] **Step 1:** Esta é a seção que AppSec hiring manager vai ler. 5 sub-seções:
  - **Authentication & authorization** — JWT para clientes, admin tem dual-layer (CF Access + JWT), audit log de ações sensíveis
  - **Secrets management** — todos via env vars + Fly secrets; `.env.example` nunca contém valores reais; rotação documentada
  - **Threat modeling** — cada phase (em `.planning/`) fez threat modeling dedicado; STRIDE-style; citar 2-3 exemplos (ex: "email cooldown to prevent alert flooding / DoS amplification")
  - **Dependency scanning** — `npm audit` + `pip-audit` em CI; Dependabot ativo
  - **SAST / secret scanning** — gitleaks + trufflehog em history; GitHub secret scanning ativo no repo público
- [ ] **Step 2:** Fechar a seção com nota: "This project was built with security reviewed at every phase of the SDLC — see `.planning/phases/*/SECURITY.md`"
- [ ] **Step 3:** Commit: `docs(readme): security posture section`

### Task 7.5: Preencher "How to run locally"

- [ ] **Step 1:** Comandos copiáveis:

```bash
git clone https://github.com/haporfirio/cyphron.git
cd cyphron
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
docker compose up --build
```

- [ ] **Step 2:** Nota explicando: "The backend uses Supabase for persistence — the local docker-compose runs a local Postgres instead. See `docker-compose.yml` for the local stack."
- [ ] **Step 3:** Links pra endpoints: frontend em `:5173`, backend em `:8080`
- [ ] **Step 4:** Commit: `docs(readme): how to run locally`

### Task 7.6: Preencher ".planning/" section

- [ ] **Step 1:** Sub-seção explicando a pasta:

```markdown
## Project planning artifacts

This repository includes the full `.planning/` directory used during development — 19 phases of specs, research, plans, audits, retros, and decision logs. It's unusually transparent for a public repo, intentionally: the SDLC narrative is part of the portfolio value.

Recommended reading order for a technical reviewer:
- `.planning/phases/01-*/CONTEXT.md` — project genesis
- `.planning/phases/05-*/` — CVE matching engine (core technical challenge)
- `.planning/phases/14-*/` — post-MVP completeness pass
- `.planning/phases/19-*/RETRO.md` — what I'd do differently
```

- [ ] **Step 2:** Ajustar phase numbers conforme estrutura real do repo
- [ ] **Step 3:** Commit: `docs(readme): planning artifacts section`

### Task 7.7: README self-check

- [ ] **Step 1:** Checklist estruturado — ler o README inteiro e confirmar:
  - [ ] One-liner é claro sem contexto prévio
  - [ ] Pivot narrative é honesta, sem overclaim ("this is the best SaaS ever") nem underclaim ("this is just a toy")
  - [ ] Architecture diagram é legível em ASCII sem contexto técnico adicional
  - [ ] Security posture cobre os 5 eixos (auth, secrets, threat modeling, dep scanning, SAST)
  - [ ] "How to run locally" é reproduzível num clone limpo (validação real em Fase 9)
  - [ ] Status section não deixa dúvida de que não há manutenção
  - [ ] Nenhum typo óbvio
  - [ ] Inglês idiomático (não machine-translation)
- [ ] **Step 2:** Corrigir qualquer item não atendido
- [ ] **Step 3:** Commit: `docs(readme): self-check pass`

### Task 7.8: README review via code-reviewer agent

- [ ] **Step 1:** Dispatch `superpowers:code-reviewer` agent com prompt:

> Review the README.md at the root of this repository. Target audience: a junior/entry-level cybersecurity recruiter or hiring manager who will spend 3 minutes on it. Check: technical clarity, gaps an AppSec hiring manager would notice, overclaim/underclaim, section cohesion, idiomatic English, typos. Return findings classified HIGH / MEDIUM / LOW with line references.

- [ ] **Step 2:** Aplicar todos findings HIGH. Aplicar MEDIUM seletivamente (julgamento). LOW ignorar se não adicionar valor
- [ ] **Step 3:** Re-dispatch reviewer após fixes. Expected: zero findings HIGH abertos
- [ ] **Step 4:** Commit final: `docs(readme): address code-reviewer findings`
- [ ] **Step 5:** Push

---

## Fase 8 — Loom recording

**Objetivo:** Vídeo de 3 min embedado no README.

### Task 8.1: Preparar ambiente local pra gravar

- [ ] **Step 1:** Subir stack local: `docker compose up`
- [ ] **Step 2:** Rodar seeds se ainda não populou: script de seed do backend
- [ ] **Step 3:** Confirmar dados sintéticos (Test Client A, etc.) aparecem no admin
- [ ] **Step 4:** Criar conta admin local via script ou fixture

### Task 8.2: Gravar Loom

Roteiro (3 min):
- 0:00–0:30 — Landing page. Falar: what Cyphron was, why you're showing it
- 0:30–1:30 — Admin panel: criar client, configurar CVEs-of-interest, ver dashboard admin
- 1:30–2:30 — Dashboard do cliente: wizard de onboarding, CVE feed, settings
- 2:30–3:00 — Fechar: "This is open source now as a portfolio artifact — link to GitHub"

- [ ] **Step 1:** Gravar no Loom com webcam + screen share
- [ ] **Step 2:** Re-gravar se passar 3:30 ou se algo quebrar ao vivo
- [ ] **Step 3:** Copiar URL pública do Loom
- [ ] **Step 4:** Atualizar README.md substituindo placeholder de vídeo pela URL real:

```markdown
## What it does

[![Cyphron demo video (3min)](docs/loom-thumbnail.png)](<loom-url>)
```

- [ ] **Step 5:** Commit: `docs(readme): embed Loom demo video`

---

## Fase 9 — Smoke test local em clone limpo

**Objetivo:** `docker compose up` funciona num clone limpo usando só `.env.example`.

### Task 9.1: Clone limpo em diretório novo

- [ ] **Step 1:** `cd /tmp && git clone https://github.com/haporfirio/cyphron.git cyphron-smoke-test`
- [ ] **Step 2:** `cd cyphron-smoke-test`
- [ ] **Step 3:** `cp backend/.env.example backend/.env`
- [ ] **Step 4:** `cp frontend/.env.example frontend/.env`
- [ ] **Step 5:** `docker compose up --build`
- [ ] **Step 6:** Expected: containers sobem; frontend em `localhost:5173`; backend em `localhost:8080`
- [ ] **Step 7:** Abrir `localhost:5173` em browser — landing carrega

### Task 9.2: Fix anything broken

- [ ] **Step 1:** Se qualquer container crasha ou landing não carrega: investigar logs, ajustar `.env.example`, `docker-compose.yml` ou código
- [ ] **Step 2:** Re-testar até passar clean
- [ ] **Step 3:** Commit eventuais fixes no repo principal (não no `/tmp/cyphron-smoke-test`)
- [ ] **Step 4:** Push

---

## Fase 10 — Tear-down de infra paga

**Objetivo:** Parar billing recorrente. Só domínio continua pago (~R$5/mês).

### Task 10.1: Tear-down Fly.io

- [ ] **Step 1:** Listar apps: `fly apps list`
- [ ] **Step 2:** Pra cada app do Cyphron (backend, worker): `fly apps destroy <app-name>`
- [ ] **Step 3:** Verificar no dashboard que billing ficou em zero
- [ ] **Step 4:** Cancelar subscription Fly se não tiver outras apps

### Task 10.2: Degradar Supabase

- [ ] **Step 1:** Supabase Dashboard → Project Settings → Billing → Downgrade to Free
- [ ] **Step 2:** Verificar que databases ficam em Free tier sem gatilho de billing
- [ ] **Step 3:** Alternativa: deletar o projeto inteiro se não precisa do DB pra nada mais (o repo local tem código; DB não é fonte de nada que importe)

### Task 10.3: Degradar Upstash

- [ ] **Step 1:** Upstash Console → Redis DB → Settings → verificar tier. Se pago, downgrade pra free
- [ ] **Step 2:** Ou deletar DB completamente (código usa Redis só pra cache e Celery broker — sem persistência crítica)

### Task 10.4: Revogar CF Access e pausar Cloudflare

- [ ] **Step 1:** Cloudflare Zero Trust → Access → Applications → deletar aplicação da rota `/admin`
- [ ] **Step 2:** Verificar Cloudflare está no Free plan (não Pro). Se Pro: downgrade
- [ ] **Step 3:** DNS stays: `cyphronsec.com` continua apontando pro Vercel

### Task 10.5: Pausar Better Stack e Sentry

- [ ] **Step 1:** Better Stack → Heartbeats e Sources → deletar heartbeats do backend (que não existe mais) + deletar sources pagas
- [ ] **Step 2:** Confirmar Better Stack no free tier
- [ ] **Step 3:** Sentry → Projects → cyphron → Settings → verificar volume está dentro do free tier
- [ ] **Step 4:** Pausar alerts se houver

### Task 10.6: Verificar billing zerado

- [ ] **Step 1:** Abrir cada dashboard (Fly, Supabase, Upstash, Cloudflare, Sentry, Better Stack, Stripe)
- [ ] **Step 2:** Confirmar: zero recurring charge nos próximos 30 dias (exceto domínio)
- [ ] **Step 3:** Documentar em `.secrets-rotation.md` (local) data e valores finais

---

## Fase 11 — Flip pra público

**Objetivo:** Repo `cyphron` vira público no GitHub.

### Task 11.1: Last-call pre-flip

- [ ] **Step 1:** Rodar `bash scripts/scan-secrets.sh` no repo local uma última vez. Expected: limpo
- [ ] **Step 2:** Abrir GitHub, navegar pelo repo, clicar em alguns arquivos aleatórios de `.planning/` — sanity check visual por 10 min
- [ ] **Step 3:** Confirmar que `README.md`, `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, `.github/CODEOWNERS` estão todos no master
- [ ] **Step 4:** Confirmar que `/admin` e `/dashboard` não são mais buildados no deploy Vercel (monitor deploy logs)

### Task 11.2: Flip no GitHub

- [ ] **Step 1:** GitHub → Settings → General → Danger Zone → Change visibility → Make public
- [ ] **Step 2:** Confirmar digitando nome do repo
- [ ] **Step 3:** Imediatamente após flip: recarregar página do repo em browser anônimo — confirmar acesso público funciona

### Task 11.3: Ativar GitHub secret scanning e Dependabot

- [ ] **Step 1:** Settings → Code security → habilitar secret scanning + push protection
- [ ] **Step 2:** Habilitar Dependabot alerts + Dependabot security updates
- [ ] **Step 3:** Aguardar primeiro scan. Se houver alertas: investigar e remediar ou confirmar false positives

---

## Fase 12 — QA pós-publicação (janela de 72h)

**Objetivo:** Tudo funcionando como esperado, nenhuma surpresa.

### Task 12.1: Smoke test da landing em produção

- [ ] **Step 1:** Browser anônimo → `cyphronsec.com` → landing carrega
- [ ] **Step 2:** Clicar em cada CTA (View on GitHub, Watch demo) — destinos corretos
- [ ] **Step 3:** Tentar `cyphronsec.com/admin/login` — retorna 404 com link pro GitHub, não erro feio
- [ ] **Step 4:** Tentar `cyphronsec.com/dashboard` — mesmo comportamento

### Task 12.2: Smoke test do GitHub

- [ ] **Step 1:** Abrir repo em browser anônimo
- [ ] **Step 2:** README renderiza bonito, Loom thumbnail carrega e link funciona
- [ ] **Step 3:** `.planning/phases/` navegável, arquivos markdown renderizam
- [ ] **Step 4:** LICENSE, SECURITY.md, CONTRIBUTING.md aparecem nos dashboards laterais do GitHub

### Task 12.3: Monitorar por 72h

- [ ] **Step 1:** Dia 1: GitHub Settings → Security → checar se secret scanning soltou alerts
- [ ] **Step 2:** Dia 2: mesmo check + Vercel dashboard pra traffic spike anormal
- [ ] **Step 3:** Dia 3: final check; declarar vitória se zero alerts

---

## Fase 13 — Wrap-up

### Task 13.1: Atualizar memória do projeto

- [ ] **Step 1:** Atualizar `C:\Users\jails\.claude\projects\C--Users-jails-Downloads-cyphron\memory\project_pivot_20260421.md` com resumo da execução
- [ ] **Step 2:** Criar nova memória `project_opensource_complete.md` marcando conclusão

### Task 13.2: Fechar plan + tag de conclusão

- [ ] **Step 1:** Marcar todas tasks como [x] (se ainda restar alguma)
- [ ] **Step 2:** Commit final: `docs: mark OSS vitrine migration complete`
- [ ] **Step 3:** Criar tag simétrica à baseline: `git tag oss-migration-complete`
- [ ] **Step 4:** `git push origin oss-migration-complete`
- [ ] **Step 5:** Push commits: `git push`

### Task 13.3: Entrega

- [ ] **Step 1:** Handoff pro próximo passo do roadmap: LinkedIn rework + start de aplicações Jr (FORA deste plano, conversa nova)

---

## Critérios de sucesso (do spec)

A implementação é bem-sucedida quando todos os 7 critérios da spec estão satisfeitos:

1. ✅ Repo `cyphron` público com README, Loom, LICENSE MIT
2. ✅ `cyphronsec.com` serve landing sem rotas quebradas
3. ✅ Infra paga desligada, R$ recorrente = só domínio
4. ✅ gitleaks / trufflehog limpos na history
5. ✅ Zero dado pessoal de terceiros exposto
6. ✅ `docker compose up` clean clone sobe stack local
7. ✅ README passou nos 2 gates (self-check + code-reviewer agent) sem findings HIGH

## Riscos conhecidos e contingências

| Risco | Mitigação no plano |
|-------|---------------------|
| Filter-repo quebra history | Escape hatch em Task 2.5 (fresh squash) |
| Rotação de secret trava serviço dependente local | Secrets locais são atualizados simultaneamente em `.env` |
| Build frontend quebra ao remover rotas | Task 4.2 tem step de build incremental |
| Docker compose falha em clone limpo | Fase 9 inteiramente dedicada a esse teste + fix |
| README fraco | Dupla revisão (self-check + agent) na Fase 7 |
| GitHub secret scanning flagra coisa perdida | Fase 12 monitora 72h e tem espaço pra remediação |
