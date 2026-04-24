---
plan: 17-02
status: complete
completed: 2026-04-16
commits: [4723aec]
requirements_satisfied: [FRONT-01, FRONT-02, FRONT-03]
threats_mitigated: [T-17-04]
---

# Plan 17-02 SUMMARY — cyphronsec.com live on Vercel via Cloudflare DNS

## What was built

Domínio raiz `cyphronsec.com` e `www.cyphronsec.com` conectados ao projeto Vercel `cyphron` via CNAME records no Cloudflare DNS (proxy OFF). Vercel emitiu cert Let's Encrypt automaticamente. Descoberto e corrigido bug SPA fallback durante Task 4 (vercel.json ausente causava 404 em rotas não-raiz).

## Vercel domains configured

- `cyphronsec.com` — connected to production environment (apex canonical)
- `www.cyphronsec.com` — configured as 307 redirect → `cyphronsec.com`

## Cloudflare DNS records added

| Type | Name | Content | Proxy | Status |
|------|------|---------|-------|--------|
| CNAME | @ (cyphronsec.com) | 6557ae63466fc498.vercel-dns-017.com | DNS only (cinza) | Added |
| CNAME | www | 6557ae63466fc498.vercel-dns-017.com | DNS only (cinza) | Added |

Records existentes da Fase 16 preservados (api → cyphron-backend.fly.dev proxied, _acme-challenge, _fly-ownership).

## Key files added

- `frontend/vercel.json` — SPA rewrite rules (fix 404 em /login, /dashboard etc.)

## Commits

- `4723aec` — fix(17-02): add vercel.json SPA rewrite to fix /login 404 NOT_FOUND

## Verification evidence

### DNS resolution

```
$ nslookup cyphronsec.com
Addresses: 216.198.79.65, 64.29.17.65  (Vercel Edge)
```

### Smoke tests (Task 3)

```
=== Test 1: FRONT-02 apex serve Cyphron ===
PASS: HTML contains 'cyphron'

=== Test 2: FRONT-02 www redirect ===
HTTP/1.1 308 Permanent Redirect
Location: https://cyphronsec.com/

=== Test 3: T-17-04 SSL cert issuer (via openssl) ===
issuer=C=US, O=Let's Encrypt, CN=R12
subject=CN=cyphronsec.com
notBefore=Apr 16 15:27:50 2026 GMT
notAfter=Jul 15 15:27:49 2026 GMT

=== Test 4: Backend api ainda healthy ===
{"status":"ok"}
```

Redirect www→apex foi **308 Permanent** (mais forte que 307 pedido — melhor pra SEO).

### Browser validation (Task 4)

- ✅ Landing page carrega em `https://cyphronsec.com/`
- ✅ `https://www.cyphronsec.com` redireciona pra apex automaticamente
- ✅ `/login` retorna 200 (após fix vercel.json + redeploy)
- ✅ Login com credencial inválida retorna "email ou senha inválidos" — confirmação de que request bateu em `api.cyphronsec.com` e recebeu 401 sem erro CORS
- ✅ Sem erros vermelhos no Console DevTools

## Deviations from plan

- **Vercel DNS novo sistema:** plan previa A record (76.76.21.21). Vercel agora recomenda CNAME @ → `6557ae63466fc498.vercel-dns-017.com` (IP range expansion). Cloudflare CNAME flattening suporta CNAME no apex nativamente, então funciona. Mais robusto para rotação futura de IPs Vercel.
- **SPA 404 bug descoberto durante Task 4:** `/login` retornava 404 NOT_FOUND do Vercel (não do React). Causa: ausência de `vercel.json` com rewrite rules. Fix: criado `frontend/vercel.json` com `{"source": "/(.*)", "destination": "/index.html"}`. Auto-deploy Vercel após push master resolveu em ~1min.
- **Redirect 308 em vez de 307:** Vercel aplicou 308 Permanent mesmo quando config era 307 Temporary. Isso é melhor (cache mais duradouro, SEO) — sem ajuste necessário.

## Known issue (não bloqueia fase)

Botão "Criar conta" na UI login não faz nada — é lixo de UI v1 que ficou. Decisão de negócio já registrada: **cliente não cria conta sozinho, operador cria** (memory: feedback_client_flow.md). Marcar pra limpar em fase de UI polish futura.

## What this enables

- Domínio profissional `cyphronsec.com` funcional para reunião [accelerator program]
- Todas as rotas SPA (login, dashboard, admin) acessíveis direto por URL
- Frontend e backend em domínios cohesivos (cyphronsec.com + api.cyphronsec.com)
- Wave 3 Plan 17-05 pode rodar validação end-to-end

## Self-Check

- [x] cyphronsec.com retorna 200 com landing Cyphron
- [x] www.cyphronsec.com redireciona 308 → apex
- [x] Cert Let's Encrypt válido (valid until 2026-07-15)
- [x] api.cyphronsec.com continua healthy
- [x] Login real no browser confirma CORS end-to-end OK
- [x] Cloudflare DNS records com proxy cinza (T-17-04 mitigado)
