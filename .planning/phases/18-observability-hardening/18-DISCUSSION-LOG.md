# Phase 18: Observability & Hardening - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in 18-CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-16
**Phase:** 18-observability-hardening
**Areas discussed:** Escopo & corte, Auth + MFA, Observabilidade, Hardening produção

---

## Gray areas selection

| Option | Description | Selected |
|--------|-------------|----------|
| Escopo & corte | Backlog tem 10+ itens além do scope original — decidir MVP vs defer | ✓ |
| Auth + MFA | Dual auth (backend bcrypt vs Supabase) + MFA admin decision conjunta | ✓ |
| Observabilidade | Sentry, Better Stack, canais de alerta, tier free vs pago, PII strategy | ✓ |
| Hardening produção | CF Access, CORS, rate limit, branch protection, secret rotation | ✓ |

**User's choice:** Todas as 4 áreas.

---

## Escopo & Corte

### Q1: Nível de escopo da Fase 18

| Option | Description | Selected |
|--------|-------------|----------|
| MVP tight | Só essencial: Sentry, BS, rate limit, CORS, CF Access, MFA, schema cleanup. Fecha ~1 semana | |
| MVP + dogfooding | MVP + cyphronsec.com como primeiro cliente. +2 dias | |
| Escopo amplo | Tudo do backlog, +2-3 semanas | |
| Só observability | Mínimo absoluto: Sentry + BS + rate limit. 2-3 dias | |
| **Other (free text)** | "Decida oque seja mais IDEAL. Não to nem ai pro tempo que for levar. quero tudo BEM feito, FUNCIONANDO, e sem gargalos. QUERO ISSO FUNCIONANDO. E QUERO ENTENDER TODO O FLUXO DESDE O CLIENTE ENTRANDO NO SITE, até todas as features que ele tem acesso FUNCIONANDO. Tudo" | ✓ |

**User's choice:** Grupo A + B (reframed após explicação simplificada) + validação E2E da jornada do cliente.
**Notes:** Qualidade > velocidade. Claude adicionou seção `<user_journey>` dedicada pra mapear cada passo.

### Q2: Bugs Fase 17 (schema cleanup + UI "Criar conta")

| Option | Description | Selected |
|--------|-------------|----------|
| Ambos entram | Schema cleanup + UI cleanup entram | ✓ |
| Só schema cleanup | Schema entra, UI defer | |
| Nenhum, defer | Ambos no backlog | |

**User's choice:** Ambos entram.

### Q3: Quota monitoring externa

| Option | Description | Selected |
|--------|-------------|----------|
| Defer pós-MVP | Sem clientes pagos, risco zero, defer | ✓ |
| Só Gemini + Stripe | 2 providers críticos agora | |
| Ecossistema completo | 7 providers, Celery task + dashboard | |

**User's choice:** Defer pra pós-MVP.

### Q4: Worker auto-start investigation

| Option | Description | Selected |
|--------|-------------|----------|
| Entra - validar | Validar auto_stop/auto_start em fly.toml | ✓ |
| Defer, já funcionou | Se tasks executando, pode ser UI confundindo | |

**User's choice:** Entra - validar.

---

## Auth + MFA

### Q5: Qual sistema de auth manter?

| Option | Description | Selected |
|--------|-------------|----------|
| Tudo Supabase Auth | Migra admin pra Supabase, remove bcrypt, ganha MFA nativo | ✓ |
| Tudo backend bcrypt | Reimplementa MFA/reset/refresh manualmente | |
| Manter separados | Documenta qual flow usa qual + MFA TOTP custom | |

**User's choice:** Tudo Supabase Auth.

### Q6: Como implementar MFA no login admin?

| Option | Description | Selected |
|--------|-------------|----------|
| Supabase MFA nativo | Ativar em settings, UI admin pede TOTP | ✓ |
| TOTP custom (pyotp) | Tabela user_mfa + pyotp + qrcode, ~2 dias | |
| Defer MFA | Sem MFA agora | |

**User's choice:** Supabase MFA nativo.

---

## Observabilidade

### Q7: Tier Sentry / Better Stack

