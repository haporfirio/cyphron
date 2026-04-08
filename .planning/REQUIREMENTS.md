# Requirements: Cyphron v2.0 Client-Ready

**Defined:** 2026-03-25
**Core Value:** Operador (Henrique) monitora multiplos clientes em um unico dashboard seguro e gera relatorios profissionais que demonstram diligencia tecnica perante a LGPD, justificando a cobranca mensal.

## v2.0 Requirements

Requirements for client-ready release. Each maps to roadmap phases.

### Hardening de Seguranca

- [x] **HARD-01**: Operador recebe headers HTTP de seguranca em todas as respostas (CSP, HSTS, X-Frame-Options, X-Content-Type-Options)
- [x] **HARD-02**: Endpoints de autenticacao sao protegidos por rate limiting (max tentativas por IP/minuto)
- [x] **HARD-03**: Endpoints sensiveis (API, admin) sao protegidos por rate limiting
- [x] **HARD-04**: Todas as entradas da API sao validadas com limites de tamanho e padroes regex nos modelos Pydantic
- [x] **HARD-05**: Toda acao mutavel do operador gera log de auditoria estruturado (usuario, IP, acao, timestamp)
- [x] **HARD-06**: Aplicacao recusa iniciar se SECRET_KEY nao estiver configurada ou for o valor default
- [x] **HARD-07**: Credenciais de clientes (API keys, Cloudflare tokens) sao criptografadas at-rest com Fernet
- [x] **HARD-08**: Sessoes ativas sao invalidadas quando operador reseta senha
- [x] **HARD-09**: JWT usa PyJWT em vez de python-jose (abandonado desde 2021)
- [x] **HARD-10**: Respostas de erro em producao nao expoe stack traces ou detalhes internos

### Infraestrutura

- [x] **INFRA-01**: Banco de dados migrado para Supabase com conexao direta (port 5432) e backups automaticos
- [x] **INFRA-02**: Celery workers (async e sync) conectam ao Supabase com pool_recycle e pool_pre_ping para estabilidade WAN
- [x] **INFRA-03**: Cloudflare Tunnel configurado via container cloudflared no Docker Compose sem portas inbound
- [x] **INFRA-04**: Cloudflare Access protege o dashboard com autenticacao zero-trust (email OTP)
- [x] **INFRA-05**: Backend valida JWT do Cloudflare Access server-side em todas as requests (exceto paths isentos)
- [x] **INFRA-06**: Rate limiting usa CF-Connecting-IP como chave quando atras do Tunnel (nao Docker IP)
- [x] **INFRA-07**: Docker Compose de producao nao expoe portas de Postgres, Redis ou backend
- [x] **INFRA-08**: Modelo Client estendido com campos email, email_alerts_enabled, email_report_enabled, setup_status

### Relatorios

- [ ] **RPT-01**: Relatorio PDF tem design profissional com marca Cyphron, cover page e layout polido
- [ ] **RPT-02**: Relatorio PDF inclui secao de conformidade LGPD mapeando capacidades de monitoramento para artigos especificos (46, 48, 37, 50)
- [ ] **RPT-03**: Relatorio PDF inclui grafico de tendencia do security score ao longo do tempo
- [ ] **RPT-04**: Relatorio PDF e enviado automaticamente por email ao operador e/ou cliente apos geracao
- [ ] **RPT-05**: Geracao de relatorio mensal e agendada automaticamente via Celery Beat
- [ ] **RPT-06**: Templates de email sao profissionais em HTML com marca Cyphron

### Operacao com Cliente

- [x] **OPS-01**: Operador pode adicionar cliente via wizard de onboarding multi-step com validacao em cada etapa
- [x] **OPS-02**: Onboarding valida endpoint acessivel, token Cloudflare valido e WAF nao bloqueia IP do monitor
- [x] **OPS-03**: Alertas criticos geram email automatico ao cliente com explicacao em linguagem clara e recomendacao de acao
- [x] **OPS-04**: Emails de alerta incluem recomendacao gerada por IA (reutilizando engine de AI summaries existente)
- [x] **OPS-05**: Fluxo completo testado end-to-end com dados reais do primeiro cliente (onboarding -> monitoramento -> alerta -> relatorio)

## Future Requirements

Deferred to v3.0+. Tracked but not in current roadmap.

### Multi-tenant / Plataforma

- **PLAT-01**: Clientes podem acessar portal read-only com seus proprios dados
- **PLAT-02**: White-label theming para consultores revendedores
- **PLAT-03**: RBAC com roles diferenciados (operador, viewer, admin)

### Expansao

- **EXP-01**: Suporte a internacionalizacao (i18n) para mercado americano
- **EXP-02**: Integracao com sistema de billing/invoicing

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Client login portal | Multi-tenant complexity nao justificada para 1-5 clientes |
| White-label theming | So faz sentido com parceiros revendedores (Fase 2 negocio) |
| RBAC | Operador unico, nao ha roles para gerenciar |
| Real-time WebSocket alerts | Telegram + email suficiente; complexidade desnecessaria |
| Billing/invoicing | Preocupacao separada; usar ferramenta externa |
| Custom monitoring intervals | UI e Celery scheduling complexity desnecessaria para 1-5 clientes |
| i18n | Todos os clientes sao PMEs brasileiras |
| App mobile | Dashboard web responsivo suficiente para operador solo |
| Site institucional | Codebase separada, nao faz parte deste milestone |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| HARD-01 | Phase 5 | Complete |
| HARD-02 | Phase 5 | Complete |
| HARD-03 | Phase 5 | Complete |
| HARD-04 | Phase 5 | Complete |
| HARD-05 | Phase 5 | Complete |
| HARD-06 | Phase 5 | Complete |
| HARD-07 | Phase 5 | Complete |
| HARD-08 | Phase 5 | Complete |
| HARD-09 | Phase 5 | Complete |
| HARD-10 | Phase 5 | Complete |
| INFRA-01 | Phase 6 | Complete |
| INFRA-02 | Phase 6 | Complete |
| INFRA-03 | Phase 6 | Complete |
| INFRA-04 | Phase 6 | Complete |
| INFRA-05 | Phase 6 | Complete |
| INFRA-06 | Phase 6 | Complete |
| INFRA-07 | Phase 6 | Complete |
| INFRA-08 | Phase 6 | Complete |
| RPT-01 | Phase 7 | Pending |
| RPT-02 | Phase 7 | Pending |
| RPT-03 | Phase 7 | Pending |
| RPT-04 | Phase 7 | Pending |
| RPT-05 | Phase 7 | Pending |
| RPT-06 | Phase 7 | Pending |
| OPS-01 | Phase 8 | Complete |
| OPS-02 | Phase 8 | Complete |
| OPS-03 | Phase 8 | Complete |
| OPS-04 | Phase 8 | Complete |
| OPS-05 | Phase 8 | Complete |

**Coverage:**
- v2.0 requirements: 29 total
- Mapped to phases: 29
- Unmapped: 0

---
*Requirements defined: 2026-03-25*
*Last updated: 2026-03-26 after roadmap creation*
