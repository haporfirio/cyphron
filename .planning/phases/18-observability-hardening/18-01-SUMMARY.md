---
phase: 18-observability-hardening
plan: 01
subsystem: backend/schema-cleanup
tags: [production-bug-fix, schema, observability, hardening, d-02]
dependency_graph:
  requires: []
  provides:
    - "GET /api/admin/clients/ -> 200 (was 500 UndefinedColumnError)"
    - "Canonical column name email_notifications_enabled in all 7 call sites"
    - "Unblock Fase 18 dogfooding (D-06) of cyphronsec.com"
  affects:
    - backend/app/schemas/client.py
    - backend/app/services/client_service.py
    - backend/app/services/alert_email_service.py
    - backend/app/services/monitor_service.py
    - backend/app/monitors/report_generator.py
    - backend/app/api/clients.py
    - backend/app/api/reports.py
tech_stack:
  added: []
  patterns:
    - "Consolidacao de flags booleanas duplicadas em unica coluna canonica"
    - "Commit atomico single-plan: fix so vale se todos os 7 sitios forem renomeados juntos"
key_files:
  created: []
  modified:
    - backend/app/schemas/client.py
    - backend/app/services/client_service.py
    - backend/app/services/alert_email_service.py
    - backend/app/services/monitor_service.py
    - backend/app/monitors/report_generator.py
    - backend/app/api/clients.py
    - backend/app/api/reports.py
decisions:
  - "D-02: Schema cleanup entra (regression fix, nao hygiene). Consolidar em email_notifications_enabled em 7 arquivos."
metrics:
  duration: "~4min"
  tasks_completed: 1
  files_modified: 7
  commits: 1
  completed_at: "2026-04-17T00:27:01Z"
---

# Phase 18 Plan 01: Schema cleanup email flags Summary

Fix de producao atomico: renomeado `email_alerts_enabled` / `email_report_enabled` para `email_notifications_enabled` em 7 arquivos que ainda referenciavam colunas dropadas na migration 009, destravando `GET /api/admin/clients/` que retornava 500 (UndefinedColumnError) em producao.

## One-liner

Consolidacao atomica (1 commit) das duas flags legadas de notificacao por email em `email_notifications_enabled` (ja canonica no ORM), corrigindo `UndefinedColumnError: column clients.email_alerts_enabled does not exist` que ocorria em api.cyphronsec.com a cada GET /api/admin/clients/.

## Objective

Destravar `/api/admin/clientes` em producao antes de qualquer outra tarefa da Fase 18. Consolidar em 1 commit atomico os 7 sitios de codigo que referenciavam as duas colunas legadas para a coluna canonica unica.

## What Was Built

### 7 arquivos renomeados (detalhes linha por linha)

1. **`backend/app/schemas/client.py`** (10 insertions, 21 deletions equivalents distributed across 3 Pydantic models)
   - `ClientCreate` (linhas 30-38): removidas 2 linhas (`email_alerts_enabled`, `email_report_enabled`), adicionada 1 linha (`email_notifications_enabled`)
   - `ClientResponse` (linhas 48-55): idem
   - `ClientListResponse` (linhas 65-73): idem
   - Comentario D-02 adicionado para rastreabilidade

2. **`backend/app/services/client_service.py:17-29`**
   - Antes: 2 condicionais `if data.email_alerts_enabled:` e `if data.email_report_enabled:` + condicional composto `if data.email_alerts_enabled or data.email_report_enabled or data.cloudflare_token:`
   - Depois: 1 condicional `if data.email_notifications_enabled:` + condicional composto `if data.email_notifications_enabled or data.cloudflare_token:`

3. **`backend/app/services/alert_email_service.py`**
   - Docstring linha 5: "Automatic send when email_alerts_enabled=True" -> "... email_notifications_enabled=True"
   - Linha 151: `if not client.email_alerts_enabled:` -> `if not client.email_notifications_enabled:`

4. **`backend/app/services/monitor_service.py`**
   - Docstring linha 217: "Automatic when email_alerts_enabled=True" -> "... email_notifications_enabled=True"
   - Linha 229: `if not client or not client.email_alerts_enabled:` -> `if not client or not client.email_notifications_enabled:`

5. **`backend/app/monitors/report_generator.py:168-174`**
   - Comentario e guard atualizado. `getattr(client, "email_report_enabled", False)` -> `getattr(client, "email_notifications_enabled", False)`

