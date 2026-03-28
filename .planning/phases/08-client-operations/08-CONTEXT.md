# Phase 8: Client Operations - Context

**Gathered:** 2026-03-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Camada operacional para o primeiro cliente real: wizard multi-step de onboarding guiado com validação em tempo real, emails de summary de alertas críticos ao cliente PME com recomendação AI em português formal acessível, e suite de testes pytest E2E cobrindo o fluxo completo de ponta a ponta.

Não inclui: remediação automática de problemas (próximo milestone), portal do cliente, relatórios adicionais, ou mudanças no fluxo de monitoramento existente.

</domain>

<decisions>
## Implementation Decisions

### Wizard de Onboarding (OPS-01, OPS-02)

- **D-01:** O wizard é um fluxo **separado** do ClientForm existente. Wizard = criar novo cliente. ClientForm existente = editar cliente já cadastrado. Dois fluxos distintos, sem refactor do form de edição.

- **D-02:** Estrutura em **3 steps**:
  - **Step 1 — Info básica:** Nome do cliente + email (para alertas e relatórios)
  - **Step 2 — Domínios e endpoints:** Domínios (WHOIS, SSL) + endpoints (uptime). Validação de acesso ao clicar "Avançar".
  - **Step 3 — Configuração de monitoramento:** Cloudflare token (opcional, com validação ao avançar), API key para log ingest (opcional), toggles `email_alerts_enabled` e `email_report_enabled`

- **D-03:** Validação (OPS-02) acontece **ao clicar "Avançar"** em cada step — não no final. Se falhar, mostra erro inline e bloqueia avanço. Feedback imediato enquanto operador ainda está configurando.

- **D-04:** Ao **concluir o wizard**, `setup_status` muda automaticamente de `'pending'` para `'active'`. Monitoramento inicia automaticamente. Clientes abandonados no meio do wizard ficam em `'pending'` (visíveis na lista mas inativos).

- **D-05:** Badge de `setup_status` visível na lista de clientes no dashboard — `'Ativo'`, `'Pendente'`, `'Suspenso'`. Campo já existe no backend (Fase 6), apenas expor na UI.

### Email de Alerta ao Cliente (OPS-03)

- **D-06:** Modelo: **summary agrupado por janela de incidente**. Quando surgem alertas críticos, o sistema aguarda uma janela de tempo (ex: 15 minutos) para agrupar todos os alertas do mesmo incidente em 1 único email. Cliente recebe 1 email bem estruturado, não N emails separados.

- **D-07:** Severidade de trigger: **CRITICAL**. Alertas HIGH e abaixo vão apenas para Telegram do operador, não geram email ao cliente.

- **D-08:** Anti-flapping: reutilizar a lógica de dedup/escalação já existente no `monitor_service.py`. Se o mesmo alerta ficar oscilando, cliente não recebe spam.

- **D-09:** Envio **automático** quando `email_alerts_enabled = True` no cliente. Sem aprovação manual do operador. Operador recebe **CC automático** de cada email enviado ao cliente (sabe o que o cliente recebeu, pode acompanhar).

- **D-10:** Cyphron **não faz remediação** (apenas detecção, monitoramento e análise). O email não deve sugerir "resolvemos o problema" — deve comunicar "detectamos isso, significa isso, recomendamos isso". Linguagem honesta sobre o escopo do serviço.

- **D-11:** Tom e idioma: **português formal e acessível**. Público-alvo é gestor PME sem background técnico. Sem jargão de segurança (não usar "SQL injection", usar "tentativas de acesso não autorizado"). Formal como correspondência corporativa, mas compreensível para leigo.

### Conteúdo AI do Email (OPS-04)

- **D-12:** **Reutiliza `recommended_action`** dos alertas (já preenchido pela engine de AI summaries da Fase 3) como input. O sistema agrupa os alertas do incidente, coleta os `recommended_action` existentes, e pede à AI para **reformular** em linguagem formal acessível para o cliente PME — sem gerar conteúdo do zero por alerta.

