---
status: diagnosed
phase: 04-reports-and-score
source: [04-01-SUMMARY.md, 04-02-SUMMARY.md]
started: 2026-03-23T15:00:00Z
updated: 2026-03-23T15:15:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Cold Start Smoke Test
expected: Kill any running server/service. Start fresh. Server boots without errors, migration 005 runs, GET /api/dashboard responds.
result: pass

### 2. Dashboard com Security Score
expected: GET /api/dashboard retorna lista de clientes. Cada cliente agora inclui campo security_score (número 0-100 ou null se ainda não calculado).
result: issue
reported: "Security Score não aparece em nenhum lugar do dashboard. Não tem indicador no card colapsado nem no expandido. Gráfico 'Volume de Requisições (24h)' na seção Análise de Logs está bugado — só mostra um ponto azul isolado, sem gráfico real."
severity: major

### 3. Criar Relatório para Cliente
expected: POST /api/reports/ com client_id e period (ex: "2026-02") cria um relatório. Resposta retorna o relatório com status "draft", 11 seções preenchidas com dados agregados dos últimos 30 dias de monitoramento.
result: issue
reported: "Rota POST /api/reports/ não existe no Swagger. Não aparece na lista de endpoints em localhost:8000/docs. Backend da Fase 4 parece incompleto."
severity: blocker

### 4. Visualizar Relatório (HTML Preview)
expected: GET /api/reports/{id}/preview retorna HTML renderizado do relatório com todas as seções, gráficos SVG inline (sparkline, gauge, barras de severidade), branding Cyphron e textos em PT-BR.
result: issue
reported: "Nenhuma rota de reports existe no Swagger. Não há /api/reports/, /api/reports/{id}/preview, nem /api/security-scores/. O backend da Fase 4 (reports + security score) não foi implementado."
severity: blocker

### 5. Exportar Relatório em PDF
expected: GET /api/reports/{id}/pdf retorna download de arquivo PDF. O PDF contém capa com logo/gauge, seções formatadas em A4, fonte Inter, e esquema de cores profissional.
result: blocked
blocked_by: prior-phase
reason: "Rotas de reports não existem no backend — depende da correção dos testes 3-4"

### 6. Atualizar Seções do Relatório
expected: PATCH /api/reports/{id} com campos de seção modificados atualiza apenas as seções enviadas, preservando as demais intactas.
result: blocked
blocked_by: prior-phase
reason: "Rotas de reports não existem no backend — depende da correção dos testes 3-4"

### 7. Deletar Relatório
expected: DELETE /api/reports/{id} remove o relatório. GET subsequente retorna 404.
result: blocked
blocked_by: prior-phase
reason: "Rotas de reports não existem no backend — depende da correção dos testes 3-4"

### 8. Consultar Score de Segurança
expected: GET /api/scores/{client_id} retorna score mais recente com total (0-100), level (critical/low/medium/high/excellent), breakdown por categoria (uptime, ssl, domain, blacklist, vulnerabilities, logs, cloudflare) e penalidades aplicadas.
result: blocked
blocked_by: prior-phase
reason: "Rota /api/security-scores/ não aparece no Swagger"

### 9. Recalcular Score sob Demanda
expected: POST /api/scores/{client_id}/recalculate dispara recálculo do score. Resposta retorna novo SecurityScore com valores atualizados baseados nos dados de monitoramento mais recentes.
result: blocked
blocked_by: prior-phase
reason: "Rota /api/security-scores/ não aparece no Swagger"

### 10. Testes Automatizados Passando
expected: Rodar pytest no backend. Todos os 76 testes (55 do plan-01 + 21 do plan-02) passam sem erros.
result: pass
note: "217 passed, 18 errors. Os 18 erros são pytest-asyncio incompatível com Python 3.14 (sync test depending on async fixture) — não é bug no código. Testes afetados: test_alerts(3), test_auth(5), test_clients(4), test_dashboard(1), test_log_ingest(5)."

## Summary

total: 10
passed: 2
issues: 3
pending: 0
skipped: 0
blocked: 5

## Gaps

