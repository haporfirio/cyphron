---
phase: 17
slug: frontend-deploy-ci-cd
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-16
---

# Phase 17 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | (1) `curl` para smoke tests HTTP/SSL/CORS; (2) GH Actions UI para validar workflows; (3) `fly logs` + `grep` para release_command; (4) Supabase SQL Editor para BACK-07 |
| **Config file** | None — validação combina tooling existente (curl, fly CLI, Supabase UI, GH UI) |
| **Quick run command** | `curl -fsS https://cyphronsec.com >/dev/null && curl -fsS https://api.cyphronsec.com/health` |
| **Full suite command** | Ver "Per-Task Verification Map" abaixo (executar manualmente em sequência) |
| **Estimated runtime** | ~3 min (curl checks) + ~5 min (workflow runs em PR de teste) + ~2 min (deploy backend + log grep) = **~10 min total** |

---

## Sampling Rate

- **After every task commit:** Para tasks que tocam workflows (`.github/workflows/*.yml`), push para branch de teste e observar GH Actions UI rodar até verde.
- **After every plan wave:** Após PR mergir para `master`, rodar smoke tests `curl` (D-11) imediatamente; observar Vercel deploy + Fly deploy se aplicável.
- **Before `/gsd-verify-work`:** Rodar **toda** a tabela "Per-Task Verification Map" e anotar resultados no SUMMARY.
- **Max feedback latency:** ~5 min (tempo médio de workflow GH Actions completar)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 17-01-01 | 01 | 1 | D-02 (CORS) | T-17-01 | Backend aceita Origin `https://cyphronsec.com`; rejeita Origins desconhecidos | curl | `curl -i -H "Origin: https://cyphronsec.com" -X OPTIONS https://api.cyphronsec.com/health \| grep -i "access-control-allow-origin: https://cyphronsec.com"` | ✅ | ⬜ pending |
| 17-01-02 | 01 | 1 | D-02 fallback | — | Backend ainda aceita `cyphron.vercel.app` (transição) | curl | `curl -i -H "Origin: https://cyphron.vercel.app" -X OPTIONS https://api.cyphronsec.com/health \| grep -i "access-control-allow-origin"` | ✅ | ⬜ pending |
| 17-02-01 | 02 | 2 | FRONT-02 | — | `cyphronsec.com` resolve e serve HTML do Cyphron | curl | `curl -fsS https://cyphronsec.com \| grep -qi "cyphron"` | ✅ | ⬜ pending |
| 17-02-02 | 02 | 2 | FRONT-02 (www) | — | `www.cyphronsec.com` redireciona para apex (HTTP 301/308) | curl | `curl -sI https://www.cyphronsec.com \| grep -E "^(HTTP/2 30[18]\|location: https://cyphronsec.com)"` | ✅ | ⬜ pending |
| 17-02-03 | 02 | 2 | FRONT-02 (SSL) | T-17-04 | SSL cert válido emitido pela Vercel (Let's Encrypt) | curl | `curl -vI https://cyphronsec.com 2>&1 \| grep -E "(subject:.*cyphron\|issuer.*Let's Encrypt)"` | ✅ | ⬜ pending |
| 17-02-04 | 02 | 2 | FRONT-03 | — | Frontend chama `https://api.cyphronsec.com/*` (env vars corretas) | manual | DevTools Network tab em https://cyphronsec.com/login → confirmar requests para `api.cyphronsec.com` | ❌ W0 | ⬜ pending |
| 17-03-01 | 03 | 1 | CICD-01 | T-17-02 | PR dispara workflow CI automaticamente | manual | Abrir PR de teste, verificar checks "frontend-lint" e "backend-lint" aparecem | ✅ | ⬜ pending |
| 17-03-02 | 03 | 1 | CICD-01 (frontend) | — | Frontend lint falha bloqueia merge | manual | Push branch com `console.log` proibido pelo eslint, esperar status FAIL | ✅ | ⬜ pending |
| 17-03-03 | 03 | 1 | CICD-01 (backend) | — | Backend ruff falha bloqueia merge | manual | Push branch com import não usado, esperar status FAIL | ✅ | ⬜ pending |
| 17-03-04 | 03 | 1 | CICD-01 (build) | — | Frontend `npm run build` (tsc) falha bloqueia merge | manual | Push branch com type error, esperar status FAIL | ✅ | ⬜ pending |
| 17-04-01 | 04 | 2 | CICD-03 | T-17-03 | Push to master deploya backend automaticamente via flyctl | manual | Commit trivial em `backend/`, observar workflow run completar success + `fly status -a cyphron-backend` mostrar nova versão | ✅ | ⬜ pending |
| 17-04-02 | 04 | 2 | CICD-03 (concorrência) | — | 2 pushes seguidos = 1 deploy + 1 esperando (não cancela) | manual | 2 commits rápidos em `backend/`, observar segundo workflow ficar "queued" não "cancelled" | ✅ | ⬜ pending |
| 17-04-03 | 04 | 2 | BACK-07 (log) | — | Migration 018 roda no release_command e loga sucesso | log-grep | `fly logs --no-tail -a cyphron-backend \| grep "018: Updated plans.stripe_price_id"` | ✅ | ⬜ pending |
| 17-04-04 | 04 | 2 | BACK-07 (DB) | — | `plans.stripe_price_id` populado em produção (não-NULL para slug='completo') | sql | Supabase SQL Editor: `SELECT slug, stripe_price_id FROM plans WHERE slug='completo';` retorna valor não-NULL | ✅ | ⬜ pending |
| 17-04-05 | 04 | 2 | BACK-07 (idempotência) | — | 2º deploy roda migration sem quebrar e não duplica | log-grep | Após segundo deploy: log mostra mesma mensagem; SQL mostra mesmo valor | ✅ | ⬜ pending |
| 17-05-01 | 05 | 3 | CICD-02 | — | Push frontend dispara Vercel auto-deploy (nativo, não GH Actions) | manual | Commit trivial em `frontend/`, observar Vercel dashboard mostrar novo deploy em ≤2 min | ❌ W0 | ⬜ pending |
| 17-05-02 | 05 | 3 | smoke E2E | — | End-to-end: frontend → API → DB sem erro CORS no browser | manual | Abrir `https://cyphronsec.com/login`, criar cliente teste, verificar request 200 em `https://api.cyphronsec.com/api/clients` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `.github/workflows/` directory criada (não existe ainda — Wave 1 task)
- [ ] `frontend/package-lock.json` está commitado e atualizado (necessário para `actions/setup-node` cache)
- [ ] `backend/requirements.txt` está atualizado (necessário para `actions/setup-python` cache)
- [ ] `FLY_API_TOKEN` adicionado em GitHub Secrets (rodar `fly tokens create deploy -x 999999h -a cyphron-backend` local primeiro)
- [ ] Documentar smoke test runner para Windows (Git Bash → curl funciona; PowerShell → `Invoke-WebRequest -UseBasicParsing`)

