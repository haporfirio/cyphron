---
status: partial
phase: 04-reports-and-score
source: [04-01-SUMMARY.md, 04-02-SUMMARY.md, 04-03-SUMMARY.md, 04-04-SUMMARY.md]
started: 2026-03-27T12:00:00Z
updated: 2026-03-27T12:05:00Z
---

## Current Test

number: 4
name: Criar Relatório (POST /api/reports/)
expected: |
  POST /api/reports/ com client_id e period (ex: "2026-02") cria relatório. Resposta retorna report com status "draft" e 11 seções preenchidas com dados agregados dos últimos 30 dias.
awaiting: user response

## Tests

### 1. Cold Start Smoke Test
expected: Kill any running server/service. Start fresh. Server boots without errors, migrations complete, and all /api/reports/ and /api/scores/ routes appear in Swagger (localhost:8000/docs).
result: pass

### 2. Dashboard com Security Score
expected: Abrir dashboard. No card colapsado do cliente, aparece um badge/pill com o score numérico (0-100) colorido por nível. Ao expandir o card, aparece um SecurityScoreCard com gauge, categorias com barras de progresso, penalidades (se houver) e timestamp. Textos em PT-BR.
result: pass

### 3. Gráfico Volume de Requisições (24h) + Sistema de Monitores
expected: Na seção Análise de Logs do dashboard expandido, o gráfico de Volume de Requisições mostra uma linha contínua com ~288 pontos (5min intervals) ao longo de 24h, sem colapsar em 1 ponto só.
result: issue
reported: "Possível problema na funcionalidade dos monitores. Novos clientes ficam presos em Aguardando por muito tempo. Clientes antigos aparecem como 100% mas uptime não muda, gráficos ficam totalmente lineares sem variação real. Sistema aparenta não estar verificando dados como deveria. Problema já aconteceu antes e era ajustado pontualmente."
severity: blocker

### 4. Criar Relatório (POST /api/reports/)
expected: POST /api/reports/ com client_id e period (ex: "2026-02") cria relatório. Resposta retorna report com status "draft" e 11 seções preenchidas com dados agregados dos últimos 30 dias.
result: [pending]

### 5. Visualizar Relatório HTML (GET /api/reports/{id}/preview)
expected: GET /api/reports/{id}/preview retorna HTML renderizado com todas as seções, gráficos SVG inline (sparkline, gauge, barras de severidade), branding Cyphron e textos em PT-BR.
result: [pending]

### 6. Exportar Relatório PDF (GET /api/reports/{id}/pdf)
expected: GET /api/reports/{id}/pdf retorna download de arquivo PDF. O PDF contém capa com logo/gauge, seções formatadas em A4, fonte Inter, esquema de cores profissional.
result: [pending]

### 7. Atualizar Seções do Relatório (PATCH /api/reports/{id})
expected: PATCH /api/reports/{id} com campos de seção modificados atualiza apenas as seções enviadas, preservando as demais intactas.
result: [pending]

### 8. Deletar Relatório (DELETE /api/reports/{id})
expected: DELETE /api/reports/{id} remove o relatório. GET subsequente retorna 404.
result: [pending]

### 9. Consultar Score de Segurança (GET /api/scores/{client_id})
expected: GET /api/scores/{client_id} retorna score mais recente com total (0-100), level, breakdown por categoria e penalidades aplicadas.
result: [pending]

### 10. Recalcular Score (POST /api/scores/{client_id}/recalculate)
expected: POST /api/scores/{client_id}/recalculate dispara recálculo. Resposta retorna novo SecurityScore com valores atualizados.
result: [pending]

## Summary

total: 10
passed: 2
issues: 1
pending: 7
skipped: 0
blocked: 0

## Gaps

- truth: "Monitores executam verificações reais e dashboard reflete dados atualizados (uptime variando, gráficos com curva real, novos clientes saindo de Aguardando)"
  status: failed
  reason: "User reported: Novos clientes ficam presos em Aguardando. Clientes antigos em 100% sem variação. Gráficos lineares. Sistema não parece estar monitorando de verdade."
  severity: blocker
  test: 3
  root_cause: |
    4 causas identificadas:
    RC-1 (P0 Infra): Celery Worker/Beat pode não estar rodando ou conectado ao Redis — sem worker, zero tasks executam.
    RC-2 (P0 Bug): base.py get_all_clients_with_relations() não usa selectinload() explícito — lazy="selectin" pode falhar silenciosamente no contexto sync do Celery, resultando em endpoints/domains vazios.
    RC-3 (P1 Bug): monitor_repo.get_uptime_percentage() retorna 0.0 quando não há dados nas últimas 24h, ao invés de None — dashboard mostra "Fora do ar" ou valores misleading.
    RC-4 (P2 Design): _dispatch_initial_scans() dispara tasks globais (check_all_*) ao invés de per-client — novo cliente espera o ciclo global.
  artifacts:
    - path: "backend/app/monitors/base.py"
      issue: "get_all_clients_with_relations() L35-40 missing selectinload() — lazy loading fails in sync Celery context"
    - path: "backend/app/repositories/monitor_repo.py"
      issue: "get_uptime_percentage() returns 0.0 instead of None when no data in window"
    - path: "backend/app/api/clients.py"
      issue: "_dispatch_initial_scans() L72-87 fires global tasks, not per-client"
    - path: "backend/app/celery_app.py"
      issue: "Beat schedule and worker connectivity need verification"
  missing:
    - "Add selectinload(Client.domains, Client.endpoints) to base.py query"
    - "Return None from get_uptime_percentage when total==0; dashboard shows 'Sem dados recentes'"
    - "Create per-client monitor task variants for immediate first-check on new client"
    - "Add Celery health check to /health endpoint"
  debug_session: ".planning/debug/monitoring-stuck-stale.md"
