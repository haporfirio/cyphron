# Requirements: Cyphron v3.0 SaaS Self-Service

**Defined:** 2026-04-01
**Core Value:** Cada empresa PME acessa seu proprio dashboard com analises de seguranca e sugestoes de remediacao da IA, sem precisar de time tecnico.

## v3.0 Requirements

Requirements para transformacao SaaS self-service multi-tenant. Cada um mapeia a fases do roadmap.

### Multi-Tenancy & Isolamento

- [ ] **TENANT-01**: Todas as tabelas do banco aplicam RLS que restringe acesso apenas ao tenant autenticado
- [x] **TENANT-02**: Todo endpoint da API valida que o recurso pertence ao tenant do usuario autenticado
- [ ] **TENANT-03**: Tasks do Celery processam dados com escopo por tenant sem contaminacao cruzada
- [ ] **TENANT-04**: Migracoes adicionam indexes em tenant_id nas tabelas de alto volume (access_logs, monitor results)

### Autenticacao & Conta

- [ ] **AUTH-01**: Usuario pode se cadastrar como cliente com email e senha
- [ ] **AUTH-02**: Usuario recebe verificacao de email apos cadastro
- [ ] **AUTH-03**: Usuario pode redefinir senha via link de email
- [ ] **AUTH-04**: Sessao do usuario persiste apos refresh do browser
- [ ] **AUTH-05**: Auth de operador (admin) e cliente sao separados com roles distintos
- [ ] **AUTH-06**: Usuario pode editar informacoes de perfil (nome, email)
- [ ] **AUTH-07**: Usuario pode alterar senha nas configuracoes da conta
- [ ] **AUTH-08**: Usuario pode configurar preferencias de notificacao (alertas por email, limites de severidade)

### Dashboard do Cliente

- [x] **DASH-01**: Cliente pode ver seu score de seguranca (0-100) com grafico de tendencia
- [x] **DASH-02**: Cliente pode ver alertas ativos com indicadores de severidade
- [ ] **DASH-03**: Cliente pode ver cards de status de monitoramento (uptime, SSL, dominio, DNSBL)
- [ ] **DASH-04**: Cliente pode ver o ultimo resumo AI em portugues nao-tecnico
- [x] **DASH-05**: Cliente pode acessar lista de relatorios PDF gerados com download
- [ ] **DASH-06**: Relatorios mensais sao auto-gerados e aparecem no dashboard do cliente

### AI & Remediacao

- [x] **REMED-01**: Resumos AI para clientes sao escritos em portugues nao-tecnico ("O que aconteceu" + "O que fazer")
- [x] **REMED-02**: Cliente pode ver sugestoes de remediacao por finding (CVE, alerta)
- [x] **REMED-03**: Cliente pode ver AI Security Advisor mensal com recomendacoes priorizadas

### Vulnerability / CVE

- [x] **VULN-01**: CVE findings visiveis no dashboard do cliente com collapse-by-technology e ordenacao por severity (critical > high > medium > low), filtros de severity e technology, link NVD por CVE. Endpoint `/api/client/cves` filtrado por JWT + RLS defense-in-depth.

### LGPD Compliance

- [ ] **LGPD-01**: Cliente pode ver dashboard interativo mapeando atividades de monitoramento aos artigos da LGPD (46, 48, 37, 50)
- [ ] **LGPD-02**: Dashboard LGPD mostra status de conformidade em tempo real baseado nos monitoramentos ativos

### Signup & Onboarding

- [ ] **ONBRD-01**: Usuario pode ver landing page com info do produto e opcoes de plano
- [ ] **ONBRD-02**: Usuario pode selecionar um plano durante o signup
- [ ] **ONBRD-03**: Apos signup, usuario e guiado por wizard de onboarding (empresa, dominio, endpoints, Cloudflare opcional, confirmacao)
- [ ] **ONBRD-04**: Wizard valida alcancabilidade do dominio
- [ ] **ONBRD-05**: Usuario pode verificar propriedade do dominio via registro DNS TXT
- [ ] **ONBRD-06**: Apos conclusao do onboarding, monitoramento inicia automaticamente

### Painel Admin

- [x] **ADMIN-01**: Admin pode ver metricas da plataforma (total clientes, MRR estimado, distribuicao de planos, signups recentes)
- [x] **ADMIN-02**: Admin pode gerenciar planos/tiers (criar, editar, desativar)
- [x] **ADMIN-03**: Admin pode ver overview de clientes (nome, plano, status) SEM acessar dados de seguranca
- [x] **ADMIN-04**: Admin pode ver saude do sistema (tasks Celery, status de monitoramento)
- [x] **ADMIN-05**: Admin pode gerar relatorios manualmente via pagina `/admin/relatorios` que monta os componentes existentes (CreateReportDialog, ReportList, ReportEditor, DeleteReportDialog)

### Billing & Planos

- [ ] **BILL-01**: Banco suporta modelo de planos/tiers com limites de features (dominios, endpoints, frequencia)
- [ ] **BILL-02**: Plano do cliente determina limites de acesso a features
- [ ] **BILL-03**: Cliente pode ver seu plano atual e uso
- [x] **BILL-04**: Integracao Stripe permite processamento de pagamento automatizado (Phase 14-04: smoke test E2E validado com cartao 4242; webhooks subscription.created + invoice.paid processam corretamente)
- [x] **BILL-05**: Cliente pode assinar e pagar via Stripe Checkout (Phase 14-04: cartao funcional, PIX deferido para producao quando CNPJ verificado)

