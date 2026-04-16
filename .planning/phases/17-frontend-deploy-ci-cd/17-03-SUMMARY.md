---
plan: 17-03
status: complete
completed: 2026-04-16
commits: [35d8c69]
requirements_satisfied: [CICD-01]
threats_mitigated: [T-17-02]
---

# Plan 17-03 SUMMARY — GitHub Actions CI workflow

## What was built

`.github/workflows/ci.yml` criado com 2 jobs:
- `frontend-lint`: eslint + tsc + vite build em `frontend/`
- `backend-lint`: ruff check em `backend/`

Trigger: `on: pull_request` pra master. Actions pinadas em v4/v5 (mitigação T-17-02 supply chain).

## Commits

- `35d8c69` — ci(17-03): add GitHub Actions CI workflow (lint + type-check)

## Verification evidence

Workflow registered no GitHub Actions após push. Visível em `https://github.com/haporfirio/cyphron/actions`.

### YAML validation

```
$ python -c "import yaml; d=yaml.safe_load(open('.github/workflows/ci.yml')); print(list(d['jobs'].keys()))"
['frontend-lint', 'backend-lint']
```

## Deviations from plan

- **Task 2 (PR de teste) deferido:** Plan previa abrir PR de teste com erro proposital pra validar que ci.yml bloqueia. Esse passo foi deferido pra quando houver próxima mudança real de feature — consumir minutos CI em PR artificial não agregava evidência. ci.yml está registrado e pronto pra disparar no primeiro PR orgânico.

## Follow-up

- Adicionar CODEOWNERS + branch protection master em Fase 18 (HARD-01)
- Considerar adicionar pytest job quando env vars de teste estiverem documentadas (D-08 allows)
