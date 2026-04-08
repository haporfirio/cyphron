# Roadmap: Cyphron

## Milestones

- ✅ **v1.0 MVP** -- Phases 1-4 (shipped 2026-03-24) -- [archive](milestones/v1.0-ROADMAP.md)
- 🚧 **v2.0 Client-Ready** -- Phases 5-8 (in progress)

## Phases

<details>
<summary>✅ v1.0 MVP (Phases 1-4) -- SHIPPED 2026-03-24</summary>

- [x] Phase 1: Foundation (5/5 plans) -- Auth, client CRUD, dashboard shell
- [x] Phase 2: Simple Monitors (5/5 plans) -- Uptime, SSL, domain, blacklist
- [x] Phase 3: Deep Monitoring (9/9 plans) -- Log analysis, CVE scan, Cloudflare, AI summaries
- [x] Phase 4: Reports and Score (4/4 plans) -- PDF reports, security score 0-100

</details>

### v2.0 Client-Ready

- [ ] **Phase 5: Security Hardening** - Codebase seguro para receber dados reais de clientes
- [ ] **Phase 6: Infrastructure** - Infraestrutura de producao com zero-trust e banco gerenciado
- [ ] **Phase 7: Reports** - Relatorios profissionais com marca Cyphron, LGPD e envio por email
- [ ] **Phase 8: Client Operations** - Fluxo operacional completo: onboarding, alertas e teste E2E

## Phase Details

### Phase 5: Security Hardening
**Goal**: A aplicacao e segura o suficiente para processar dados reais de clientes sem risco de exposicao de credenciais, sessoes ou informacoes internas
**Depends on**: Phase 4 (v1.0 complete)
**Requirements**: HARD-01, HARD-02, HARD-03, HARD-04, HARD-05, HARD-06, HARD-07, HARD-08, HARD-09, HARD-10
**Success Criteria** (what must be TRUE):
  1. Operador acessa o dashboard e recebe headers de seguranca (CSP, HSTS, X-Frame-Options, X-Content-Type-Options) em todas as respostas HTTP
  2. Tentativas de login em excesso (>10/min do mesmo IP) sao bloqueadas com HTTP 429, e endpoints sensiveis da API tambem sao protegidos por rate limiting
  3. Toda acao mutavel do operador (criar cliente, editar configuracao, resolver alerta) gera log de auditoria consultavel com usuario, IP, acao e timestamp
  4. Credenciais de clientes (API keys, Cloudflare tokens) sao criptografadas at-rest no banco -- consultar o banco diretamente mostra valores cifrados, nao texto plano
  5. A aplicacao recusa iniciar se SECRET_KEY for o valor default, erros em producao nao expoe stack traces, JWT usa PyJWT, e reset de senha invalida sessoes ativas
**Plans:** 4 plans

Plans:
- [x] 05-01-PLAN.md -- Config validation, security headers, PyJWT migration, error handler
- [x] 05-02-PLAN.md -- Rate limiting expansion and Pydantic input validation hardening
- [x] 05-03-PLAN.md -- Fernet credential encryption with hash-based lookup and session invalidation
- [x] 05-04-PLAN.md -- Audit logging for all mutating operations with Celery cleanup

### Phase 6: Infrastructure
**Goal**: Cyphron roda em infraestrutura de producao com banco gerenciado (Supabase), acesso zero-trust (Cloudflare Tunnel + Access) e nenhuma porta inbound exposta
**Depends on**: Phase 5
**Requirements**: INFRA-01, INFRA-02, INFRA-03, INFRA-04, INFRA-05, INFRA-06, INFRA-07, INFRA-08
**Success Criteria** (what must be TRUE):
  1. Operador acessa o dashboard exclusivamente via Cloudflare Access (email OTP) -- nao existe URL publica direta para o backend
  2. Dados persistem no Supabase com backups automaticos -- Docker Compose de producao nao roda container Postgres local e nao expoe portas de Postgres, Redis ou backend
  3. Celery workers (async e sync) executam tasks de monitoramento conectados ao Supabase sem erros de conexao WAN (pool_recycle + pool_pre_ping configurados)
  4. Backend valida JWT do Cloudflare Access server-side em todas as requests, e rate limiting usa CF-Connecting-IP como chave (nao IP interno do Docker)
  5. Modelo Client possui campos email, email_alerts_enabled, email_report_enabled e setup_status para suportar fases seguintes
