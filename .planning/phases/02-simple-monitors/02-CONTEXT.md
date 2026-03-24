# Phase 2: Simple Monitors - Context

**Gathered:** 2026-03-21
**Status:** Ready for planning

<domain>
## Phase Boundary

Sistema monitora ativamente todos os endpoints e domínios cadastrados para uptime, expiração de SSL, expiração de domínio e presença em blacklists (DNSBLs). Gera alertas automáticos no dashboard e via Telegram quando problemas são detectados. Dashboard passa de placeholders para dados reais com métricas ao vivo.

</domain>

<decisions>
## Implementation Decisions

### Comportamento de alertas e deduplicação
- **D-01:** Alerta com escalação automática — primeira falha gera alerta HIGH, escala para CRITICAL após período de downtime contínuo
- **D-02:** Auto-resolve — quando endpoint volta ao normal, sistema marca alerta como "resolvido" automaticamente e registra tempo total de downtime
- **D-03:** Anti-flapping por incidente — quedas próximas são agrupadas num único alerta com contador (ex: "Endpoint X instável — 3 quedas nos últimos 10min"). Detalhes de cada queda ficam no `technical_data` do alerta
- **D-04:** Alertas INFO não existem para monitors simples — só HIGH e CRITICAL para manter noise baixo (alert fatigue é o risco #1)

### Dashboard: dados ao vivo nos cards
- **D-05:** Card colapsado mostra status + métrica chave por indicador: Uptime "99.8%" | SSL "42 dias" | Domínio "128 dias" | Blacklist "Limpo"
- **D-06:** Card expandido mostra métricas + mini histórico: sparkline de response time 24h (uptime), data exata de expiração (SSL/domínio), quantidade de listas checadas + resultado (blacklist)
- **D-07:** Sparkline de Uptime plota response time ao longo de 24h (mostra picos de latência)
- **D-08:** Thresholds de cor — SSL: verde >30d, amarelo 14-30d, vermelho <14d. Domínio: verde >60d, amarelo 14-60d, vermelho <14d. Blacklist: qualquer listagem = vermelho imediato
- **D-09:** Thresholds de response time para Uptime ficam na discretion do Claude (valores sensatos para PMEs brasileiras)

### Canal Telegram
- **D-10:** Telegram entra na Phase 2 — bot envia DM individual para cada operador (não grupo, não canal)
- **D-11:** Mensagem inclui: resumo do alerta + ação recomendada + link direto pro alerta no dashboard
- **D-12:** Só HIGH e CRITICAL disparam Telegram
- **D-13:** Configurável por cliente — operador pode silenciar Telegram para clientes específicos (ex: cliente em manutenção)

### Frequência dos checks
- **D-14:** Intervalos default por natureza do monitor: Uptime a cada 3 minutos, SSL/Domínio 1x por dia, Blacklist a cada 1 hora
- **D-15:** Intervalos configuráveis por cliente — operador ajusta na página de edição do cliente, seção "Configurações de monitoramento"

### Claude's Discretion
- Janela de tempo para escalação HIGH→CRITICAL (escolher valor sensato)
- Thresholds de response time para cores verde/amarelo/vermelho do Uptime
- Implementação exata dos sparklines (biblioteca, resolução temporal)
- Quais DNSBLs consultar e quantas
- Tratamento de WHOIS para domínios .com.br (Registro.br tem formato diferente)
- Horário ideal para checks diários de SSL/Domínio
- Design da seção "Configurações de monitoramento" na página do cliente
- Configuração do bot Telegram (token storage, retry logic)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project requirements
- `.planning/REQUIREMENTS.md` — Requirements UPTM-01..03, CERT-01..02, DOMN-01..02, BLST-01..02, ALRT-01
- `.planning/PROJECT.md` — Core value, constraints (Python+Celery backend, 2 operators, bootstrapped budget)
- `.planning/ROADMAP.md` — Phase 2 success criteria and dependency on Phase 1

### Prior phase context
- `.planning/phases/01-foundation/01-CONTEXT.md` — Dashboard layout decisions, alert page design, theme, client management UX

### Existing code (Phase 1 output)
- `backend/app/models/alert.py` — Alert model with severity enum (info/high/critical), status enum (unread/read/resolved), alert_type, technical_data JSON
- `backend/app/models/client.py` — Client, Domain, Endpoint models with relationships
- `backend/app/repositories/alert_repo.py` — Alert CRUD, summary, unread count
- `backend/app/services/alert_service.py` — Alert business logic layer
- `backend/app/api/dashboard.py` — Dashboard endpoint with hardcoded placeholder health statuses (replace with real data)
- `backend/app/config.py` — Settings with REDIS_URL already defined
- `backend/requirements.txt` — celery[redis] and redis already in dependencies
- `docker-compose.yml` — PostgreSQL 16 + Redis 7 already running
- `frontend/src/components/features/dashboard/StatusIndicator.tsx` — Status badges (pending/ok/warn/crit) ready for real data
- `frontend/src/components/features/dashboard/ExpandedClientView.tsx` — Expanded view ready for monitor data
- `frontend/src/types/index.ts` — DashboardClient interface with health_status structure

</canonical_refs>

<specifics>
## Specific Ideas

- Alert fatigue é o risco #1 do produto — toda decisão de alerting prioriza reduzir noise
- WHOIS .com.br (Registro.br) tem formato diferente dos domínios internacionais — precisa tratamento especial (já anotado em STATE.md)
- Dashboard deve continuar com qualidade de SOC/Grafana/Datadog — sparklines e métricas reais dão vida ao dashboard placeholder da Phase 1
- Telegram como extensão natural do workflow do operador — não substitui o dashboard, complementa com urgência

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Alert model + repo + service + API**: Sistema completo de alertas pronto — monitors só precisam criar Alert records
- **StatusIndicator component**: Já suporta pending/ok/warn/crit com ícones e cores corretas
- **ExpandedClientView**: Estrutura pronta pra receber dados de monitor (grid 2 colunas)
- **DashboardClient type**: Interface TypeScript com health_status já mapeado pros 4 indicadores
- **Config.REDIS_URL**: Redis URL já definida em settings, Celery pode conectar direto

### Established Patterns
- **Repository pattern**: Models → Repository → Service → API router (async/await)
- **Auth guard**: `get_current_user()` dependency em todas as rotas protegidas
- **Pagination**: limit/offset com total count em list endpoints
- **Async sessions**: Todas operações de DB são async (AsyncSession)
- **Cascade delete**: Client cascade deleta domains, endpoints e alerts

### Integration Points
- **Dashboard API** (`/api/dashboard/`): Substituir `HEALTH_INDICATORS` hardcoded por query real dos últimos resultados de cada monitor
- **Alert creation**: Monitors criam alerts via AlertRepository — alert_type distingue a origem (uptime/ssl/domain/blacklist)
- **Client/Domain/Endpoint**: Monitors iteram sobre clientes e seus domínios/endpoints cadastrados
- **Celery + Redis**: Dependencies instaladas, precisam de celery_app.py + tasks.py + beat schedule

</code_context>

<deferred>
## Deferred Ideas

- Thresholds customizáveis por cliente (ex: response time aceitável diferente por cliente) — backlog, default global é suficiente no MVP
- Alertas por email para operadores — backlog, Telegram + dashboard é suficiente
- Histórico de uptime com SLA % mensal — Phase 4 (relatórios)
- Dashboard com WebSocket para updates real-time — complexidade alta, polling é suficiente pra 2 operadores

</deferred>

---

*Phase: 02-simple-monitors*
*Context gathered: 2026-03-21*