| Option | Description | Selected |
|--------|-------------|----------|
| Free tier ambos | Sentry Dev 5k + BS free. $0/mês | |
| Sentry pago ($26) | Sentry Team 50k + replay. Vale com clientes pagos | |
| Self-hosted Sentry | Zero custo mas 1 semana infra | |
| **Other (free text)** | "O problema, na minha opinião, é esse tanto de conta pra ficar analisando. Por exemplo, eh eu tenho conta na Supabase, no Vercel, no Stripe, Cloudflare, Fly.io, Upstash e agora vou ter Sentry e BetterStack. Tipo, é o que eu falo, será que vai dar pra gerenciar tudo isso tranquilo? Como que a gente vai fazer isso? Mas vamos pelo free tier, porque eu não tenho tanto dinheiro agora." | ✓ |

**User's choice:** Free tier ambos + preocupação com overhead de 9 contas.
**Notes:** Claude propôs Better Stack como hub central (webhook receiver de Sentry) + Bitwarden pra gerenciar senhas. D-18 e D-22 capturam isso.

### Q8: Canal de alertas críticos

| Option | Description | Selected |
|--------|-------------|----------|
| Email + SMS/push | Email sempre + push Better Stack mobile OU SMS pago | ✓ |
| Só email | Simples, risco se não checar fora de horário | |
| Email + Slack/Discord | Se user já mora em Slack/Discord | |

**User's choice:** Email + SMS/push.
**Notes:** SMS ficou documentado como opcional/defer, push mobile BS é gratuito.

### Q9: PII scrubbing (LGPD)

| Option | Description | Selected |
|--------|-------------|----------|
| Scrubbing agressivo | Sentry auto-remove password/token/email/CPF/CNPJ/cartão | ✓ |
| Default Sentry | Só password/token/secret | |
| Sem scrubbing | Vê tudo, viola LGPD | |

**User's choice:** Scrubbing agressivo.

---

## Hardening

### Q10: CF Access reativar

| Option | Description | Selected |
|--------|-------------|----------|
| Reativar escopado | Só /api/admin/* → CF Access. Cliente/auth públicas atrás WAF | ✓ |
| Defer CF Access | Só MFA Supabase protege admin, WAF no resto | |

**User's choice:** Reativar escopado.

### Q11: Branch protection GitHub

| Option | Description | Selected |
|--------|-------------|----------|
| Proteger master | master só aceita PR, CI passando, CODEOWNERS | ✓ |
| Defer | Como solo, qualquer push passa | |

**User's choice:** Proteger master.

### Q12: Rate limit prod + CORS

| Option | Description | Selected |
|--------|-------------|----------|
| 5/15min + CORS só cyphronsec | Estrito. 5 tentativas/15min + só cyphronsec.com | |
| 10/15min + CORS amplo | Mais folga + vercel.app fallback | |
| **Other (free text)** | "pra cliente talvez 7 tentativas e pra admin 5" | ✓ |

**User's choice:** Diferenciado — cliente 7/15min, admin 5/15min.
**Notes:** CORS allowlist estrita (cyphronsec.com + www) mantida da opção recomendada; user só customizou rate limit.

### Q13: Secret rotation schedule

| Option | Description | Selected |
|--------|-------------|----------|
| Documentar + 6 meses | Runbook + rotação 6m ou emergência | ✓ |
| Automação Celery | Task mensal com dual-key window | |
| Defer rotation | Só rotaciona se suspeitar vazamento | |

**User's choice:** Documentar + 6 meses.

---

## Final Confirmation

| Option | Description | Selected |
|--------|-------------|----------|
| Escrever CONTEXT.md | Fechar contexto e partir pra /gsd-plan-phase 18 | ✓ |
| Explorar mais | User lembrou de algo não coberto | |
| Revisar uma área | Refinar uma das 4 áreas antes de fechar | |

**User's choice:** Escrever CONTEXT.md.

---

## Claude's Discretion

- Stripe live keys preparation (dummy secrets até CNPJ)
- Logging estruturado JSON
- Sentry release tracking via git SHA
- Better Stack monitor timing (1min vs 5min probe interval)

## Deferred Ideas

- Runbook operacional completo (Fase 19)
- Guia env vars (Fase 19)
- Smoke tests E2E automatizados (Fase 19)
- Quota monitoring externa (pós 1º cliente)
- Sentry Team tier upgrade (quando receita)
- SMS alerts paid (se email+push não bastar)
- Automação secret rotation
- CSRF + CSP headers
- Backup Supabase PITR + S3
- Disaster recovery playbook
- Multi-region Fly deploy
- Stripe subscription lifecycle completo