*Sem framework de teste novo a instalar — toda validação usa tooling existente (curl, fly CLI, Supabase UI, GitHub UI).*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Vercel domain status "Valid Configuration" no dashboard | FRONT-02 | UI Vercel não tem CLI público estável para status de domínio | Vercel → projeto cyphron → Settings → Domains → ver `cyphronsec.com` com badge verde "Valid Configuration" |
| Cloudflare DNS records visíveis (A apex + CNAME www, ambos cinza) | FRONT-02 | DNS check externo (`dig`) funciona, mas configuração visual confirma proxy DESLIGADO | Cloudflare → DNS records → confirmar `cyphronsec.com` A record com proxy CINZA (DNS only) e `www` CNAME idem |
| Frontend chama API correta (DevTools) | FRONT-03 | Não há jeito de inspecionar requests de browser via curl puro | Browser DevTools → Network → refresh `https://cyphronsec.com/login` → confirmar requests para `api.cyphronsec.com` |
| GitHub Secret `FLY_API_TOKEN` configurado e válido | CICD-03 | GitHub mascara secrets em logs (não tem como verificar valor) | Settings → Secrets → confirmar `FLY_API_TOKEN` listado; primeiro deploy bem-sucedido valida que não é placeholder |
| Vercel auto-deploy ainda funciona após GH Actions criados (não quebrar D-04) | CICD-02 | Vercel deploya em qualquer push, incluindo de commits gerados por workflow | Após Wave 1 completar, fazer 1 commit puro em `frontend/`, observar deploy aparecer no Vercel dashboard em ≤2 min |
| Migration 018 idempotente em segundo deploy | BACK-07 | Validação envolve 2 deploys consecutivos + comparação log/SQL | Após primeiro deploy passar, fazer commit trivial em `backend/`, segundo deploy roda; comparar `fly logs` antes/depois |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references (`.github/workflows/`, `package-lock.json`, `requirements.txt`, `FLY_API_TOKEN`)
- [ ] No watch-mode flags (workflows usam triggers `pull_request` / `push`, não watch)
- [ ] Feedback latency < 10 min (tempo médio de workflow + smoke tests)
- [ ] `nyquist_compliant: true` set in frontmatter (após review do planner)

**Approval:** pending