- **D-13:** **System prompt dedicado** para geração de email ao cliente: *"Você é um especialista em cibersegurança que se comunica com gestores de PMEs brasileiros. Sempre responda em português formal e acessível, sem jargão técnico, de forma concisa."* Configurado via `role: system` na chamada OpenRouter.

- **D-14:** **Modelo leve via OpenRouter** (ex: Llama 3.1 8B ou similar — mais barato) para esta tarefa de reformulação simples. `max_tokens` limitado a 300-400 tokens (1 parágrafo de recomendação consolidada é suficiente). Minimizar custo por email enviado.

- **D-15:** Estrutura do email ao cliente:
  - Assunto: `"Relatório de Segurança — Alertas Detectados — [Cliente]"`
  - Lista dos alertas do incidente (tipo em linguagem natural, severidade, breve descrição)
  - Parágrafo de recomendação consolidada gerado pela AI
  - Rodapé: `"Estamos monitorando continuamente o seu ambiente."` (sem prometer resolução)

### E2E Validation (OPS-05)

- **D-16:** OPS-05 é validado via **pytest integration suite** em `tests/e2e/`. Scripts automatizados que testam o fluxo completo contra ambiente real/staging: criar cliente via API, disparar ciclo de monitoramento, verificar alertas criados, verificar email enfileirado, verificar relatório gerado. Resultado com pass/fail detalhado por etapa.

- **D-17:** Suite cobre minimamente:
  - `test_e2e_onboarding` — criar cliente via wizard API, confirmar `setup_status=active`
  - `test_e2e_monitoring_cycle` — aguardar 1 ciclo, verificar dados no dashboard
  - `test_e2e_critical_alert_email` — simular alerta crítico, verificar email enfileirado com conteúdo correto
  - `test_e2e_report_generation` — gerar relatório manual, verificar PDF criado e email enviado

- **D-18:** Objetivo dos testes: **automação para escala** — operador pode rodar `pytest tests/e2e/ -v` a qualquer momento para validar que o sistema está funcionando corretamente de ponta a ponta, revisar erros, e confirmar que tudo está em dia sem intervenção manual.

### Claude's Discretion

- Janela exata de agrupamento de alertas para o email summary (sugestão: 15 minutos)
- Modelo Llama específico via OpenRouter para geração do email (escolher o mais custo-efetivo disponível)
- Layout exato do wizard (componente Stepper, indicador de progresso, botões Voltar/Avançar)
- Estrutura HTML do template de email de alerta (seguir padrão do template de relatório da Fase 7)
- Como simular alertas críticos nos testes E2E (factory de alertas ou endpoint de seed)
- Lógica exata de janela de incidente (timer reset se novo alerta chega, ou janela fixa)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements desta fase
- `.planning/REQUIREMENTS.md` — OPS-01, OPS-02, OPS-03, OPS-04, OPS-05

### Project Context
- `.planning/PROJECT.md` — Core value, modelo de negócio, LGPD como diferencial, operador solo
- `.planning/ROADMAP.md` §Phase 8 — Goal e success criteria

### Prior Phase Decisions
- `.planning/phases/06-infrastructure/06-CONTEXT.md` — D-15 (`email`), D-16 (`email_alerts_enabled`, `email_report_enabled`), D-17 (`setup_status` pending/active/suspended)
- `.planning/phases/07-reports/07-CONTEXT.md` — D-12 (destinatários email), D-14 (template email formal), D-15 (template Jinja2 em `backend/app/templates/email/`)

