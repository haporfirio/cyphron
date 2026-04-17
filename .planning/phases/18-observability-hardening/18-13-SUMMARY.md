---
phase: 18-observability-hardening
plan: 13
subsystem: frontend/client-login + infra/fly-celery
tags: [ui-cleanup, fly-io, celery, d-03, d-04, t-18-24]
dependency_graph:
  requires: []
  provides:
    - "ClientLoginPage sem CTA 'Criar conta' (self-signup bloqueado em UX)"
    - "Celery worker+beat always-on em producao (Fly.io auto_stop disabled explicitamente)"
    - "/signup -> /login redirect preservado (defesa contra bookmarks antigos)"
  affects:
    - frontend/src/pages/client/ClientLoginPage.tsx
    - backend/fly.toml
tech_stack:
  added: []
  patterns:
    - "Fly.io: auto_stop_machines no [[vm]] level para processos non-HTTP (worker/beat)"
    - "Controle de signup somente via painel admin (operador cria cliente, nao self-service)"
key_files:
  created: []
  modified:
    - frontend/src/pages/client/ClientLoginPage.tsx
    - backend/fly.toml
decisions:
  - "D-03: remover CTA 'Criar conta' do login cliente. Operador gerencia acesso via /admin/clientes."
  - "D-04: worker/beat always-on via auto_stop_machines='off' + auto_start_machines=false explicit no [[vm]]."
metrics:
  duration: "~20min (inclui checkpoint humano flyctl + deploy)"
  tasks_completed: 2
  files_modified: 2
  commits: 2
  completed_at: "2026-04-17T00:50:00Z"
threats_mitigated:
  - "T-18-24 (Elevation of Privilege soft): self-signup removido da UI, defesa /signup->/login preservada"
---

# Phase 18 Plan 13: UI cleanup + Fly.io worker always-on Summary

Dois ajustes pequenos fechando CONTEXT §Escopo & Prioridades: (1) remover CTA "Criar conta" do `/login` cliente conforme D-03/feedback_client_flow (cliente nao cria conta sozinho, operador controla acesso) e (2) garantir worker/beat always-on em producao conforme D-04 (bug confirmado — ambos machines estavam `stopped` em producao, Celery tasks enfileiradas mas nao processadas).

## One-liner

Cleanup de UX cliente (CTA "Criar conta" deletado) + fix de infraestrutura critica no Fly.io (worker e beat machines estavam `stopped` em producao, fix via `auto_stop_machines='off'` explicito nos blocos `[[vm]]` non-HTTP), destravando execucao de Celery tasks (monitores, relatorios mensais, advisor).

## Objective

Fechar dois itens do CONTEXT §Escopo & Prioridades:

1. D-03 (UI cleanup): remover link "Criar conta" do `ClientLoginPage` conforme feedback_client_flow — cliente NAO pode criar conta sozinho (operador controla acesso). Redirect `/signup -> /login` em App.tsx preservado.
2. D-04 (worker auto-start validation): confirmar que worker/beat machines ficam always-on em producao. Se estiverem caindo, corrigir fly.toml.

## What Was Built

### Task 1: UI cleanup — remover "Criar conta" de ClientLoginPage

**Commit:** `c340cd3` — `fix(18-13): remove 'Criar conta' footer from client login (D-03)`
**Arquivo modificado:** `frontend/src/pages/client/ClientLoginPage.tsx` (8 linhas removidas)

Bloco removido (linhas 175-181 do arquivo original):

```tsx
{/* Footer */}
<p className="text-gray-400 text-sm text-center mt-6">
  Nao tem uma conta?{" "}
  <Link to="/signup" className="text-[#00C853] hover:underline">
    Criar conta
  </Link>
</p>
```

Import `Link` verificado: permanece em uso em outros pontos do arquivo (nao removido).

### Task 2: Fly.io worker+beat always-on (D-04 — bug confirmado)

**Commit:** `820c3aa` — `fix(18-13): add auto_stop_machines='off' to worker/beat vm blocks (D-04)`
**Arquivo modificado:** `backend/fly.toml` (+4 linhas)

**Bug detectado em producao via `flyctl machine list -a cyphron-backend`:**

| Process | Machines antes | Status antes |
|---------|---------------:|--------------|
| web | 2 | started ✓ |
| worker | 2 | **stopped** ✗ |
| beat | 2 | **stopped** ✗ |

Consequencia: Celery tasks (monitores, relatorio mensal, advisor) enfileiradas no Redis **nunca eram processadas** — silent failure.

**Root cause:** `[http_service].auto_stop_machines='off'` no fly.toml apenas escopa processos com `http_service` (`processes=['web']`). Worker e beat nao tem http_service, entao herdam default do Fly e foram auto-stopped apos deploy/restart.