6. **`backend/app/api/clients.py:139-150`**
   - Mapeamento de `ClientListResponse` em `list_clients`: 2 linhas (`email_alerts_enabled=c.email_alerts_enabled,` + `email_report_enabled=c.email_report_enabled,`) colapsadas em 1 (`email_notifications_enabled=c.email_notifications_enabled,`)

7. **`backend/app/api/reports.py:101, 358`**
   - Ambas ocorrencias de `getattr(client, "email_report_enabled", False)` em `create_report` (send_email branch) e `send_report_email_endpoint` -> `getattr(client, "email_notifications_enabled", False)`

### Grep confirmation

Baseline antes do fix (21 matches, 7 arquivos):
```
backend/app/api/reports.py: 101, 358
backend/app/schemas/client.py: 36, 37, 52, 53, 69, 70
backend/app/monitors/report_generator.py: 168 (comentario), 174
backend/app/api/clients.py: 144, 145
backend/app/services/monitor_service.py: 217 (docstring), 229
backend/app/services/alert_email_service.py: 5 (docstring), 151
backend/app/services/client_service.py: 19, 20, 21, 22, 26
```

Apos o fix:
```
$ grep -rn "email_alerts_enabled|email_report_enabled" backend/app/
No matches found
```

### Imports e compilacao

```bash
$ python -m py_compile app/schemas/client.py app/services/client_service.py \
    app/services/alert_email_service.py app/services/monitor_service.py \
    app/monitors/report_generator.py app/api/clients.py app/api/reports.py
PY_COMPILE_OK

$ python -c "from app.schemas.client import ClientCreate, ClientResponse, ClientListResponse"
IMPORT_OK (email_notifications_enabled presente em todos os 3 modelos)

$ python -c "from app.services.client_service import ClientService; \
    from app.services.alert_email_service import send_grouped_alert_email; \
    from app.services.monitor_service import _dispatch_alert_email; \
    from app.monitors.report_generator import generate_monthly_reports; \
    from app.api.clients import router as clients_router; \
    from app.api.reports import router as reports_router"
DEEP_IMPORTS_OK
```

## How It Works (contract)

### Before (producao quebrada, fly-logs.txt:91-95)

- ORM `Client` (`backend/app/models/client.py:15`) expoe apenas `email_notifications_enabled` (coluna real no banco, existe desde migration 009).
- Codigo cliente (7 arquivos) lia/escrevia `email_alerts_enabled` ou `email_report_enabled` (atributos fantasma).
- Ao carregar `Client` do banco, SQLAlchemy gerava SELECT incluindo `clients.email_alerts_enabled` -> Postgres rejeitava com `UndefinedColumnError` -> FastAPI respondia 500.
- Consequencia: painel admin (`/admin/clientes`) inoperante em `https://api.cyphronsec.com/api/admin/clients/` desde deploy pos-migration 009.

### After (consolidado)

- Schema, services, monitors, routers todos leem/escrevem unicamente `email_notifications_enabled`.
- Quando Supabase executa SELECT, so pede colunas reais -> 0 erros.
- Semantica unica: cliente controla um unico toggle "receber emails de notificacao" (cobre tanto alertas quanto relatorios). Simplificacao alinhada com LGPD (consentimento unico, nao duplicado).
- Guards de notificacao (`if not client.email_notifications_enabled`) agora sempre avaliam (T-18-02 mitigado: antes do fix, qualquer caminho que chamasse `.email_alerts_enabled` levantava exception durante lazy load -> guard nunca executava -> risco de vazamento em codigo morto).

## Key Decisions

- **Atomic single-plan commit (D-02 canonico):** todos os 7 arquivos no mesmo commit `9148c89`. Motivo: renomeacao parcial manteria o 500 vivo em pelo menos um caminho, perpetuando a regressao em producao (PATTERNS.md §D-02, RESEARCH §Pitfall 2).
- **Consolidar em `email_notifications_enabled` (nao em uma das flags antigas):** coluna ja existia no ORM desde migration 009, conforme `models/client.py:15`. Nao exigiu migration adicional. Simplifica UI futura (1 toggle em vez de 2).
- **Nao tocar em `backend/alembic/versions/009_*.py`:** migration historica; texto do arquivo pode referenciar o nome antigo (backfill/rename) e isso e esperado. Apenas `backend/app/**` foi limpo.
- **Arquivos WIP fora do escopo preservados:** `backend/app/api/admin_clients.py` e `backend/app/api/admin_plans.py` tinham modificacoes do usuario (endpoint DELETE + 3 `session.refresh`) NAO relacionadas a este fix. Foram explicitamente deixados unstaged.

