# Phase 10: Client Dashboard & AI - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-06
**Phase:** 10-client-dashboard-ai
**Areas discussed:** Estrutura do Dashboard, Resumos AI & Remediação, Dashboard LGPD, Configurações de conta

---

## Estrutura do Dashboard

| Option | Description | Selected |
|--------|-------------|----------|
| Sidebar fixa | Menu lateral com ícones + labels. Padrão SaaS. Reutiliza padrão do operador. | ✓ |
| Tabs no topo | Abas horizontais abaixo do header. Mais simples, menos espaço vertical. | |
| Página única com scroll | Tudo em uma página só com seções separadas por headers. | |

**User's choice:** Sidebar fixa
**Notes:** Padrão SaaS, consistente com layout operador.

| Option | Description | Selected |
|--------|-------------|----------|
| Logo + nome empresa + avatar | Header limpo com branding. | |
| Logo + notificações + avatar | Adiciona sino de notificações. | |
| Você decide | Claude decide baseado em melhores práticas SaaS. | ✓ |

**User's choice:** Você decide
**Notes:** Claude's discretion para header.

---

## Resumos AI & Remediação

| Option | Description | Selected |
|--------|-------------|----------|
| Card na Overview | Resumo diário no card principal da Overview. | |
| Página dedicada com histórico | Seção própria com lista de resumos anteriores. | |
| Ambos | Card resumido na Overview + página com histórico completo. | ✓ |

**User's choice:** Ambos — card na Overview + página com histórico.

| Option | Description | Selected |
|--------|-------------|----------|
| Inline nos alertas | Cada alerta tem botão "O que fazer?" expandível. | ✓ |
| Painel lateral | Clicar no alerta abre painel lateral com detalhes. | |
| Seção 'AI Advisor' separada | Página dedicada com todas recomendações priorizadas. | |

**User's choice:** Inline nos alertas

| Option | Description | Selected |
|--------|-------------|----------|
| Dentro da página de resumos AI | Advisor mensal como destaque no topo do histórico. | |
| Seção própria na sidebar | Item separado 'Consultor AI'. | |
| Você decide | Claude decide organização. | ✓ |

**User's choice:** Você decide

---

## Dashboard LGPD

| Option | Description | Selected |
|--------|-------------|----------|
| Cards por artigo | Card por artigo LGPD (46, 48, 37, 50) com status. | ✓ |
| Tabela de mapeamento | Tabela com colunas Artigo/Descrição/Monitoramentos/Status. | |
| Score LGPD com gauge | Score numérico de compliance + detalhamento. | |

**User's choice:** Cards por artigo
**Notes:** Visual simples para PME.

---

## Configurações de conta

| Option | Description | Selected |
|--------|-------------|----------|
| Alertas por email + severidade mínima | Toggle on/off + dropdown severidade. Simples. | |
| Granular por tipo de monitor | Config por tipo (uptime, SSL, etc) + severidade. | |
| Você decide | Claude decide escopo para público PME. | ✓ |

**User's choice:** Você decide
**Notes:** Simplicidade para PMEs.

---

## Claude's Discretion

- Header do dashboard (layout, notificações, menu)
- AI Security Advisor mensal — organização
- Configurações de notificação — escopo
- Edição de perfil e troca de senha — UX padrão

## Deferred Ideas

None.
