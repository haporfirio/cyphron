---
status: complete
phase: 04-reports-and-score
source: [04-01-SUMMARY.md, 04-02-SUMMARY.md, 04-03-SUMMARY.md, 04-04-SUMMARY.md]
started: 2026-03-27T12:00:00Z
completed: 2026-03-28T00:00:00Z
---

## Tests

### 1. Cold Start Smoke Test
expected: Kill any running server/service. Start fresh. Server boots without errors, migrations complete, and all /api/reports/ and /api/scores/ routes appear in Swagger (localhost:8080/docs).
result: pass

### 2. Dashboard com Security Score
expected: Abrir dashboard. No card colapsado do cliente, aparece um badge/pill com o score numérico (0-100) colorido por nível. Ao expandir o card, aparece um SecurityScoreCard com gauge, categorias com barras de progresso, penalidades (se houver) e timestamp. Textos em PT-BR.
result: pass

### 3. Gráfico Volume de Requisições (24h) + Sistema de Monitores
expected: Na seção Análise de Logs do dashboard expandido, o gráfico de Volume de Requisições mostra uma linha contínua com ~288 pontos (5min intervals) ao longo de 24h, sem colapsar em 1 ponto só. Monitores executam verificações reais e dashboard reflete dados atualizados.
result: pass
notes: |
  Blocker resolvido (commit 44d9cfd). 4 causas raiz corrigidas:
  RC-1: Celery Worker/Beat conectividade verificada
  RC-2: selectinload() adicionado em base.py get_all_clients_with_relations()
  RC-3: get_uptime_percentage() retorna None quando sem dados (dashboard mostra "Sem dados recentes")
  RC-4: Per-client monitor tasks criadas para first-check imediato

### 4. Criar Relatório (POST /api/reports/)
expected: POST /api/reports/ com client_id e period (ex: "2026-02") cria relatório. Resposta retorna report com status "draft" e 12 seções preenchidas (incluindo seção LGPD) com dados agregados dos últimos 30 dias.
result: pass

### 5. Visualizar Relatório HTML (GET /api/reports/{id}/preview)
expected: GET /api/reports/{id}/preview retorna HTML renderizado com todas as 12 seções, gráficos SVG inline (sparkline, gauge, barras de severidade), branding Cyphron e textos em PT-BR.
result: pass

### 6. Exportar Relatório PDF (GET /api/reports/{id}/pdf)
expected: GET /api/reports/{id}/pdf retorna download de arquivo PDF gerado via Playwright. O PDF contém capa com logo/gauge, seções formatadas em A4, fonte Inter, esquema de cores profissional.
result: pass

### 7. Atualizar Seções do Relatório (PATCH /api/reports/{id})
expected: PATCH /api/reports/{id} com campos de seção modificados atualiza apenas as seções enviadas, preservando as demais intactas.
result: pass

### 8. Deletar Relatório (DELETE /api/reports/{id})
expected: DELETE /api/reports/{id} remove o relatório. GET subsequente retorna 404.
result: pass

### 9. Consultar Score de Segurança (GET /api/scores/{client_id})
expected: GET /api/scores/{client_id} retorna score mais recente com total (0-100), level, breakdown por categoria e penalidades aplicadas.
result: pass

### 10. Recalcular Score (POST /api/scores/{client_id}/recalculate)
expected: POST /api/scores/{client_id}/recalculate dispara recálculo. Resposta retorna novo SecurityScore com valores atualizados.
result: pass

## Summary

total: 10
passed: 10
issues: 0
pending: 0
skipped: 0
blocked: 0

## Notes

- PDF engine: Playwright (migrado de WeasyPrint em commit 657e7c8)
- Backend porta: 8080 (migrado de 8000 em commit 9d441ad)
- Relatório contém 12 seções (seção LGPD adicionada na fase 07)
- Blocker do teste 3 (monitores parados) resolvido na fase 04 (commit 44d9cfd)