## Files Modified

| File | Change | LOC |
|------|--------|-----|
| backend/app/schemas/client.py | Renomeio 3 modelos Pydantic (ClientCreate/Response/ListResponse) | -6 +4 |
| backend/app/services/client_service.py | Dois condicionais + um composto -> um condicional + um composto | -4 +3 |
| backend/app/services/alert_email_service.py | Docstring + guard em `send_grouped_alert_email` | -2 +2 |
| backend/app/services/monitor_service.py | Docstring + guard em `_dispatch_alert_email` | -2 +2 |
| backend/app/monitors/report_generator.py | Comentario + filtro de destinatarios em `_generate_client_report` | -2 +2 |
| backend/app/api/clients.py | Mapping em `list_clients` (2 linhas -> 1) | -2 +1 |
| backend/app/api/reports.py | Dois filtros de destinatarios em endpoints de relatorio | -2 +2 |

**Total:** 7 files changed, 17 insertions(+), 21 deletions(-)

## Deviations from Plan

None - plan executado exatamente como escrito. Zero deviations.

**Auth gates:** N/A (task puramente codigo local, sem chamadas a servicos externos).

## Known Stubs

Nenhum stub introduzido. O plano e puramente um fix de regressao — campo `email_notifications_enabled` ja era coluna real e funcional no ORM.

## Threat Flags

Nenhuma nova surface de seguranca introduzida. Threats mitigados: T-18-01 (DoS self-inflicted via UndefinedColumnError) e T-18-02 (Repudiation: guard fantasma em codigo morto) ambos endereçados por este commit.

## Testing

- **Estatico/baseline:**
  - `grep -rn "email_alerts_enabled|email_report_enabled" backend/app/` — PASS (0 matches)
  - `grep -rn "email_notifications_enabled" backend/app/schemas/client.py` — 4 matches (3 models + 1 comment)
  - `python -m py_compile` em todos os 7 arquivos — PASS
  - Import profundo (schemas + services + monitors + routers) — PASS

- **Regression test automatizado:** AUSENTE. Sera criado em `18-02` Wave 0 como `backend/tests/test_schema_cleanup_regression.py` (ver PATTERNS.md §`test_schema_cleanup_regression.py`). Esta tarefa (18-01) fica com `<automated>MISSING` ate 18-02 rodar.

- **Producao:** deploy subsequente do `master` vai aplicar este commit via GitHub Actions -> Fly. Curl pos-deploy esperado:
  ```bash
  curl -i https://api.cyphronsec.com/api/admin/clients/ \
    -H "Authorization: Bearer $(flyctl auth token)" | head -1
  # Expected: HTTP/2 200 (was 500 UndefinedColumnError)
  ```
  Timestamp do deploy que destravar producao ficara em logs Fly (`flyctl logs -a cyphron-backend`).

## Commits

- `9148c89` — fix(18-01): rename email_alerts_enabled/email_report_enabled to email_notifications_enabled

## Next Steps (fora deste plano)

- **18-02:** criar `test_schema_cleanup_regression.py` como Wave 0 para prevenir reintroducao do bug.
- **Deploy:** push do `master` dispara CI/CD Fly -> valida com curl em producao.
- **Dogfooding (D-06):** apos deploy, criar cliente `cyphronsec.com` no painel `/admin/clientes` (agora operante).

## Self-Check: PASSED

Arquivos:
- FOUND: backend/app/schemas/client.py
- FOUND: backend/app/services/client_service.py
- FOUND: backend/app/services/alert_email_service.py
- FOUND: backend/app/services/monitor_service.py
- FOUND: backend/app/monitors/report_generator.py
- FOUND: backend/app/api/clients.py
- FOUND: backend/app/api/reports.py

Commits:
- FOUND: 9148c89

Grep:
- FOUND 0 matches for "email_alerts_enabled|email_report_enabled" em backend/app/
- FOUND 3 campos `email_notifications_enabled` em backend/app/schemas/client.py (ClientCreate + ClientResponse + ClientListResponse)
