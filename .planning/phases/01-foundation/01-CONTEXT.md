# Phase 1: Foundation - Context

**Gathered:** 2026-03-19
**Status:** Ready for planning

<domain>
## Phase Boundary

Operators (Henrique + [ex-partner]) can log in, manage clients (CRUD), and see a functional multi-client dashboard with an alert/notification center. The dashboard shows placeholder health indicators ready to receive real monitoring data from Phase 2+. No actual monitoring runs in this phase.

</domain>

<decisions>
## Implementation Decisions

### Dashboard layout
- Lista vertical com detalhes expansiveis (nao grid de cards, nao sidebar+detalhe)
- Cada cliente e uma linha colapsavel — colapsado mostra nome + icones de status + score
- Expandido mostra mini-dashboard embutido: sparklines de tendencia por indicador, metricas resumidas, ultimos alertas inline
- Na Phase 1 os 4 indicadores (Uptime, SSL, CVE, Blacklist) aparecem em estado cinza "Aguardando" com icone de hourglass
- Clicar no nome do cliente expandido leva pra pagina de detalhes completos

### Tema visual
- Dark mode exclusivo (sem toggle light/dark no MVP)
- Paleta: bg #0A1024 (slate-900), cards #1e293b (slate-800), text #e2e8f0 (slate-200)
- Cores de status: ok #22c55e (green-500), warn #f59e0b (amber-500), crit #ef4444 (red-500), accent #0066FF (blue-500)
- Estilo visual inspirado em Grafana/Datadog — vibe de SOC/monitoramento

### Auth model
- Login com email/senha — formulario minimalista (logo Cyphron + email + senha + botao "Entrar" + link "Esqueci minha senha")
- Usuarios pre-cadastrados no banco (seed ou admin command), sem registro publico
- Sessao longa de 7 dias, renovada automaticamente a cada acesso
- Logout manual disponivel em todas as paginas
- Reset de senha por email (flow completo: "esqueci senha" -> email com link -> nova senha). SMTP precisa ser configurado.
- Acesso identico para ambos operadores — sem roles, sem hierarquia, sem RBAC
- Rate limiting no login: bloqueia apos 5 tentativas falhas (lockout 15min)
- Senha com hash bcrypt, session token httponly+secure, HTTPS obrigatorio

### Client management
- Pagina separada /clientes (nao integrado ao dashboard)
- Navegacao principal: [Dashboard] [Clientes] [Alertas]
- Dados do cliente: nome da empresa, email de contato, lista de dominios, lista de endpoints
- Dominios e endpoints com campos dinamicos (botao "+" adiciona campo, "x" remove)
- Remocao com confirmacao por digitacao do nome do cliente (padrao GitHub/AWS)
- Todos os dados associados sao removidos junto com o cliente

### Notification center (pagina /alertas)
- Pagina dedicada /alertas (nao dropdown, nao sidebar)
- Badge de contagem de nao-lidos no item "Alertas" do menu de navegacao
- Abas por cliente no topo: [Todos (N)] [Cliente A (N)] [Cliente B (N)] ...
- Cada aba tem bloco de resumo: contagem por severidade (Critical/High/Info), nao-lidos, total ultimos 30 dias
- Filtros abaixo do resumo: severidade (dropdown) + toggle todos/nao-lidos
- Lista cronologica (mais recentes no topo)
- Cada alerta mostra: icone severidade, tipo, descricao curta, tempo relativo
- Clique no alerta abre pagina dedicada /alertas/:id

### Pagina de detalhe do alerta (/alertas/:id)
- Severidade com badge grande colorido no topo
- Descricao completa do alerta
- Dados tecnicos do alerta (dominio, IP, timestamps, valores detectados)
- Acao recomendada (texto com o que fazer pra resolver)
- Historico do alerta (timeline: criado, lido, resolvido, recorrencias)
- Link direto pro dashboard/detalhes do cliente relacionado
- Status: nao-lido -> lido -> resolvido (botao "Marcar como resolvido")
- Campo de notas do operador (texto livre pra anotar o que foi feito)
- Secao de dados brutos colapsavel (headers, IPs, raw data tecnico)

### Claude's Discretion
- Escolha de framework frontend (pesquisa vai recomendar)
- Design exato dos sparklines e loading skeletons
- Tipografia e espacamento exatos
- Implementacao do sistema de email (SMTP provider)
- Estrutura de rotas e navegacao interna
- Design responsivo (mobile-friendly mas nao prioridade)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

No external specs — requirements are fully captured in decisions above and in the following project files:

### Project requirements
- `.planning/REQUIREMENTS.md` — Full requirement list with IDs (AUTH-01..03, CLNT-01..04, DASH-01..04 for this phase)
- `.planning/PROJECT.md` — Core value, constraints (Python+Celery backend, 2 operators, bootstrapped budget)
- `.planning/ROADMAP.md` — Phase 1 success criteria and dependency chain

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project, no existing code

### Established Patterns
- None — patterns will be established in this phase

### Integration Points
- Backend: Python + Celery (constraint from PROJECT.md) — API endpoints for auth, clients, alerts
- Frontend: TBD (research will recommend) — SPA consuming backend API
- Database: TBD — needs to store users, clients, domains, endpoints, alerts
- Email: SMTP required for password reset flow

</code_context>

<specifics>
## Specific Ideas

- Dashboard deve ter qualidade alta, bem desenvolvido — pensando em reutilizar o Cyphron no site da ZentraSec no futuro
- Dark mode estilo SOC/Grafana/Datadog — profissional pra ferramenta de seguranca
- Pagina de alertas rica e informativa com abas por cliente, resumo visual, detalhe completo
- Confirmacao de remocao de cliente no padrao GitHub/AWS (digitar nome pra confirmar)

</specifics>

<deferred>
## Deferred Ideas

- Reutilizar AIOps/Cyphron no site da ZentraSec — seria portal do cliente (v2, PORT-01/PORT-02 no REQUIREMENTS.md)
- Toggle dark/light mode — v2, dark mode exclusivo no MVP

</deferred>

---

*Phase: 01-foundation*
*Context gathered: 2026-03-19*
