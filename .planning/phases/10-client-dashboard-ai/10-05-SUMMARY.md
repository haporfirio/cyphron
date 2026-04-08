---
phase: 10-client-dashboard-ai
plan: "05"
subsystem: frontend
tags: [frontend, pages, ai-summaries, settings, routes, dashboard]
dependency_graph:
  requires:
    - client-dashboard.ts API module (Plan 03)
    - AlertsPage.tsx (Plan 04)
    - ReportsPage.tsx (Plan 04)
    - LGPDPage.tsx (Plan 04)
    - DashboardLayout with 6 navItems (Plan 03)
    - supabase client (Phase 9)
  provides:
    - AISummariesPage.tsx (daily + monthly advisor tabs)
    - SettingsPage.tsx (profile, password, notifications)
    - App.tsx with all 6 dashboard child routes registered
  affects:
    - All dashboard navigation is now functional end-to-end
    - Client can access all 6 sections from sidebar
tech_stack:
  added: []
  patterns:
    - Content split heuristic for AI summaries ("O que aconteceu" / "O que fazer" marker detection)
    - Severity detection from text content for monthly advisor recommendations
    - Supabase auth.updateUser for client-side password change (no backend needed)
    - Three independent form sections with separate mutation state per section
    - Client dashboard AlertsPage aliased as ClientAlertsPage to avoid naming collision with operator AlertsPage
key_files:
  created:
    - frontend/src/pages/dashboard/AISummariesPage.tsx
    - frontend/src/pages/dashboard/SettingsPage.tsx
  modified:
    - frontend/src/App.tsx
decisions:
  - "AlertsPage from dashboard imported as ClientAlertsPage to avoid collision with operator AlertsPage import"
  - "Password section keeps currentPassword field for UX consistency even though Supabase updateUser does not require it (active session is sufficient)"
  - "Severity detection in monthly advisor parses critico/alto/medio keywords from recommendation text for inline badges"
  - "SettingsPage split into 3 independent React components (ProfileSection, PasswordSection, NotificationsSection) for clean state isolation"
metrics:
  duration: "~5min"
  completed_date: "2026-04-08"
  tasks_completed: 2
  files_changed: 3
---

# Phase 10 Plan 05: AI Summaries & Settings Pages + Route Registration Summary

Paginas de Resumos AI com tabs diarios e advisor mensal, Configuracoes com perfil/senha/notificacoes, e registro de todas as 6 rotas do dashboard do cliente no App.tsx.

## Tasks Completed

| Task | Description | Commit |
|------|-------------|--------|
| 1 | AISummariesPage with daily summaries + monthly advisor tabs | 5eb85f3 |
| 2 | SettingsPage (profile, password, notifications) + all dashboard routes in App.tsx | aa3f6b7 |

## What Was Built

### AISummariesPage.tsx
Pagina com duas tabs via shadcn Tabs:

**Tab "Diarios":**
- Lista cronologica de resumos diarios da IA (mais recentes primeiro, limit 30)
- Split de conteudo inteligente: detecta marcador "O que fazer" no texto e separa em duas secoes visuais
- "O que aconteceu": texto normal em `text-sm text-gray-300`
- "O que fazer": destacado com `border-l-2 border-[#0066FF] pl-4`
- Se marcador nao encontrado: exibe conteudo completo com borda azul
- Data formatada em pt-BR via date-fns (`dd de MMMM de yyyy`)
- Badge "IA" quando model_used presente

**Tab "Advisor Mensal":**
- Cards mensais com icone CalendarDays verde
- Conteudo parseado em lista numerada com circulos azuis
- Deteccao automatica de severidade (critico/alto/medio) em cada recomendacao com badges inline
- Mes/ano formatado em pt-BR com capitalizacao

**Estados:**
- Loading: 3 card skeletons com data + 4 linhas de texto
- Empty (diarios): "Nenhum resumo disponivel" + explicacao sobre primeiro ciclo de monitoramento (24h)
- Empty (mensal): "Nenhum resumo disponivel" + explicacao sobre geracao mensal com dados acumulados

### SettingsPage.tsx (ClientSettingsPage)
3 secoes em Cards separados por Separator:

**Perfil (AUTH-06):**
- Campos Input para nome e email com labels
- Nota sobre confirmacao por email para alteracao de email
- Mutation via `updateClientProfile` com invalidacao de `client-profile` e `client-me`
- Botao "Salvar Alteracoes" desabilitado quando nao ha mudancas ou mutation em progresso
- Toast de sucesso/erro em pt-BR

**Senha (AUTH-07):**
- 3 campos password: atual, nova, confirmacao
- Validacao client-side: senhas devem conferir, minimo 8 caracteres
- `supabase.auth.updateUser({ password: newPassword })` client-side
- Campos limpos apos sucesso
- Toast "Senha alterada com sucesso" / erro com orientacao

**Notificacoes (AUTH-08):**
- Switch toggle para "Receber alertas por email"
- Select dropdown para severidade minima com 4 opcoes (all/critical/high/medium)
- Mutation via `updateClientNotifications` com labels em pt-BR
- Botao "Salvar Preferencias" desabilitado quando nao ha mudancas

### App.tsx (Route Registration)
Todas as 6 rotas do dashboard registradas como children de `/dashboard`:
1. `index` -> Overview (existente)
2. `alertas` -> ClientAlertsPage (Plan 04)
3. `resumos-ai` -> AISummariesPage (este plano)
4. `lgpd` -> LGPDPage (Plan 04)
5. `relatorios` -> ClientReportsPage (Plan 04)
6. `configuracoes` -> ClientSettingsPage (este plano)

Rotas combinam exatamente com os 6 navItems do DashboardLayout sidebar.

## Deviations from Plan

None -- plano executado exatamente como especificado.

## Known Stubs

None -- todas as paginas consomem dados reais via API endpoints (Plan 02) atraves de TanStack Query. Nenhum dado hardcoded ou placeholder que flui para UI.

## Threat Flags

None -- mitigacoes do threat model implementadas:
- T-10-13 (Spoofing/password): `supabase.auth.updateUser` requer sessao autenticada ativa
- T-10-14 (Tampering/profile): `updateClientProfile` envia apenas name/email, backend valida via Pydantic
- T-10-15 (Tampering/notifications): backend valida `notification_severity_threshold` contra VALID_SEVERITY_THRESHOLDS enum
- T-10-16 (InfoDisclosure/AI summaries): dados buscados apenas para tenant autenticado via JWT

## Self-Check: PASSED

- [x] frontend/src/pages/dashboard/AISummariesPage.tsx -- criado com `export function AISummariesPage`
- [x] frontend/src/pages/dashboard/SettingsPage.tsx -- criado com `export function ClientSettingsPage`
- [x] frontend/src/App.tsx -- 6 rotas child sob `/dashboard` (index + alertas + resumos-ai + lgpd + relatorios + configuracoes)
- [x] AISummariesPage contem tabs "Diarios" e "Advisor Mensal"
- [x] AISummariesPage contem `border-l-2 border-[#0066FF]` para destaque "O que fazer"
- [x] SettingsPage contem `supabase.auth.updateUser` para troca de senha
- [x] SettingsPage contem Switch para toggle de email e Select para threshold
- [x] SettingsPage contem toasts: "Perfil atualizado com sucesso", "Senha alterada com sucesso", "Preferencias de notificacao atualizadas"
- [x] TypeScript compilation: zero errors
- [x] Commit 5eb85f3 -- Task 1 (AISummariesPage)
- [x] Commit aa3f6b7 -- Task 2 (SettingsPage + routes)