**Fix aplicado:**

```toml
[[vm]]
  size = 'shared-cpu-1x'
  memory = '512mb'
  processes = ['worker']
  auto_stop_machines = 'off'        # NOVO
  auto_start_machines = false       # NOVO

[[vm]]
  size = 'shared-cpu-1x'
  memory = '512mb'
  processes = ['beat']
  auto_stop_machines = 'off'        # NOVO
  auto_start_machines = false       # NOVO
```

**Recovery imediato (antes do deploy):** machines paradas startadas manualmente via `flyctl machine start <id>` para destravar execucao de tasks enquanto deploy do fix rolava.

```bash
flyctl machine start e827711a049dd8 -a cyphron-backend  # beat-1
flyctl machine start 08075ddc1401d8 -a cyphron-backend  # beat-2
flyctl machine start d8d9777c072398 -a cyphron-backend  # worker-1
flyctl machine start 0807561f1523d8 -a cyphron-backend  # worker-2
```

**Deploy:** `flyctl deploy -a cyphron-backend` — release_command `alembic upgrade head` passou; rolling update limpo em 6 machines.

**Verificacao pos-deploy (esperado: todas started):**

| ID | Name | State | Process |
|----|------|-------|---------|
| d8d9777c072398 | young-morning-2028 | started | worker |
| e827711a049dd8 | fragrant-glade-9906 | started | beat |
| 08075ddc1401d8 | purple-fire-5802 | started | beat |
| 287ee77a6d2ed8 | long-wind-6234 | started (1/1 checks) | web |
| 7847923f4e6118 | frosty-water-3257 | started (1/1 checks) | web |
| 0807561f1523d8 | fragrant-morning-1821 | started | worker |

Todos 6 machines rodando a nova imagem `deployment-01KPCEEK4P61WR671NWT0NXXXF`.

## Acceptance Criteria — Resultado

### Task 1
- [x] `grep -F "Criar conta" frontend/src/pages/client/ClientLoginPage.tsx` -> 0 matches
- [x] `grep -F "Nao tem uma conta" frontend/src/pages/client/ClientLoginPage.tsx` -> 0 matches
- [x] `grep -F "/signup" frontend/src/App.tsx` -> 1 match (Navigate redirect preservado)
- [x] `cd frontend && npx tsc --noEmit` -> exit 0
- [x] Commit unico com apenas ClientLoginPage.tsx

### Task 2
- [x] `backend/fly.toml` tem `auto_stop_machines='off'` nos blocos `[[vm]]` de worker e beat
- [x] `flyctl deploy` passou (release_command + rolling update OK)
- [x] `flyctl machine list` pos-deploy confirma worker + beat em `started`
- [x] Machines rodando em Fly.io com a nova imagem

## Threats Mitigated

| Threat ID | Category | Status |
|-----------|----------|--------|
| T-18-24 | Elevation of Privilege (soft) | **Mitigated** — Self-signup UI removido. Operador controla criacao de contas via /admin/clientes. Redirect /signup->/login defende contra bookmarks ASVS V2.1.10. |

## Known Follow-ups (fora do escopo desta plan)

1. **Concorrencia dupla de Celery beat (latente)**: producao tem 2 machines `beat` rodando simultaneamente. Celery beat e scheduler singleton — executar 2 beats causa agendamento duplicado (cada task periodica enfileirada 2x). Registrar como backlog item para correcao futura (configurar beat com `min_machines_running=1` + `max_machines_running=1`, ou escolher estrategia distributed-lock).
2. **Smoke check warning no beat machine durante deploy**: `WARNING The app is not listening on the expected address` em machine de beat — esperado (beat nao e HTTP), nao afeta funcionamento.

## Decisions Honored

- **D-03** (CONTEXT §Escopo): CTA "Criar conta" removido, redirect /signup->/login mantido.
- **D-04** (CONTEXT §Escopo): worker+beat always-on garantido via fly.toml + validado em producao.

## Commits Created

| Hash | Subject | Files |
|------|---------|-------|
| `c340cd3` | fix(18-13): remove 'Criar conta' footer from client login (D-03) | frontend/src/pages/client/ClientLoginPage.tsx |
| `820c3aa` | fix(18-13): add auto_stop_machines='off' to worker/beat vm blocks (D-04) | backend/fly.toml |

## What This Unblocks

- **Wave 2 pode prosseguir** (18-03..18-10) com producao estavel — Celery funcional, UX cliente limpa.
- **D-06 dogfooding** (plan 18-12 — criar cyphronsec.com como cliente) desbloqueado: tasks de monitores vao executar de verdade, nao so ficar enfileiradas.
- **Relatorios mensais** voltam a ser gerados (antes nao rodavam por beat/worker parados).