### Seguranca

- [x] **SEC-01**: Cada fase inclui revisao de seguranca do codigo novo (OWASP top 10, IDOR, injection)
- [ ] **SEC-02**: Fase final inclui auditoria de seguranca abrangente (validacao RLS, headers, simulacao de pentest)
- [ ] **SEC-03**: Cloudflare WAF e Access policies configurados para producao
- [ ] **SEC-04**: Todos os endpoints client-facing possuem rate limiting

### Data Integrity

- [x] **DATA-01**: Todos os endpoints API de UPDATE/DELETE devem chamar `session.commit()` (nao apenas `session.flush()`) — regressao da Fase 13 coberta por `test_session_flush_regression.py`
- [x] **DATA-02**: Seed scripts NAO criam fixtures de demo ("Demo Corp" etc) que poluem metricas de admin — regressao coberta por `test_seeds_no_demo_corp.py`

## v3.x Requirements

Deferred para apos validacao com primeiros 5-10 clientes.

### Futuras Melhorias

- **NOTIF-01**: Usuario recebe notificacoes in-app no dashboard
- **NOTIF-02**: Usuario pode configurar digest diario/semanal vs imediato
- **MULTI-01**: Organizacao pode convidar membros com roles (admin, viewer)
- **MULTI-02**: Organizacao pode gerenciar permissoes por membro

## Out of Scope

Explicitamente excluido. Documentado para prevenir scope creep.

| Feature | Reason |
|---------|--------|
| White-label para consultores | Modelo de negocio nao validado, complexidade desproporcional |
| Real-time WebSocket dashboard | PMEs checam dashboard semanalmente, custo de infra sem valor de retencao |
| Full SIEM correlation | Produto foca em web security monitoring para PMEs, nao e SIEM |
| Intervalos custom de monitoramento por cliente | Intervalos fixos suficientes para <50 clientes |
| App mobile | Web responsivo com shadcn/ui suficiente, PWA como fallback |
| i18n (English) | Foco mercado brasileiro, expansao US e milestone futuro |
| Self-service troca de plano | Admin altera manualmente para <50 clientes |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| TENANT-01 | Phase 9 | Pending |
| TENANT-02 | Phase 9 | Complete |
| TENANT-03 | Phase 9 | Pending |
| TENANT-04 | Phase 9 | Pending |
| AUTH-01 | Phase 9 | Pending |
| AUTH-02 | Phase 9 | Pending |
| AUTH-03 | Phase 9 | Pending |
| AUTH-04 | Phase 9 | Pending |
| AUTH-05 | Phase 9 | Pending |
| AUTH-06 | Phase 10 | Pending |
| AUTH-07 | Phase 10 | Pending |
| AUTH-08 | Phase 10 | Pending |
| DASH-01 | Phase 10 | Complete |
| DASH-02 | Phase 10 | Complete |
| DASH-03 | Phase 10 | Pending |
| DASH-04 | Phase 10 | Pending |
| DASH-05 | Phase 10 | Complete |
| DASH-06 | Phase 10 | Pending |
| REMED-01 | Phase 10 | Complete |
| REMED-02 | Phase 10 | Complete |
| REMED-03 | Phase 10 | Complete |
| LGPD-01 | Phase 10 | Pending |
| LGPD-02 | Phase 10 | Pending |
| ONBRD-01 | Phase 11 | Pending |
| ONBRD-02 | Phase 11 | Pending |
| ONBRD-03 | Phase 11 | Pending |
| ONBRD-04 | Phase 11 | Pending |
| ONBRD-05 | Phase 11 | Pending |
| ONBRD-06 | Phase 11 | Pending |
| ADMIN-01 | Phase 12 | Complete |
| ADMIN-02 | Phase 12 | Complete |
| ADMIN-03 | Phase 12 | Complete |
| ADMIN-04 | Phase 12 | Complete |
| BILL-01 | Phase 12 | Pending |
| BILL-02 | Phase 12 | Pending |
| BILL-03 | Phase 12 | Pending |
| BILL-04 | Phase 14-04 | Complete |
| BILL-05 | Phase 14-04 | Complete |
| SEC-01 | Phase 13 (cross-cutting: applies to Phases 9-12) | Complete |
| SEC-02 | Phase 13 | Pending |
| SEC-03 | Phase 13 | Pending |
| SEC-04 | Phase 13 | Pending |
| VULN-01 | Phase 14 (14-01-PLAN) | Complete |
| ADMIN-05 | Phase 14 (14-03-PLAN) | Complete |
| DATA-01 | Phase 14 (14-05-PLAN) | Complete |
| DATA-02 | Phase 14 (14-05-PLAN) | Complete |

**Coverage:**
- v3.0 requirements: 46 total (42 original + VULN-01 + ADMIN-05 + DATA-01 + DATA-02 added in Phase 14)
- Mapped to phases: 46
- Unmapped: 0

**Phase 14 also reinforces:** REMED-03 (14-02, Monthly Advisor funcional), ADMIN-03 (14-03, activate button), DASH-05 (14-03, AdminReports page), BILL-04/BILL-05 (14-04, Stripe E2E), ADMIN-01 (14-05, recent signups validation) — these were originally mapped to earlier phases but have gap closure in Phase 14.

---
*Requirements defined: 2026-04-01*
*Last updated: 2026-04-01 after roadmap creation (traceability populated)*
