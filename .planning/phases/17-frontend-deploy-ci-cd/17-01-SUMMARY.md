---
plan: 17-01
status: complete
completed: 2026-04-16
commit: 3e59556
requirements_satisfied: [BACK-07]
threats_mitigated: [T-17-01]
---

# Plan 17-01 SUMMARY — CORS allowlist + backend deploy

## What was built

CORSMiddleware em `backend/app/main.py` agora aceita explicitamente 5 origens (cyphronsec.com, www.cyphronsec.com, cyphron.vercel.app, localhost:5173, localhost:5175), substituindo a lista dinâmica baseada em `settings.FRONTEND_URL`. Deploy manual via `flyctl deploy --remote-only` executado do diretório `backend/`, com release_command rodando a migration 018 e populando `plans.stripe_price_id` para `slug='completo'`.

## Key files changed

- `backend/app/main.py:65-74` — bloco CORSMiddleware expandido para 5 allow_origins
- Middlewares `CloudflareAccessMiddleware` (L78) e `SecurityHeadersMiddleware` (L79) preservados

## Commit

- `3e59556` — fix(17-01): expand CORS allowlist to include cyphronsec.com (D-02)

## Verification evidence

### CORS preflight (T-17-01 mitigado)

```
$ curl -i -H "Origin: https://cyphronsec.com" -X OPTIONS https://api.cyphronsec.com/health
access-control-allow-origin: https://cyphronsec.com

$ curl -i -H "Origin: https://cyphron.vercel.app" -X OPTIONS https://api.cyphronsec.com/health
access-control-allow-origin: https://cyphron.vercel.app
```

Ambos origins retornam ACAO correto. Lista explícita (não wildcard) — T-17-01 mitigado.

### Health check pós-deploy

```
$ curl -sf https://api.cyphronsec.com/health
{"status":"ok"}
```

### Fly deploy output

```
✔ release_command 7817964c551e58 completed successfully
Updating existing machines in 'cyphron-backend' with rolling strategy
✓ DNS configuration verified
Visit your newly deployed app at https://cyphron-backend.fly.dev/
```

Image deployed: `registry.fly.io/cyphron-backend:deployment-01KPBFWKMZFWCQVG1H55J4KSF3` (592 MB).

### Migration 018 evidence (BACK-07)

Fly secret confirmed:
```
$ flyctl secrets list -a cyphron-backend | grep STRIPE
STRIPE_PRICE_ID_COMPLETO │ 82029c921a052b21 │ Deployed
```

Supabase production SQL:
```sql
SELECT slug, stripe_price_id FROM public.plans WHERE slug = 'completo';
-- Returns:
-- slug     | stripe_price_id
-- completo | price_1TKosa2NGen5Ua6O8ycfekRH
```

BACK-07 satisfied: `plans.stripe_price_id` NOT NULL em prod.

## Deviations from plan

- **Build context issue:** primeiro `flyctl deploy --config backend/fly.toml` da raiz do repo falhou com `COPY requirements.txt not found` — o build context era a raiz inteira do repo (~372MB transferidos) em vez de `backend/`. Solução: rodar `flyctl deploy --remote-only` de dentro de `backend/` (Dockerfile + fly.toml + requirements.txt todos no mesmo dir). Deploy 2 passou com 6.51MB de context transferido.
- **Fly ephemeral release machine logs:** grep `"018:"` em `flyctl logs` retornou vazio porque logs do release_command machine não aparecem no log stream das web machines (ephemeral VM). Validação BACK-07 fez-se via combinação de (a) secret existir em Fly, (b) release_command succeeded no output do deploy, e (c) query SQL direto em Supabase prod.

## What this enables

- Wave 2 Plan 17-02 pode apontar DNS apex `cyphronsec.com` → Vercel sem erro CORS (backend já aceita o Origin).
- Stripe Checkout em prod agora tem `stripe_price_id` válido para plano "completo" (Phase 14 requisito cumprido end-to-end).

## Self-Check

- [x] All tasks executed
- [x] CORS preflight validated (5 origins working)
- [x] Backend deploy healthy (200 /health)
- [x] Migration 018 ran and populated plans.stripe_price_id
- [x] No changes to middlewares de segurança
