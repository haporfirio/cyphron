---
phase: 18-observability-hardening
plan: 11
subsystem: observability/external-monitoring
tags: [betterstack, uptime-monitoring, alerting, obs-03, obs-04, d-18, d-19]
dependency_graph:
  requires:
    - "18-03 (Sentry backend ativo, DSN em Fly)"
    - "18-04 (Sentry frontend ativo, DSN em Vercel)"
    - "Phase 17 deploy (api.cyphronsec.com/health + cyphronsec.com publicos)"
  provides:
    - "Better Stack monitor 'Cyphron Backend Health' apontando https://api.cyphronsec.com/health (3min interval, US+EU regions)"
    - "Better Stack monitor 'Cyphron Landing' apontando https://cyphronsec.com/ (3min interval, US+EU regions)"
    - "Notification policy email + push (iPhone 14 registrado)"
    - "Alert flow validado E2E: detection ate email em <5min apos downtime real"
  affects:
    - "Conta Better Stack (Free tier) workspace 'Cyphron'"
    - "Mobile: Better Stack On-call app instalado iPhone 14 com push enabled"
tech_stack:
  added: []
  patterns:
    - "External uptime monitoring SaaS (Better Stack Free tier) sem dependencia de infra propria"
    - "Multi-region check (US + EU) para reduzir falso-positivo de blip de rede regional"
    - "Email convergence como hub de alertas em vez de webhook bridge (D-18 partial)"
key_files:
  created: []
  modified: []
decisions:
  - "D-18 PARTIAL: webhook Sentry->BS adiado pois eh paid feature ($29/mo Pay-as-you-go). Hub central satisfeito por convergencia de email no inbox henriqueaporfirio@gmail.com (Sentry email + BS email = mesmo destino). Reconsiderar quando MRR justificar paid plan OU migrar Sentry->BS Errors um dia."
  - "D-19 PARTIAL: push mobile chega mas sem som (iOS silent mode override = paid Critical Alerts feature). Email + push silencioso aceito como suficiente para bootstrap solo. Trade-off: alerta 3am pode nao acordar Henrique se celular em DND."
  - "Skip 'Sample incident' (google.com) do onboarding BS — mock que aparece em /Incidents para todos novos workspaces, ignora."
metrics:
  duration: "~90min (criar conta + 2 monitores + app mobile + 1 ciclo de teste real downtime + decisao pivot Task 2)"
  tasks_completed: 1.5  # Task 1 100%, Task 2 deferred
  files_modified: 0
  commits: 0
  completed_at: "2026-04-18T16:00:00Z"
threats_mitigated:
  - "T-18-22 (Information Disclosure via webhook payload): N/A pois webhook Sentry->BS nao foi configurado (paid feature)."
  - "T-18-22b (Webhook URL token leak): N/A pelo mesmo motivo. Re-avaliar quando webhook for ativado."
bugs_found_fixed_during_execution: []
---

# Phase 18 Plan 11: Better Stack monitors + alerting Summary

Provisionamento de Better Stack (Free tier) como camada externa de uptime monitoring (OBS-03 + OBS-04). Validado E2E: scale=0 do backend dispara incident detection em <3min, email chega em <5min, restore em web=1 dispara "resolved". Push mobile funciona (iPhone 14 registrado) mas sem override de silent mode (paid feature). Task 2 (Sentry->Better Stack webhook D-18) adiada pois requer plano pago — hub central satisfeito alternativamente por convergencia de email.

## One-liner

2 monitors Better Stack ativos (Backend Health + Landing) com alertas email funcionando E2E em producao real (validado com flyctl scale count web=0 que gerou incidente de 3h20min e email "resolved" apos restore); webhook Sentry->BS adiado por ser paid; D-18 satisfeito por convergencia de email.

## Objective

Entregar OBS-03 (uptime check /health + alerta) e OBS-04 (uptime check landing + alerta). Estabelecer hub central de alertas (D-18) e canal mobile (D-19) para Henrique nao depender so de Sentry email para detectar incidentes de infraestrutura.

## What Was Built

### Task 1: Better Stack workspace + 2 monitores + app mobile (DONE)

**Conta:**
- Workspace: `Cyphron` (Free tier — 10 monitores max, check interval min 3min)
- Email login: `henriqueaporfirio@gmail.com`
- Credenciais salvas em Bitwarden (`Cyphron — Better Stack`)

**Monitor 1 — Cyphron Backend Health:**
- URL: `https://api.cyphronsec.com/health`
- Method: GET
- Alert when: URL becomes unavailable (free tier nao oferece keyword match)
- Check frequency: 3 minutes
- Recovery period: 3 minutes
- Confirmation period: Immediate
- IP: IPv4 + IPv6
- Regions: Europe + North America
- SSL/TLS verification: On
- Notification policy: email + push (iPhone 14)

**Monitor 2 — Cyphron Landing:**
- URL: `https://cyphronsec.com/`
- Configuracao identica ao Monitor 1
- Nota: keyword match `Cyphron` (string check do plano original) nao foi configurado — paid feature. Aceito que se Vercel retornar 200 com HTML quebrado, monitor nao detecta — edge case raro.

**App mobile:**
- Better Stack On-call instalado iPhone 14 (Last seen confirmado em Settings > Alerts)
- Push notifications enabled (permissao iOS concedida)

### Task 2: Sentry -> Better Stack webhook (DEFERRED — paid feature)

**Tentativas que mostraram paid wall:**
1. Integration nativa "Sentry" em Uptime > Integrations > Importing data > Infrastructure monitoring -> tela de upgrade ($29/mo Pay-as-you-go)
2. "Incoming webhooks" generico em Uptime > Integrations > Importing data > Manually triggered -> mesma tela de upgrade
3. "Outgoing webhooks" e direcao errada (BS -> outros), nao serve