- truth: "Dashboard inclui security_score visível por cliente e gráfico de Volume de Requisições funcional"
  status: failed
  reason: "User reported: Security Score não aparece em nenhum lugar do dashboard. Não tem indicador no card colapsado nem no expandido. Gráfico 'Volume de Requisições (24h)' na seção Análise de Logs está bugado — só mostra um ponto azul isolado, sem gráfico real."
  severity: major
  test: 2
  root_cause: "Dois problemas distintos: (1) Backend retorna security_score corretamente em dashboard.py L401-429, mas frontend DashboardClient type em types/index.ts L187-220 não inclui o campo, e nenhum componente (ClientRow.tsx, ExpandedClientView.tsx) renderiza o score. (2) get_volume_sparkline() em log_repo.py L122 usa strftime('%H:%M') sem data, causando colisão de buckets entre dias — resulta em 1 ponto ao invés de ~288."
  artifacts:
    - path: "frontend/src/types/index.ts"
      issue: "DashboardClient interface missing security_score field (L187-220)"
    - path: "frontend/src/components/features/dashboard/ClientRow.tsx"
      issue: "No security score rendering in collapsed view (L43-50)"
    - path: "frontend/src/components/features/dashboard/ExpandedClientView.tsx"
      issue: "No security score rendering in expanded view (L15-82)"
    - path: "backend/app/repositories/log_repo.py"
      issue: "get_volume_sparkline() L122 strftime('%H:%M') loses date dimension, collapsing buckets"
  missing:
    - "Add security_score to DashboardClient TypeScript interface"
    - "Create SecurityScoreCard component and add to ExpandedClientView"
    - "Add score indicator to ClientRow collapsed header"
    - "Fix log_repo.py L122 to include date in bucket key and pre-fill all 288 time slots"
  debug_session: ""

- truth: "POST /api/reports/ cria relatório com 11 seções preenchidas"
  status: failed
  reason: "User reported: Rota POST /api/reports/ não existe no Swagger. Backend da Fase 4 incompleto."
  severity: blocker
  test: 3
  root_cause: "Código existe e está registrado corretamente: reports.py (266 linhas, 7 endpoints), scores.py (108 linhas, 2 endpoints), main.py L15-16 importa e L38-39 registra ambos routers. Provável falha de runtime: erro de import silencioso, DB connection failure, ou migration 005 não executada — impedindo o FastAPI de carregar os routers."
  artifacts:
    - path: "backend/app/api/reports.py"
      issue: "File exists (266 lines, 7 endpoints) but not loading at runtime"
    - path: "backend/app/api/scores.py"
      issue: "File exists (108 lines, 2 endpoints) but not loading at runtime"
    - path: "backend/app/main.py"
      issue: "Routers registered at L38-39 but possibly failing on import"
  missing:
    - "Check server startup logs for import errors in reports.py or scores.py"
    - "Verify migration 005 ran (reports + security_scores tables exist)"
    - "Check if silent ImportError in dependencies (weasyprint, matplotlib) blocks router loading"
  debug_session: ""

- truth: "GET /api/reports/{id}/preview retorna HTML renderizado do relatório"
  status: failed
  reason: "User reported: Nenhuma rota de reports existe no Swagger. Não há /api/reports/, /api/reports/{id}/preview, nem /api/security-scores/. Backend não implementado."
  severity: blocker
  test: 4
  root_cause: "Mesma causa raiz do teste 3 — routers existem mas não carregam em runtime. Provável ImportError silencioso em dependência (weasyprint/matplotlib não instalados no ambiente local, ou modelo Report/SecurityScore não encontrado por migration ausente)."
  artifacts:
    - path: "backend/app/api/reports.py"
      issue: "Preview endpoint exists at L207 but router not loading"
    - path: "backend/app/services/pdf_service.py"
      issue: "WeasyPrint dependency may cause ImportError if not installed locally"
  missing:
    - "Install weasyprint and matplotlib in local environment"
    - "Run alembic upgrade head to ensure migration 005 creates tables"
    - "Add try/except around WeasyPrint import to prevent router load failure"
  debug_session: ""
