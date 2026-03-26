# Phase 6: Infrastructure - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-26
**Phase:** 06-infrastructure
**Areas discussed:** Arquitetura Tunnel+nginx, CF Access bypass paths, Client model (INFRA-08), Separação dev vs prod

---

## Arquitetura Tunnel+nginx

| Option | Description | Selected |
|--------|-------------|----------|
| cloudflared → nginx interno | nginx serve React build E faz proxy /api para backend; cloudflared aponta para nginx:80; sem portas expostas | ✓ |
| cloudflared → backend direto | Remove nginx; backend serve arquivos estáticos | |

**User's choice:** Claude's Discretion — usuário não sabia qual a melhor abordagem
**Notes:** Nginx já existe no projeto; manter nginx como roteador interno é o padrão para CF Tunnel com web app. Frontend build permanece dentro do container nginx.

---

## CF Access bypass paths

| Option | Description | Selected |
|--------|-------------|----------|
| Só /health | Apenas healthcheck Docker isento; todo o resto requer JWT CF Access | ✓ |
| /health + /api/v1/logs/* | Ingest de logs via webhook também isento | |
| /health + paths internos Celery | Healthcheck + callbacks Celery | |

**User's choice:** Claude's Discretion para os paths; confirmou que Celery *puxa* dados da API CF (não recebe webhooks externos)
**Notes:** Pendência do STATE.md ("Service Token vs path bypass") resolvida — Celery não usa webhook, então não precisa de bypass adicional. Apenas /health isento.

---

## Client model (INFRA-08)

### email vs contact_email

| Option | Description | Selected |
|--------|-------------|----------|
| Renomear contact_email → email | Migration Alembic renomeia; uma única fonte de verdade | ✓ |
| Manter os dois separados | contact_email = billing; email = alertas/reports | |

**User's choice:** Renomear contact_email → email

### setup_status valores

| Option | Description | Selected |
|--------|-------------|----------|
| pending / active / suspended | 3 estados; cobre onboarding da Fase 8 | ✓ |
| pending / active | Mais simples; sem suspended | |

**User's choice:** pending / active / suspended
**Notes:** Defaults: email_alerts_enabled=False, email_report_enabled=False, setup_status=pending

---

## Separação dev vs prod

### Dev compose

| Option | Description | Selected |
|--------|-------------|----------|
| Dev fica igual, só prod muda | docker-compose.yml inalterado com postgres local | ✓ |
| Dev também aponta para Supabase | Elimina divergência dev/prod | |

**User's choice:** Claude's Discretion — usuário não sabia qual a melhor opção

### Alembic migrations

| Option | Description | Selected |
|--------|-------------|----------|
| alembic upgrade head no deploy | Script de deploy roda migrations antes dos containers | |
| Container de migration no compose | Serviço ephemeral que roda migrations e termina | |
| entrypoint.sh automático | Backend roda migrations automaticamente no startup | ✓ |
| Manual via Supabase SQL editor | Henrique roda manualmente | |

**User's choice:** Claude's Discretion — usuário declarou não ter familiaridade com Alembic
**Notes:** entrypoint.sh é a abordagem mais transparente para um operador solo; migrations rodam automaticamente sem intervenção manual.

---

## Claude's Discretion

- Arquitetura Tunnel+nginx: cloudflared → nginx interno (padrão mais simples que preserva separação de responsabilidades)
- CF Access bypass: apenas /health isento (Celery acessa DB diretamente, sem webhook)
- Dev compose: permanece inalterado (evita dependência Supabase em dev)
- Migrations: entrypoint.sh automático (zero intervenção manual para operador solo)
- Formato do entrypoint.sh, nginx config interno, tipo SQLAlchemy para setup_status

## Deferred Ideas

None