### Código existente — base de implementação
- `frontend/src/components/features/clients/ClientForm.tsx` — Form de edição existente (não modificar); wizard é fluxo separado
- `frontend/src/components/features/clients/CloudflareTokenSection.tsx` — Componente de token CF reutilizável no Step 3 do wizard
- `frontend/src/components/features/clients/ApiKeySection.tsx` — Componente de API key reutilizável no Step 3 do wizard
- `backend/app/services/monitor_service.py` — Lógica de dedup/escalação/anti-flapping (reutilizar para trigger de email)
- `backend/app/models/alert.py` — Alert model com campo `recommended_action` (input para AI do email)
- `backend/app/models/client.py` — Client model com `email`, `email_alerts_enabled`, `email_report_enabled`, `setup_status`
- `backend/app/utils/email.py` — fastapi-mail pattern (base para `send_alert_email()`)
- `backend/app/templates/email/` — Diretório de templates Jinja2 de email (Fase 7)
- `backend/app/api/clients.py` — Endpoints CRUD de clientes (wizard usa os mesmos endpoints ou novos)
- `backend/app/services/ai_summary_service.py` — Engine de AI via OpenRouter (padrão para chamada de reformulação do email)
- `tests/` — Estrutura de testes existente (base para `tests/e2e/`)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **ClientForm.tsx**: Contém lógica de validação de domínios, endpoints, Cloudflare token, API key — extrair componentes para reutilizar nos steps do wizard
- **CloudflareTokenSection.tsx + ApiKeySection.tsx**: Componentes prontos para Step 3 do wizard
- **monitor_service.py**: Anti-flapping com `ESCALATION_MINUTES=10` e `FLAPPING_THRESHOLD=3` — reutilizar lógica para janela de agrupamento de email
- **email.py**: `_get_mail_config()` + FastMail pattern já funcionando para relatórios — adicionar `send_alert_email()` seguindo o mesmo padrão
- **ai_summary_service.py**: Chamada OpenRouter com suporte a system prompt — reutilizar para reformulação do email, trocando modelo por Llama

### Established Patterns
- **Email template**: Jinja2 em `backend/app/templates/email/` (Fase 7) — criar `alert.html` seguindo mesmo padrão de `report.html`
- **Email async**: `fastapi-mail` com `asyncio.to_thread()` ou `BackgroundTasks` — seguir padrão da Fase 7
- **Alert dispatch**: `monitor_service._dispatch_telegram()` com lazy import — seguir para `_dispatch_alert_email()`
- **setup_status**: Campo `String` no modelo `Client` com valores `pending/active/suspended` (Fase 6 D-17)

### Integration Points
- `frontend/src/components/features/clients/` — novo componente `OnboardingWizard.tsx`
- `backend/app/services/monitor_service.py` — nova função `_dispatch_alert_email()` com janela de agrupamento
- `backend/app/utils/email.py` — nova função `send_alert_email()`
- `backend/app/templates/email/alert.html` — novo template Jinja2
- `tests/e2e/` — novo diretório com suite pytest E2E

</code_context>

<specifics>
## Specific Ideas

- Wizard deve passar sensação de "processo guiado e profissional" — não é só um form partido em 3. Stepper visual com indicador de progresso, validação inline com feedback claro por step.
- Email de alerta ao cliente é um "relatório de incidente", não um spam de notificação. Tom: serviço de segurança corporativo comunicando anomalia. Referência: comunicados de incidente de grandes empresas (formal, objetivo, sem alarmismo desnecessário).
- Cyphron ainda não faz remediação — email deve ser honesto sobre isso. "Detectamos e estamos monitorando" é a promessa, não "resolvemos". Próximo milestone pode adicionar remediação.
- E2E pytest como ferramenta de escala: operador roda os testes quando for onboarding novo cliente ou após atualização, confirma que tudo funciona sem precisar clicar em cada tela manualmente.

</specifics>

<deferred>
## Deferred Ideas

- Remediação automática de problemas detectados — explicitamente fora do escopo desta fase, considerado para próximo milestone (v3.0+)
- Email de "incidente normalizado" (resolução) — discutido, optou-se por não enviar email de fechamento já que Cyphron não faz remediação. Seria incoerente avisar "resolvemos" sem ter resolvido.
- Severidade HIGH também triggerando email — descartado por risco de spam. Revisitar após feedback do primeiro cliente real.
- Portal read-only para o cliente ver seus próprios dados — v3.0+ (multi-tenant)

</deferred>

---

*Phase: 08-client-operations*
*Context gathered: 2026-03-27*