**Decisao (D-18 PARTIAL):**
Webhook bridge adiado. Substituido por convergencia de email:
- Sentry alert rule -> email henriqueaporfirio@gmail.com (existente desde 18-03/04)
- Better Stack incident -> email henriqueaporfirio@gmail.com (configurado neste plano)
- Mesmo inbox = "hub central" funcional. Inbox e o pager.

**O que se perde:**
- Auto-acknowledge cross-tool (acknowledge no Sentry nao fecha incident no BS, e vice-versa)
- Single dashboard de incidents — usuario navega entre Sentry e BS quando precisa de detalhes
- Escalation policy unificada (BS escalation pode disparar SMS/call enquanto Sentry sobe na fila — sem coordenacao)

**Quando reconsiderar:**
- MRR justificar $29/mo (rule of thumb: gasto observability < 1% MRR)
- Decisao de migrar Sentry -> Better Stack Errors (1 vendor) — requer trabalho de codigo (uninstall sentry-sdk, install bs-errors-sdk)

### Validacao E2E real

**Teste de downtime executado:**

```bash
flyctl scale count web=0 -a cyphron-backend
# Aguarda alertas chegarem (de fato durou ~3h20min porque user precisou sair sem restaurar)
flyctl scale count web=1 -a cyphron-backend
```

**Resultados observados:**

| Evento | Tempo | Status |
|--------|-------|--------|
| Backend /health vira 5xx (scale=0 efetivado) | T+~30s | OK |
| Better Stack detecta downtime | T+<3min | OK (proximo check window) |
| Email "Incident started — Cyphron Backend Health is Down" chega | T+<5min | OK |
| Push mobile aparece no iPhone | (chegou mas sem som — aceito) | OK |
| Backend /health 200 (apos scale=1) | T+restore+~30s | OK |
| Email "Incident resolved" chega | T+restore+~3min | OK |
| Monitor volta status Up no dashboard BS | T+restore+~3min | OK |
| Incidente registrado no BS dashboard com duracao 3h20min | (visivel em /Incidents) | OK |

**Cyphron Landing monitor:** nao testado com scale-down equivalente (Vercel pause seria mais invasivo); assumido que mesma mecanica aplica pois config e identica.

## Acceptance Criteria — Resultado

- [x] OBS-03 entregue: BS monitor /health ativo, alerta validado em downtime real (email)
- [x] OBS-04 entregue: BS monitor landing ativo (alerting nao testado isoladamente, mecanica idem)
- [⚠️] D-18 partial: hub central via convergencia de email (webhook adiado por ser paid)
- [⚠️] D-19 partial: push mobile chega mas sem som (Critical Alerts override = paid)
- [x] T-18-22 N/A (sem webhook = sem payload em transito)
- [x] T-18-22b N/A (sem webhook URL = sem secret pra vazar)
- [x] App mobile instalado e logado (iPhone 14 confirmado em Settings > Alerts)
- [x] Bitwarden entry criada para credenciais BS

## Threats Mitigated

| Threat ID | Category | Status |
|-----------|----------|--------|
| T-18-22 | Information Disclosure (webhook payload) | **N/A** — webhook nao configurado |
| T-18-22b | Tampering/DoS (webhook URL leak) | **N/A** — sem URL pra proteger |

## Known Follow-ups

1. **Critical Alerts (push silencioso)**: aceito por ora. Quando paid plan ativar, configurar override de silent mode no app BS para alertas de produção acordarem Henrique mesmo em DND.
2. **Webhook Sentry -> Better Stack**: revisitar quando MRR > R$5k OU em Phase 19+ se decidirmos consolidar observability em single vendor (BS Errors em vez de Sentry).
3. **Status page publica**: Better Stack oferece `status.cyphronsec.com` no Free tier — backlog Phase 19 (UX/marketing). Pitch: "transparency = trust" para PMEs avaliando o produto.
4. **Heartbeats para Celery worker**: Better Stack Heartbeats (Free tier inclui) — backlog. Worker faz HTTP ping a cada N minutos; se BS nao recebe, alerta. Util quando 18-07 estabilizar e tivermos jobs criticos.
5. **Sample incident "google.com"**: aparece em /Incidents como mock do onboarding BS. Sem acao necessaria — eh visual clutter aceito.
6. **Convencao de email**: hoje todos alertas vao para `henriqueaporfirio@gmail.com`. Quando email `henrique@cyphron.com` for provisionado, migrar conta BS + Sentry para usar email profissional.

## Decisions Honored

- **OBS-03**: BS monitor /health ativo + alerta validado E2E em downtime real.
- **OBS-04**: BS monitor landing ativo (config identica, alerting nao testado isoladamente).
- **D-18 PARTIAL**: Hub central via convergencia de email (webhook bridge adiado por custo).
- **D-19 PARTIAL**: Push mobile entrega notificacao (sem som — Critical Alerts = paid).

## Commits Created

Nenhum. Plano 100% operacional (provisionamento BS + app mobile + validacao E2E em producao). Sem alteracoes em codigo do repo.

## What This Unblocks

- **18-07 auth migration (Wave 3)**: agora temos camada externa de uptime check. Se auth migration introduzir regressao que derruba /health ou login, BS detecta em <3min e envia email — Henrique nao depende so de Sentry para perceber breakage.
- **18-12 dogfooding**: monitores ja cobrem cyphronsec.com — qualquer incident de produção durante uso real gera trail no BS dashboard, util para retrospectiva pos-Phase 18.
- **Phase 19+ status page publica**: BS ja tem dados de uptime acumulando — basta ativar status.cyphronsec.com no futuro sem precisar de novo provider.
