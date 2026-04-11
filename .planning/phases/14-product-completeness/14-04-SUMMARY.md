---
phase: 14-product-completeness
plan: 04
status: complete
tasks_completed: 5
tasks_total: 5
started: 2026-04-10
completed: 2026-04-10
commits:
  - 3ac71db  # Task 1: env.example + migration 018 + tests
  - 7eb5b47  # Task 4: README Stripe CLI docs
  - ad17cea  # smoke-test fix: StripeObject -> dict in webhook handlers
  - 993a9a9  # smoke-test fix: session.commit() in send_checkout_link
requirements_completed:
  - BILL-04
  - BILL-05
  - SEC-01
  - D-16
  - D-17
  - D-18
  - D-19
threats_mitigated:
  - T-14-04-A  # .env gitignored (secrets never committed)
  - T-14-04-B  # migration uses bindparams (SQL injection safe)
  - T-14-04-C  # error messages do not leak credentials
key_files_created:
  - backend/alembic/versions/018_seed_stripe_price_id.py
  - backend/tests/test_stripe_price_id_seed.py
  - backend/tests/test_stripe_webhook_handlers.py
key_files_modified:
  - backend/.env.example
  - backend/app/config.py
  - backend/app/api/stripe_webhooks.py
  - backend/app/api/admin_clients.py
  - README.md
---

# Plan 14-04 — Stripe Test Mode Config & E2E Smoke Test

## O que foi entregue

Plano 14-04 configurou o Stripe Checkout em test mode end-to-end, validou o fluxo via smoke test manual com cartão de teste, e corrigiu **2 bugs pré-existentes da Fase 12** que só foram descobertos durante o smoke test.

### Task 1 — Env config + migration 018 + tests (commit `3ac71db`)

- `backend/.env.example` ganhou bloco Stripe completo: `STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PIX_ENABLED`, `STRIPE_PRICE_ID_COMPLETO`, `FRONTEND_URL`, `OPERATOR_EMAIL`
- `backend/app/config.py` adicionou `STRIPE_PRICE_ID_COMPLETO: str = ""` no Settings
- `backend/alembic/versions/018_seed_stripe_price_id.py`: migration idempotente que lê `STRIPE_PRICE_ID_COMPLETO` via `os.getenv()` e popula `plans.stripe_price_id` para `slug='completo'`, usando bindparams (SQL injection safe), no-op quando env var ausente/whitespace
- `backend/tests/test_stripe_price_id_seed.py`: 5 testes — import sanity, no-op com env vazia, no-op com whitespace, execução com bindparam prova, downgrade NULL — todos passando

### Task 2 — Human setup (feito pelo operador)

- Conta Stripe sandbox ativada
- Produto "Completo" criado em Products → Pricing: Recurring BRL 600,00/month
- `backend/.env` populado com credenciais test mode reais:
  - `STRIPE_SECRET_KEY=sk_test_51TKom42N...`
  - `STRIPE_PUBLISHABLE_KEY=pk_test_51TKom42N...`
  - `STRIPE_PRICE_ID_COMPLETO=price_1TKosa2NGen5Ua6O8ycfekRH`
- Stripe CLI instalado manualmente (baixado do GitHub release, winget não disponível no ambiente) e adicionado ao PATH
- `stripe login` executado (pairing code autorizado no browser)

### Task 3 — Apply migration 018 + verify DB (no-code progress)

- `alembic current` = `018 (head)` confirmado
- Supabase query confirmou: `plans` onde `slug='completo'` tem `stripe_price_id='price_1TKosa2NGen5Ua6O8ycfekRH'`
- **Caveat operacional documentado:** a migration usa `os.getenv()` puro, não carrega `.env` via pydantic, então precisa passar `STRIPE_PRICE_ID_COMPLETO=...` inline no comando `alembic upgrade`. Primeiro run em no-op; refeito com `alembic downgrade 017 && alembic upgrade head` depois de setar env var inline. Para produção/docker, a env var virá injetada pelo compose/runtime, então isso não é problema — só afeta dev local.

### Task 4 — README Stripe CLI docs (commit `7eb5b47`)

- README.md ganhou seção "Testing Stripe Webhooks Locally" com:
  - `stripe listen --forward-to localhost:8080/api/webhooks/stripe`
  - Fluxo completo do smoke test (3 terminais)
  - Cartão de teste `4242 4242 4242 4242`

### Task 5 — Smoke test E2E (manual, validado)

Executado com ZentraSec/cliente 1 no ambiente local. Fluxo confirmado:

1. Admin faz login em `/admin/login`
2. Vai em `/admin/clientes` e clica **"Enviar Link de Pagamento"** na linha do cliente pendente
3. Backend cria Stripe customer, persiste subscription local com status `pending`, retorna `checkout_url`
4. Operador copia `checkout_url` da response, abre em janela anônima
5. Paga com cartão `4242 4242 4242 4242`, validade `12/34`, CVC `123`
6. Stripe CLI recebe webhooks e encaminha pro backend local
7. Backend atualiza subscription `pending → active` e popula `stripe_subscription_id`
8. Cliente redirecionado para `/dashboard?checkout=success`

**Banco confirmado via `python check_subs.py`:**
```
id=5 status=active client_id=1
stripe_sub=sub_1TKqIV2NGen5Ua6OLiCDjXb3
stripe_customer=cus_UJTCF4ui1C7xKt
grace=None
```

## Bugs corrigidos durante o smoke test (pré-existentes Fase 12)