**Plans:** 3 plans

Plans:
- [x] 06-01-PLAN.md -- Database pool tuning, rate limiter CF-Connecting-IP, Alembic entrypoint
- [x] 06-02-PLAN.md -- Docker Compose prod rewrite, CF Tunnel/Access JWT middleware, nginx prod config
- [x] 06-03-PLAN.md -- Client model extension and contact_email->email rename across all layers

### Phase 7: Reports
**Goal**: Relatorios PDF profissionais com marca Cyphron e secao LGPD sao gerados e enviados automaticamente por email com templates HTML polidos
**Depends on**: Phase 6
**Requirements**: RPT-01, RPT-02, RPT-03, RPT-04, RPT-05, RPT-06
**Success Criteria** (what must be TRUE):
  1. Relatorio PDF gerado tem cover page com marca Cyphron, layout profissional polido e secao de conformidade LGPD mapeando capacidades para artigos especificos (46, 48, 37, 50)
  2. Relatorio PDF inclui grafico de tendencia do security score ao longo do tempo mostrando evolucao mensal
  3. Apos geracao do relatorio, operador e/ou cliente recebem email automatico com o PDF anexado, usando template HTML profissional com marca Cyphron
  4. Celery Beat gera relatorio mensal automaticamente na data configurada sem intervencao do operador
**Plans:** 3 plans

Plans:
- [x] 07-01-PLAN.md -- PDF branding (rhino logo cover), LGPD compliance section, score trend chart
- [ ] 07-02-PLAN.md -- Email delivery with HTML template and API send_email option
- [ ] 07-03-PLAN.md -- Celery Beat monthly report generation and email automation

### Phase 8: Client Operations
**Goal**: Operador pode cadastrar um cliente real via wizard guiado, cliente recebe alertas por email com recomendacao AI, e o fluxo completo funciona end-to-end
**Depends on**: Phase 7
**Requirements**: OPS-01, OPS-02, OPS-03, OPS-04, OPS-05
**Success Criteria** (what must be TRUE):
  1. Operador adiciona novo cliente via wizard multi-step que valida endpoint acessivel, token Cloudflare valido e WAF nao bloqueando IP do monitor em cada etapa
  2. Quando alerta critico e gerado, cliente recebe email automatico com explicacao em linguagem clara e recomendacao de acao gerada por IA
  3. Fluxo completo testado end-to-end com dados reais: onboarding de cliente -> monitoramento ativo -> alerta gerado -> email enviado -> relatorio mensal entregue
**Plans:** 4 plans

Plans:
- [x] 08-01-PLAN.md -- Wizard validation endpoints, ClientCreate extension, setup_status badge
- [x] 08-02-PLAN.md -- Alert email service with AI reformulation, Jinja2 template, dispatch hook
- [x] 08-03-PLAN.md -- Onboarding wizard UI (3-step with per-step validation)
- [x] 08-04-PLAN.md -- E2E pytest suite covering full client lifecycle

## Progress

**Execution Order:**
Phases execute in numeric order: 5 -> 6 -> 7 -> 8

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Foundation | v1.0 | 5/5 | Complete | 2026-03-20 |
| 2. Simple Monitors | v1.0 | 5/5 | Complete | 2026-03-21 |
| 3. Deep Monitoring | v1.0 | 9/9 | Complete | 2026-03-22 |
| 4. Reports and Score | v1.0 | 4/4 | Complete | 2026-03-24 |
| 5. Security Hardening | v2.0 | 4/4 | Complete | 2026-03-26 |
| 6. Infrastructure | v2.0 | 3/3 | Complete | 2026-03-27 |
| 7. Reports | v2.0 | 1/3 | In progress | - |
| 8. Client Operations | v2.0 | 4/4 | Complete | 2026-03-28 |
