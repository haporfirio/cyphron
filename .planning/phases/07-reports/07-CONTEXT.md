# Phase 7: Reports - Context

**Gathered:** 2026-03-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Upgrade do relatório PDF v1.0 para um entregável profissional com marca Cyphron real (logo rhino), seção de conformidade LGPD, gráfico de tendência do security score, envio automático por email ao operador e ao cliente PME, e agendamento mensal via Celery Beat.

Não inclui: portal do cliente, notificações de alerta por email (Fase 8), onboarding wizard (Fase 8), ou mudanças no fluxo de monitoramento.

</domain>

<decisions>
## Implementation Decisions

### Logo e Capa do PDF (RPT-01)

- **D-01:** Logo da capa: imagem `rhino_logo_transparent.png` com texto "Cyphron" abaixo — identidade visual formal e profissional. Layout exato (posicionamento, proporções) a critério do Claude.
- **D-02:** Cover atual usa texto "CYPHRON" — substituir por imagem real. Imagem disponível em `frontend/src/assets/cyphron_logo/rhino_logo_transparent.png`. Para incluir no PDF, o backend precisa ter acesso ao arquivo (copiar para diretório de assets do backend ou embeddar como base64).

### Seção LGPD (RPT-02)

- **D-03:** Conteúdo fixo para todos os clientes — mesmo texto em todos os relatórios. Sem personalização por cliente.
- **D-04:** Tom híbrido: introdução executiva acessível (2-3 parágrafos formais, sem jargão técnico excessivo) + tabela formal mapeando artigos LGPD para as capacidades do Cyphron. Público-alvo: gestor PME sem background em cibersegurança que precisa ver credibilidade e entender o valor.
- **D-05:** Estrutura da tabela (Claude's discretion): "Artigo → O que Cyphron faz" — cliente vê a obrigação legal e o que o serviço entrega para atendê-la. Artigos: 46, 48, 37, 50.
- **D-06:** Posição no relatório: **segunda seção**, logo após o Resumo Executivo — LGPD como argumento forte de abertura do relatório.

### Gráfico de Tendência do Score (RPT-03)

- **D-07:** Tipo: **linha com pontos** — série temporal clássica, fácil de ler.
- **D-08:** Período: **score diário dos últimos 30 dias** — SecurityScore calculado diariamente às 06:30 UTC; 30 pontos mostram evolução granular dentro do mês. Se cliente tiver menos de 30 dias de dados, mostrar o que existir.
- **D-09:** Gerado via `chart_service.py` (padrão já estabelecido) — adicionar nova função `render_score_trend_svg()` ao side das funções existentes (gauge, sparkline, severity_bars).

### Frequência do Relatório Automático (RPT-05)

- **D-10:** **Mensal** — confirmado. Alinhado com ciclo de cobrança e Fase 4 D-02. Alertas em tempo real (Fase 8) demonstram atividade contínua; relatório mensal é o entregável formal que justifica o MRR.
- **D-11:** Agendamento Celery Beat: dia e hora a critério do Claude (sugestão: dia 1 do mês, 08:00 UTC — após score calculation às 06:30). Aplica apenas a clientes com `setup_status = 'active'`.

### Email: Destinatários e Templates (RPT-04, RPT-06)

- **D-12:** Destinatários: operador (Henrique — email configurado via SMTP_FROM ou variável dedicada) **sempre** + cliente PME quando `email_report_enabled = True` no modelo Client.
- **D-13:** Geração manual: botão "Gerar e Enviar" no dashboard com opção de não enviar email. Operador controla se dispara email ao gerar manualmente.
- **D-14:** Template email: **curto e formal** — assunto padronizado ("Relatório de Segurança Mensal — [Cliente] — Mmm/YYYY"), saudação formal, 2-3 linhas mencionando o score do mês, PDF em anexo. Logo Cyphron no header do email.
- **D-15:** Template HTML de email como arquivo Jinja2 em `backend/app/templates/email/report.html` — padrão de template file (não inline como o reset de senha atual).

### Claude's Discretion

- Layout exato da capa PDF (posicionamento do logo, espaçamentos, proporções)
- Mapeamento específico artigo-feature na tabela LGPD (quais features cobrem quais artigos)
- Dia exato do mês para o agendamento Celery Beat mensal
- Estrutura HTML/CSS do template de email (header, body, footer)
- Como embeddar a imagem do logo no PDF (base64 inline vs. arquivo no backend)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements desta fase
- `.planning/REQUIREMENTS.md` — RPT-01, RPT-02, RPT-03, RPT-04, RPT-05, RPT-06

### Project Context
- `.planning/PROJECT.md` — Core value (relatórios justificam MRR), LGPD como diferencial, Resend como SMTP provider
- `.planning/ROADMAP.md` §Phase 7 — Goal e success criteria

### Prior Phase Decisions
- `.planning/phases/04-reports-and-score/04-CONTEXT.md` — Todas as decisões visuais do PDF (D-13 tema claro, D-14 branding, D-15 gráficos), editor do operador, score calculation
- `.planning/phases/06-infrastructure/06-CONTEXT.md` — Client model fields (D-15 `email`, D-16 `email_report_enabled`, D-17 `setup_status`), SMTP via Resend

### Código existente — base de implementação
- `backend/app/services/pdf_service.py` — PDF generation (WeasyPrint + xhtml2pdf fallback), render_html(), render_pdf()
- `backend/app/services/chart_service.py` — SVG charts (gauge, sparkline, severity_bars) — adicionar render_score_trend_svg()
- `backend/app/templates/report/` — Jinja2 templates: base.html, cover.html, styles.css, sections/*.html
- `backend/app/utils/email.py` — fastapi-mail SMTP (padrão para email de relatório)
- `backend/app/models/report.py` — Report model (status, sections, security_score, score_breakdown)
- `backend/app/models/security_score.py` — SecurityScore model (client_id, total, level, categories, calculated_at) — fonte de dados para gráfico de tendência
- `backend/app/models/client.py` — Client model com email, email_report_enabled, setup_status (Fase 6)
- `backend/app/celery_app.py` — Beat schedule (adicionar monthly report task)
- `backend/requirements.txt` — weasyprint já incluído
- `frontend/src/assets/cyphron_logo/rhino_logo_transparent.png` — Logo para capa do PDF

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **pdf_service.py**: PdfService.render_html() e render_pdf() já funcionais. Cover usa texto "CYPHRON" — modificar cover.html para usar imagem.
- **chart_service.py**: render_gauge_svg(), render_sparkline_svg(), render_severity_bars_svg() — adicionar render_score_trend_svg() seguindo o mesmo padrão.
- **email.py**: _get_mail_config() + FastMail pattern com fastapi-mail — reutilizar para função send_report_email().
- **SecurityScore model**: campo `calculated_at` permite query dos últimos N dias de scores por cliente para o gráfico de tendência.
- **11 section templates**: executivo, score, uptime, ssl, domain, blacklist, logs, cves, cloudflare, ai_summary, recommendations — adicionar `lgpd.html` como nova seção.
- **Client.email + email_report_enabled**: Campos prontos da Fase 6 para controlar envio de email.

### Established Patterns
- **Chart generation**: Funções síncronas em chart_service.py retornando string SVG — seguir para score trend
- **PDF async**: render_pdf() chamado via asyncio.to_thread() nos endpoints (Fase 4 decisão)
- **Email SMTP**: fastapi-mail ConnectionConfig lazy-init com fallback gracioso (log warning se não configurado)
- **Celery Beat**: crontab() na CELERYBEAT_SCHEDULE dict em celery_app.py — padrão para task mensal
- **Template HTML email**: Atualmente inline no send_password_reset_email() — migrar para arquivo Jinja2 (D-15)

### Integration Points
- `cover.html` — substituir div.cover-logo com tag `<img>` do logo rhino
- `chart_service.py` — nova função render_score_trend_svg()
- `backend/app/templates/report/sections/` — adicionar `lgpd.html`
- `backend/app/templates/email/` — criar diretório e template `report.html`
- `backend/app/utils/email.py` — adicionar send_report_email()
- `backend/app/celery_app.py` — adicionar task mensal de geração de relatórios
- `backend/app/api/reports.py` — botão "Gerar e Enviar" com flag send_email opcional

</code_context>

<specifics>
## Specific Ideas

- Logo formal: rhino foto + "Cyphron" abaixo na capa — nível consultoria séria (CrowdStrike/Deloitte), não texto estilizado
- Seção LGPD como argumento de venda, não apêndice burocrático — por isso vai logo após o Resumo Executivo
- Gestor PME deve conseguir ler o relatório completo e entender que está protegido — tom formal mas acessível, sem jargão técnico excessivo
- Score diário dos últimos 30 dias no gráfico mostra que Cyphron trabalhou todos os dias do mês — justifica MRR visualmente
- Relatório mensal + alertas em tempo real (Fase 8) = cliente "sente" o serviço continuamente, relatório é só o fechamento formal

</specifics>

<deferred>
## Deferred Ideas

- Relatório quinzenal — discutido, optou-se por mensal. Pode ser reconsiderado após feedback do primeiro cliente
- Relatório com "top 3 achados" no corpo do email — decidiu-se email curto; detalhe no PDF

</deferred>

---

*Phase: 07-reports*
*Context gathered: 2026-03-27*