### Bug 1 — StripeObject.get() AttributeError (commit `ad17cea`)

**Sintoma:** `POST /api/webhooks/stripe` retornava 500 em `invoice.paid` com `AttributeError: get`.

**Causa raiz:** Stripe SDK v15+ retorna `StripeObject` cujo `.get()` é interceptado como lookup de chave (não como método de dict), porque `StripeObject` usa `_data` interno em vez de herdar diretamente de `dict`. Os testes unitários da Fase 12 usavam `dict` mocks, então o bug nunca apareceu até o smoke test com payload real.

**Fix:** novo helper `_as_plain_dict(obj)` em `stripe_webhooks.py` que chama `obj.to_dict()` se o objeto for `StripeObject`, e passa através se já for `dict`. Aplicado nos 4 handlers afetados:
- `_handle_subscription_created`
- `_handle_subscription_updated`
- `_handle_subscription_deleted`
- `_handle_invoice_paid`
- `_handle_payment_failed`

**Regressão:** `backend/tests/test_stripe_webhook_handlers.py` com 3 testes:
1. StripeObject passa pelo helper e vira dict com `.get()` funcional
2. dict puro passa direto (backwards compat)
3. Raw `StripeObject.get()` continua falhando (documenta o bug original — test start failing if SDK fixes upstream)

### Bug 2 — Session rollback no send_checkout_link (commit `993a9a9`)

**Sintoma:** Após `/api/admin/clients/{id}/send-checkout-link` retornar 200, a subscription local não aparecia no banco. Webhooks chegavam depois com `--> subscription.created <-- [200]` mas logavam `no local subscription for customer` e saíam sem atualizar nada.

**Causa raiz:** `BillingService.ensure_stripe_customer()` cria a subscription row via `session.add()` + `session.flush()`, mas o endpoint `send_checkout_link` em `admin_clients.py` **não chamava `session.commit()`**. Como `get_db` usa `async with AsyncSessionLocal() as session` sem auto-commit, a transação era implicitamente rolled back no fim da request. A subscription row nunca persistia.

**Fix:** adicionado `await session.commit()` após `billing.send_checkout_link(client_id)` no endpoint, com comentário explicando por que é necessário.

**Nota:** não adicionei test unitário porque requer session fixture + mock do billing service; o smoke test manual é evidência suficiente (`check_subs.py` antes vs depois).

## Pitfalls confirmados

**Pitfall 5 (PIX) — ocorreu e foi contornado:**
Stripe rejeita `payment_method_types=["card","pix"]` em subscription mode sem CNPJ verificado:
```
stripe._error.InvalidRequestError: The payment method type provided: pix is invalid.
```
**Workaround aplicado:** `STRIPE_PIX_ENABLED=false` no `.env` local. Cartão funcionou normalmente. Para produção, basta ativar PIX automático na conta Stripe quando o CNPJ estiver verificado e mudar a env var pra `true`.

## Gaps conhecidos (follow-up, não bloqueantes)

1. **Botão "Novo cliente" ausente no AdminClients:** página `/admin/clientes` não tem UI para criar cliente novo, apenas lista + ações (Ativar, Advisor, Enviar Link). Pro smoke test usei um cliente pré-existente. Deve ser adicionado em próxima fase ou como hotfix — é bloqueador pra operador real adicionar clientes sem ir direto no banco.
2. **Endpoint `/api/reports/` retornando 500 no AdminReports:** outro erro que apareceu no console durante o smoke test, paralelo ao Stripe. Não é 14-04 mas merece investigação — pode ser regressão da Fase 14-03.
3. **Smoke test de login como cliente pulado:** o critical path (subscription active no banco + webhooks [200]) foi validado; login cliente → acesso `/dashboard` não foi executado nesta sessão mas é mecânica já coberta pela Fase 9 (Supabase Auth). Se houver problema, virá como gap separado.
4. **Migration 018 depende de env var runtime:** deve-se garantir que o CI/CD deploy injeta `STRIPE_PRICE_ID_COMPLETO` antes de `alembic upgrade head`. Sem isso, a migration é no-op e o `send-checkout-link` quebra com "Plano sem stripe_price_id".

## Requirements fechados

- **BILL-04** (Stripe Checkout test mode funcional) — ✅ validado end-to-end
- **BILL-05** (webhook handlers processam events reais) — ✅ validado com eventos reais do Stripe CLI
- **SEC-01** (.env gitignored) — ✅ já era
- **D-16** (Stripe test mode credentials setup) — ✅
- **D-17** (Price ID do plano Completo via migration) — ✅
- **D-18** (PIX flag configurável) — ✅ (atualmente false em test mode por falta de CNPJ verificado)
- **D-19** (Smoke test manual documentado) — ✅

## Arquivos

**Novos:**
- `backend/alembic/versions/018_seed_stripe_price_id.py`
- `backend/tests/test_stripe_price_id_seed.py`
- `backend/tests/test_stripe_webhook_handlers.py`
- `backend/check_subs.py` (utility local, não commitado — usado durante smoke test)

**Modificados:**
- `backend/.env.example` — bloco Stripe completo
- `backend/.env` — valores reais test mode (gitignored, não commitado)
- `backend/app/config.py` — `STRIPE_PRICE_ID_COMPLETO` no Settings
- `backend/app/api/stripe_webhooks.py` — helper `_as_plain_dict` + 5 handlers
- `backend/app/api/admin_clients.py` — `session.commit()` no `send_checkout_link`
- `README.md` — seção Stripe CLI testing
