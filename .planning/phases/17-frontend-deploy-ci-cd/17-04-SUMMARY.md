---
plan: 17-04
status: complete
completed: 2026-04-16
commits: [f95009b, 4c03669, de24e15]
requirements_satisfied: [CICD-02, CICD-03, BACK-07-idempotence]
threats_mitigated: [T-17-03]
---

# Plan 17-04 SUMMARY — GitHub Actions CD backend (auto-deploy on push)

## What was built

Pipeline de Continuous Deployment do backend: todo `git push origin master` tocando `backend/**` ou `.github/workflows/deploy-backend.yml` dispara automaticamente `flyctl deploy --remote-only` autenticado por deploy token escopado. Release_command (`alembic upgrade head`) roda idempotentemente a cada deploy.

## Key files added

- `.github/workflows/deploy-backend.yml` — 24 linhas, 1 job (deploy to fly.io)
- GitHub Repository Secret `FLY_API_TOKEN` — deploy token escopado (app cyphron-backend, 1 ano expiry, NÃO é auth token global)

## Commits

- `f95009b` — ci(17-04): add GitHub Actions CD backend workflow
- `4c03669` — chore(17-04): trigger first CD deploy
- `de24e15` — fix(17-04): use working-directory backend instead of --config flag

## Verification evidence

### Fly releases

```
VERSION │ STATUS   │ DESCRIPTION │ DATE
v8      │ complete │ Release     │ 1m56s ago   ← CD (GitHub Actions)
v7      │ complete │ Release     │ 1h49m ago   ← manual (Plan 17-01)
```

v8 produzido pelo pipeline CD automaticamente via push.

### Health check pós-CD

```
$ curl -sf https://api.cyphronsec.com/health
{"status":"ok"}
```

### GitHub Actions runs

| Run | Commit | Status | Duration |
|-----|--------|--------|----------|
| Deploy Backend #1 | f95009b | FAILED | 36s (build context bug) |
| Deploy Backend #2 | 4c03669 | FAILED | 20s (build context bug) |
| Deploy Backend #3 | de24e15 | **SUCCESS** | 3m 47s |

## Deviations from plan

- **Pitfall 2 plan guidance incorrect:** O plano dizia `flyctl deploy --remote-only --config backend/fly.toml` como fix para monorepo. Na prática, `--config` só aponta o arquivo de config — **NÃO muda o build context**. O Dockerfile faz `COPY requirements.txt .` esperando encontrar na raiz do build context (que é o cwd). Solução correta: `working-directory: backend` no step, sem `--config` flag. Runs #1 e #2 falharam rápido (20-36s) no step `COPY [4/7] requirements.txt` por isso.
- **Builds #1 acionado inesperadamente:** Plan previa que o primeiro push (`f95009b`) apenas registraria o workflow sem disparar deploy (porque só muda `.github/`). Mas como `.github/workflows/deploy-backend.yml` está no `paths` filter do próprio workflow, o commit disparou deploy — e falhou. Aceitável: erro cedo revela bug de config mais cedo.

## Security notes (T-17-03 mitigated)

- Token é **deploy-scoped** via `flyctl tokens create deploy` — só permite deploy no app `cyphron-backend`, nada mais
- NÃO foi usado `flyctl auth token` (que seria credential de conta inteira)
- Expiry 1 ano (8760h) — marcar no calendário rotação para 2027-04-16
- Token armazenado como GitHub Repository Secret (criptografado no repo, mascarado nos logs)
- Não há CODEOWNERS obrigando review antes de merge em `.github/workflows/` — risco aceito nesta fase (Fase 18 HARD-01: branch protection + CODEOWNERS)

## What this enables

- Fluxo de desenvolvimento desbloqueado: backend fix → commit → push → deploy em 4min, sem intervenção manual
- Release_command (migration) validado como idempotente (v7 e v8 ambos rodaram `alembic upgrade head` e terminaram com `release_command succeeded` — mesmo que não havia migrations novas, o comando completa sem erro)
- Plan 17-05 (validation final) pode declarar pipeline E2E production-ready

## Self-Check

- [x] FLY_API_TOKEN gerado como deploy token escopado (não auth global)
- [x] Secret adicionado no GitHub Repository Secrets
- [x] Workflow deploy-backend.yml criado com concurrency no-cancel e paths filter
- [x] Primeiro CD via GitHub Actions produziu release v8 com sucesso
- [x] Health check confirma backend healthy pós-CD
- [x] Release_command idempotência implícita (2 releases completos pós-migration 018)

## Follow-up (não bloqueante)

- Plan 17-03 Task 2 (PR test do ci.yml) ainda pendente — diferenciável para quando houver próxima mudança real no frontend/backend
- Rotação FLY_API_TOKEN agendada: 2027-04-16
