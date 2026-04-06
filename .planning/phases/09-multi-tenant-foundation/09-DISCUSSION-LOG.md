# Phase 9: Multi-Tenant Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-06
**Phase:** 09-multi-tenant-foundation
**Areas discussed:** Mapeamento User ↔ Tenant, Dual Auth no Backend, RLS Policies, Celery Tenant Isolation

---

## Mapeamento User ↔ Tenant

| Option | Description | Selected |
|--------|-------------|----------|
| Tabela tenant_users (Recomendado) | Nova tabela liga auth.uid() ao client_id. Permite múltiplos usuários por tenant no futuro. | ✓ |
| Campo owner_id no Client | Adiciona coluna owner_id direto no Client. Simples mas limita a 1 usuário por tenant. | |
| Metadata no Supabase Auth | Guarda client_id no user_metadata. Sem tabela extra mas não queryável via RLS. | |

**User's choice:** Tabela tenant_users — "Quero a forma mais Segura dessa parte. Absolutamente ninguem pode acessar esses dados do dashboard individual a não ser o cliente."
**Notes:** Segurança máxima como prioridade. Vínculo no banco permite RLS verificar ownership diretamente.

### Signup Flow

| Option | Description | Selected |
|--------|-------------|----------|
| Signup cria User + Client juntos (Recomendado) | Operação atômica, Client começa com setup_status='pending' | ✓ |
| Signup só cria User, Client vem no onboarding | Usuário existe sem tenant até completar wizard | |

**User's choice:** Claude decidiu — Signup cria User + Client juntos
**Notes:** Usuário pediu explicação do conceito de tenant. Claude explicou e recomendou operação atômica para eliminar janela de risco.

---

## Dual Auth no Backend

### Separação de Rotas

| Option | Description | Selected |
|--------|-------------|----------|
| Prefixo /api/client/* (Recomendado) | Endpoints do cliente separados por prefixo | |
| Mesmo prefixo, role no middleware | Middleware único detecta cookie vs JWT | |
| Você decide | Claude escolhe | ✓ |

**User's choice:** "Você decide"
**Notes:** Claude tem flexibilidade para decidir a melhor abordagem técnica.

### Admin Access

| Option | Description | Selected |
|--------|-------------|----------|
| Não, nunca (Recomendado) | Admin vê apenas métricas da plataforma. LGPD Art. 46. | ✓ |
| Sim, com flag explícita | Admin pode acessar dados com audit log | |

**User's choice:** Não, nunca
**Notes:** Alinhado com LGPD Art. 46 e ADMIN-03.

### Auth Frontend

| Option | Description | Selected |
|--------|-------------|----------|
| Mesma app React (Recomendado) | Rotas separadas, build único | ✓ |
| Apps React separadas | Dois builds distintos | |

**User's choice:** Mesma app React — após preocupação com segurança que foi esclarecida
**Notes:** Usuário perguntou "Colocar na mesma não aumenta o risco?" e "tudo isso vai funcionar com um vps?" — Claude explicou que segurança é no backend (JWT + RLS) não no frontend, e confirmou que tudo roda na mesma VPS Hetzner.

---

## RLS Policies

### RLS Identity

| Option | Description | Selected |
|--------|-------------|----------|
| auth.uid() + tenant_users (Recomendado) | Policy faz JOIN na tenant_users | |
| SET app.tenant_id no backend | Backend seta variável de sessão PostgreSQL | |
| Você decide | Claude decide a abordagem mais segura | ✓ |

**User's choice:** "Você decide"
**Notes:** Claude tem flexibilidade para escolher mecanismo mais seguro.

### RLS Bypass

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, backend usa role postgres (Recomendado) | Backend bypassa RLS, isolamento no código | ✓ |
| Backend também respeita RLS | Mais seguro em teoria mas complica Celery | |

**User's choice:** Backend usa role postgres (bypassa RLS)
**Notes:** RLS protege apenas acesso via Supabase Auth (endpoints do cliente).

### RLS Deploy

| Option | Description | Selected |
|--------|-------------|----------|
| Alembic migration (Recomendado) | Versionado no git, reproduzível | ✓ |
| Supabase Dashboard | Visual mas não versionado | |

**User's choice:** Claude decidiu — Alembic migration
**Notes:** Usuário pediu explicação. Claude explicou e decidiu Alembic por ser padrão do projeto, versionado e reproduzível.

---

## Celery Tenant Isolation

### Processing Model

| Option | Description | Selected |
|--------|-------------|----------|
| Loop por client_id, mesma lógica (Recomendado) | Tasks continuam iterando clientes, isolamento no código | ✓ |
| Uma task por tenant | N tasks separadas, mais overhead | |

**User's choice:** Loop por client_id
**Notes:** Mantém padrão atual. Suficiente para <50 clientes.

### Validação Extra

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, assert client_id (Recomendado) | Validar client_id antes de persistir | ✓ |
| Não, confia no código existente | Código já filtra por client_id | |

**User's choice:** Sim, assert client_id
**Notes:** Defense in depth contra bugs de contaminação cruzada.

---

## Claude's Discretion

- Mecanismo exato de identidade RLS (auth.uid() vs SET app.tenant_id)
- Arquitetura de separação de rotas backend (prefixo vs middleware)
- Schema da tabela tenant_users
- Supabase Auth configuration
- Alembic migration structure para RLS policies
- Middleware/dependency para JWT Supabase Auth
- Email verification e password reset config
- Frontend role detection para routing

## Deferred Ideas

None — discussion stayed within phase scope
