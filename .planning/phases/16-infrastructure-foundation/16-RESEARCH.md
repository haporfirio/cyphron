# Phase 16: Infrastructure Foundation - Research

**Researched:** 2026-04-15
**Domain:** Cloud infrastructure deployment (Fly.io, Supabase, Upstash, Cloudflare)
**Confidence:** HIGH

## Summary

Esta fase leva o backend FastAPI do Cyphron do ambiente local (docker-compose + localhost:8080) para producao no Fly.io, com banco Supabase dedicado, Redis Upstash como broker do Celery, e dominio cyphronsec.com protegido pelo Cloudflare (DNS + SSL + WAF free tier).

O Fly.io suporta nativamente multiple process groups via `[processes]` no `fly.toml`, permitindo rodar FastAPI, Celery worker, e Celery beat como Machines separadas dentro de um unico app. O `release_command` do Fly.io e ideal para rodar migrations do Alembic antes do deploy. O Upstash Redis requer conexao TLS (`rediss://`) com `ssl_cert_reqs=required`. O Supabase production deve ser um projeto separado, usando session mode pooler (porta 5432) que suporta prepared statements do asyncpg sem modificacoes no codigo existente.

**CRITICO:** O `entrypoint.sh` atual roda `alembic upgrade head` + `exec uvicorn` em sequencia. Para Fly.io multi-process, o entrypoint PRECISA ser modificado para aceitar comandos como argumentos (o fly.toml passa o comando do processo como argumento ao entrypoint). As migrations devem ser movidas para `release_command` no fly.toml.

**Primary recommendation:** Criar fly.toml com 3 process groups (web, worker, beat), adaptar entrypoint.sh para aceitar argumentos, usar release_command para Alembic, e configurar secrets via `fly secrets set`.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DNS-01 | Dominio cyphronsec.com registrado e apontando para Cloudflare DNS | Cloudflare Registrar oferece .com a $10.46/ano no custo; setup de nameservers documentado |
| DNS-02 | SSL certificado provisionado automaticamente via Cloudflare | SSL Universal gratuito com proxy ativo (orange cloud); modo Full (Strict) recomendado |
| DNS-03 | WAF basico ativo via Cloudflare free tier | Free Managed Ruleset deployado automaticamente; 5 custom rules disponiveis; DDoS protection unmetered |
| BACK-01 | Dockerfile de producao para FastAPI backend com healthcheck | Dockerfile existente precisa adaptacao: entrypoint flexivel + HEALTHCHECK instruction |
| BACK-02 | Backend deployado no Fly.io com env vars de producao | fly.toml com [processes], secrets via `fly secrets set`, region GRU (Sao Paulo) |
| BACK-03 | Celery worker deployado como processo separado no Fly.io | Process group `worker` no fly.toml; mesma Docker image, comando diferente |
| BACK-04 | Celery beat deployado como processo separado no Fly.io | Process group `beat` no fly.toml; mesma Docker image, comando diferente |
| BACK-05 | Supabase production project configurado (separado de dev) | Novo projeto Supabase, session mode pooler (porta 5432), Pro plan ($25/mes) |
| BACK-06 | Upstash Redis configurado como broker do Celery | Upstash free tier (500K cmd/mes), conexao TLS obrigatoria, URL format `rediss://` |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| DNS & SSL | CDN / Edge (Cloudflare) | -- | Cloudflare gerencia DNS, provisiona SSL automaticamente, proxya trafego |
| WAF / DDoS Protection | CDN / Edge (Cloudflare) | -- | Free Managed Ruleset protege na borda antes de chegar ao backend |
| Backend API (FastAPI) | API / Backend (Fly.io) | -- | Fly.io hospeda o container Docker com uvicorn |
| Background Tasks (Celery Worker) | API / Backend (Fly.io) | -- | Mesmo app Fly.io, process group separado |
| Scheduled Tasks (Celery Beat) | API / Backend (Fly.io) | -- | Mesmo app Fly.io, process group separado, single instance |
| Database (PostgreSQL) | Database / Storage (Supabase) | -- | Supabase managed PostgreSQL, projeto production separado |
| Message Broker (Redis) | Database / Storage (Upstash) | -- | Upstash serverless Redis como broker e backend do Celery |
| Database Migrations | API / Backend (Fly.io) | Database (Supabase) | release_command no Fly.io executa Alembic contra Supabase |

## Standard Stack

### Core

| Service | Tier/Version | Purpose | Why Standard |
|---------|-------------|---------|--------------|
| Fly.io | Pay-as-you-go | Container hosting (FastAPI + Celery) | Suporte nativo a multi-process, region GRU (SP), ~$15-20/mes para 3 machines [VERIFIED: fly.io/pricing] |
| Supabase | Pro ($25/mes) | Managed PostgreSQL production | Ja usado em dev; projeto separado para prod obrigatorio [VERIFIED: supabase.com/pricing] |
| Upstash Redis | Free tier (500K cmd/mes) | Celery broker + backend | TLS nativo, serverless, free tier suficiente para 1-5 clientes [VERIFIED: upstash.com/docs/redis/overall/pricing] |
| Cloudflare | Free plan | DNS, SSL, WAF, CDN | SSL automatico, WAF free managed ruleset, DDoS unmetered [VERIFIED: cloudflare.com/plans/free] |

### Supporting

| Tool | Version | Purpose | When to Use |
|------|---------|---------|-------------|
| flyctl CLI | latest | Deploy e gerenciamento do Fly.io | Instalacao necessaria no Windows (PowerShell) [VERIFIED: fly.io/docs/flyctl/install] |
| Docker | 29.3.1 (local) | Build da imagem Docker | Ja instalado; build local ou remoto via Fly.io [VERIFIED: local check] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Fly.io | Railway, Render | Railway mais simples mas menos controle multi-process; Render nao tem region Brasil |
| Upstash Redis | Fly.io Redis (managed) | Upstash free tier suficiente; Fly.io Redis custa ~$5/mes minimo |
| Session Mode Pooler | Transaction Mode Pooler (6543) | Transaction mode quebra prepared statements do asyncpg; session mode funciona sem mudancas no codigo |

**Installation (flyctl no Windows):**
```powershell
pwsh -Command "iwr https://fly.io/install.ps1 -useb | iex"
```

Depois autenticar:
```bash
fly auth login
```

**Custo estimado mensal total:**

| Servico | Custo |
|---------|-------|
| Fly.io (3 machines shared-cpu-1x 512MB, region GRU) | ~$10-15 |
| Supabase Pro | $25 |
| Upstash Redis Free | $0 |
| Cloudflare Free | $0 |
| Dominio cyphronsec.com (anual, ~$0.87/mes) | ~$1 |
| **Total estimado** | **~$36-41/mes** |

## Architecture Patterns

### System Architecture Diagram

```
                     Internet
                        |
                   [Cloudflare]
                   DNS + SSL + WAF
                   cyphronsec.com
                        |
              +---------+---------+
              |                   |
        (Phase 17)          [Fly.io App]
        Vercel Frontend     Region: GRU (Sao Paulo)
                                  |
                    +-------------+-------------+
                    |             |             |
               [web]        [worker]       [beat]
               FastAPI      Celery         Celery
               uvicorn      Worker         Beat
               port 8000    (no port)      (no port)
                    |             |             |
                    +------+------+             |
                           |                    |
              +------------+------------+       |
              |                         |       |
         [Supabase]              [Upstash Redis]
         PostgreSQL              TLS (rediss://)
         Session Pooler          Broker + Backend
         Port 5432
         (prod project)
```

### Recommended File Structure (novos arquivos)

```
backend/
  fly.toml              # Fly.io app configuration (NEW)
  Dockerfile            # Adaptado para multi-process (MODIFIED)
  entrypoint.sh         # Flexivel, aceita argumentos (MODIFIED)
  .dockerignore         # Otimizado para build (NEW/REVIEW)
```

### Pattern 1: Fly.io Multi-Process Groups

**What:** Um unico app Fly.io com 3 process groups (web, worker, beat), cada um rodando em Machines separadas com comandos diferentes.

**When to use:** Quando backend FastAPI precisa de Celery worker e beat como processos independentes.

**Example:**
```toml
# fly.toml
# Source: https://fly.io/docs/app-guides/multiple-processes/

app = "cyphron-backend"
primary_region = "gru"

[build]
  dockerfile = "Dockerfile"

[deploy]
  release_command = "alembic upgrade head"
  strategy = "rolling"

[processes]
  web = "uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2"
  worker = "celery -A app.celery_app worker --loglevel=info --concurrency=2"
  beat = "celery -A app.celery_app beat --loglevel=info"

[http_service]
  processes = ["web"]
  internal_port = 8000
  force_https = true
  auto_stop_machines = false
  auto_start_machines = true
  min_machines_running = 1

[checks.health]
  grace_period = "30s"
  interval = "15s"
  method = "get"
  path = "/health"
  port = 8000
  timeout = "10s"
  type = "http"
  processes = ["web"]

[env]
  BACKEND_URL = "https://cyphron-backend.fly.dev"

[[vm]]
  size = "shared-cpu-1x"
  memory = "512mb"
  processes = ["web"]

[[vm]]
  size = "shared-cpu-1x"
  memory = "512mb"
  processes = ["worker"]

[[vm]]
  size = "shared-cpu-1x"
  memory = "256mb"
  processes = ["beat"]
```
[VERIFIED: fly.io/docs/reference/configuration, fly.io/docs/app-guides/multiple-processes]

### Pattern 2: Entrypoint Flexivel para Multi-Process

**What:** Entrypoint que aceita comandos como argumentos do fly.toml, permitindo diferentes processos rodarem com a mesma imagem Docker.

**When to use:** Quando fly.toml define process groups que passam comandos ao entrypoint.

**Example:**
```bash
#!/bin/sh
set -e

# Se argumentos forem passados (fly.toml process command), executa-los
if [ $# -gt 0 ]; then
    exec "$@"
fi

# Fallback: comportamento default (dev/docker-compose)
echo "Running database migrations..."
alembic upgrade head

echo "Starting uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```
[VERIFIED: fly.io/docs/app-guides/multiple-processes - "Your entrypoint needs to be able to handle a command being passed to it"]

### Pattern 3: Upstash Redis TLS Connection

**What:** Celery conectando ao Upstash Redis via TLS com certificado validado.

**When to use:** Sempre que usar Upstash Redis (obrigatorio TLS).

**Example:**
```python
# REDIS_URL format para Upstash:
# rediss://:PASSWORD@HOST:PORT?ssl_cert_reqs=required

celery_app = Celery(
    "cyphron",
    broker=settings.REDIS_URL,  # rediss://...
    backend=settings.REDIS_URL,
)
```
[VERIFIED: upstash.com/docs/redis/integrations/celery]

**Nota:** O codigo atual em `celery_app.py` ja usa `settings.REDIS_URL` como broker e backend. Basta configurar a env var com o URL TLS do Upstash. Nenhuma mudanca de codigo necessaria no celery_app.py, apenas na env var REDIS_URL. [VERIFIED: analise do codigo em backend/app/celery_app.py]

### Pattern 4: Supabase Production Connection

**What:** Conectar ao Supabase production via session mode pooler (porta 5432) que suporta prepared statements.

**When to use:** Para o DATABASE_URL de producao apontando para Supabase.

**Example:**
```
# Session mode pooler (suporta prepared statements)
DATABASE_URL=postgresql+asyncpg://postgres.PROJECTID:PASSWORD@aws-0-sa-east-1.pooler.supabase.com:5432/postgres
```
[CITED: supabase.com/docs/guides/database/connecting-to-postgres]

**Nota:** O codigo existente em `database.py` ja configura `pool_recycle=1800` e `pool_pre_ping=True`, que sao boas praticas para conexao WAN com Supabase. Nenhuma mudanca de codigo necessaria. [VERIFIED: analise do codigo em backend/app/database.py]

### Anti-Patterns to Avoid

- **Transaction mode pooler (porta 6543) com asyncpg:** Quebra prepared statements, causa `PreparedStatementError`. Usar session mode (5432) que suporta. [CITED: github.com/supabase/supabase/issues/39227]
- **Rodar migrations no entrypoint de cada processo:** Com 3 process groups, cada um rodaria migrations. Usar `release_command` no fly.toml que roda uma unica vez antes do deploy. [CITED: fly.io/docs/reference/configuration]
- **auto_stop_machines = true para worker/beat:** Celery worker e beat devem rodar continuamente. Nao usar auto-stop para esses processos. [ASSUMED]
- **Committar .env com secrets:** Usar `fly secrets set` para variaveis sensiveis. Apenas variaveis nao-sensiveis vao no `[env]` do fly.toml. [CITED: fly.io/docs/apps/secrets]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SSL provisioning | Certs manuais, certbot | Cloudflare Universal SSL | Provisionamento automatico, renovacao zero-touch |
| DDoS protection | Rate limiting manual | Cloudflare Free WAF | Protecao na borda, unmetered, nao consome recursos do backend |
| Connection pooling | PgBouncer self-hosted | Supabase Supavisor (session mode) | Ja incluso no Supabase, zero config adicional |
| Redis hosting | Self-managed Redis VM | Upstash serverless | TLS incluso, free tier, zero ops |
| Container orchestration | docker-compose em VPS | Fly.io process groups | Auto-restart, health checks, rolling deploys, logs centralizados |
| Secret management | .env files copiados | Fly.io secrets | Criptografados em vault, injetados como env vars no boot |

**Key insight:** Esta fase inteira e sobre usar managed services. NENHUM componente de infraestrutura deve ser self-hosted. O deploy.sh existente (VPS-based com docker-compose) NAO deve ser usado -- ele e para o modelo antigo.

## Common Pitfalls

### Pitfall 1: Entrypoint nao aceita argumentos do fly.toml
**What goes wrong:** Fly.io passa o comando do process group como argumento ao entrypoint. O entrypoint atual ignora argumentos e sempre roda migrations + uvicorn.
**Why it happens:** O entrypoint foi escrito para docker-compose onde cada servico tem seu proprio `command:`.
**How to avoid:** Modificar entrypoint.sh para verificar `$#` e executar `exec "$@"` quando argumentos sao fornecidos.
**Warning signs:** Todos os 3 processos rodam uvicorn em vez dos comandos corretos; ou migrations rodam 3 vezes.

### Pitfall 2: Prepared statements quebram com Supabase transaction mode
**What goes wrong:** asyncpg cria prepared statements que sao invalidados pelo PgBouncer em transaction mode, causando `PreparedStatementError`.
**Why it happens:** Transaction mode (porta 6543) recicla conexoes entre queries, invalidando prepared statements.
**How to avoid:** Usar session mode pooler (porta 5432) que mantem a conexao dedicada e suporta prepared statements normalmente.
**Warning signs:** Erros intermitentes `prepared statement does not exist` nos logs.

### Pitfall 3: Production config validation bloqueia startup
**What goes wrong:** O `_validate_production_config()` em config.py exige CF_AUD_TAG, CF_TEAM_DOMAIN, STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, SECRET_KEY, ENCRYPTION_KEY -- e faz `sys.exit(1)` se qualquer uma faltar.
**Why it happens:** Essa validacao foi adicionada na Phase 5/6 para seguranca.
**How to avoid:** Garantir que TODAS as env vars obrigatorias estejam configuradas via `fly secrets set` ANTES do primeiro deploy. Lista completa:
  - `SECRET_KEY` (gerar com `python -c "import secrets; print(secrets.token_urlsafe(32))"`)
  - `ENCRYPTION_KEY` (gerar com `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)
  - `CF_AUD_TAG` (do Cloudflare Zero Trust -- pode ser necessario configurar CF Access primeiro)
  - `CF_TEAM_DOMAIN` (do Cloudflare Zero Trust)
  - `STRIPE_SECRET_KEY` (do Stripe Dashboard -- pode usar test key inicialmente)
  - `STRIPE_WEBHOOK_SECRET` (do Stripe Dashboard)
  - `DATABASE_URL` (connection string do Supabase production)
  - `REDIS_URL` (connection string do Upstash com rediss://)
  - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`, `SUPABASE_JWT_SECRET`
  - `GEMINI_API_KEY`
  - `FRONTEND_URL` (sera https://cyphronsec.com)
  - `BACKEND_URL` (sera https://cyphron-backend.fly.dev ou URL custom)
**Warning signs:** Container reinicia em loop infinito com exit code 1.

### Pitfall 4: CF_AUD_TAG obrigatorio mas Cloudflare Access pode nao estar configurado
**What goes wrong:** A validacao de producao exige CF_AUD_TAG, que vem do Cloudflare Zero Trust Access. Mas esta fase nao inclui setup de Cloudflare Access (que protege rotas /admin).
**Why it happens:** Na arquitetura original, o backend ficava atras de um Cloudflare Tunnel com CF Access. No Fly.io, o backend fica exposto diretamente.
**How to avoid:** Duas opcoes: (1) Configurar Cloudflare Access nesta fase para o dominio do backend, ou (2) Relaxar a validacao temporariamente para permitir CF_AUD_TAG vazio em producao, ou (3) Usar valores placeholder ate Cloudflare Access ser configurado. A opcao (1) e mais segura mas adiciona escopo. [ASSUMED - decisao do usuario necessaria]
**Warning signs:** Deploy falha com `FATAL: CF_AUD_TAG is not set`.

### Pitfall 5: Upstash Redis sem TLS causa connection refused
**What goes wrong:** Usar `redis://` em vez de `rediss://` no REDIS_URL.
**Why it happens:** Upstash exige TLS; a URL sem `rediss://` falha silenciosamente ou com connection error.
**How to avoid:** Copiar a URL exata do dashboard Upstash que ja vem com `rediss://`.
**Warning signs:** Celery worker nao conecta ao broker; logs mostram `ConnectionError` ou `TimeoutError`.

### Pitfall 6: Celery beat com multiplas instancias causa tasks duplicadas
**What goes wrong:** Se o beat process group for escalado para mais de 1 machine, tasks agendadas executam em duplicata.
**Why it happens:** Celery beat nao tem locking distribuido nativo.
**How to avoid:** NUNCA escalar beat acima de 1 instancia. No fly.toml, nao definir `min_machines_running > 1` para beat.
**Warning signs:** Tasks como `check-uptime-every-3-minutes` executam 2+ vezes por ciclo.

### Pitfall 7: Region mismatch entre Fly.io e Supabase/Upstash
**What goes wrong:** Latencia alta entre backend e banco/Redis se estiverem em regioes distantes.
**Why it happens:** Fly.io default pode ser `iad` (Virginia) enquanto Supabase pode estar em `sa-east-1`.
**How to avoid:** Colocar TUDO na regiao SA/Brasil: Fly.io em `gru` (Sao Paulo), Supabase em `sa-east-1`, Upstash em `sa-east-1` (se disponivel) ou `us-east-1` como fallback.
**Warning signs:** Requests ao /health levam 200ms+ sem load.

### Pitfall 8: Playwright no Dockerfile para PDF generation
**What goes wrong:** A imagem Docker instala Playwright + Chromium (~400MB+), aumentando significativamente o tamanho da imagem e o tempo de build no Fly.io.
**Why it happens:** O Dockerfile atual instala `playwright install --with-deps chromium` para geracao de PDFs.
**How to avoid:** Manter no Dockerfile por enquanto (funcionalidade necessaria), mas considerar otimizacao futura com multi-stage build ou cache de layers. O Fly.io cobra por imagem armazenada, mas o custo e marginal.
**Warning signs:** Deploy lento (5-10 min para build).

## Code Examples

### Exemplo 1: Configurar secrets no Fly.io
```bash
# Source: https://fly.io/docs/apps/secrets/

# Gerar chaves localmente
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# Configurar todas as secrets de uma vez (--stage nao reinicia entre cada uma)
fly secrets set \
  SECRET_KEY="$SECRET_KEY" \
  ENCRYPTION_KEY="$ENCRYPTION_KEY" \
  DATABASE_URL="postgresql+asyncpg://postgres.XXXXX:PASSWORD@aws-0-sa-east-1.pooler.supabase.com:5432/postgres" \
  REDIS_URL="rediss://:PASSWORD@HOST.upstash.io:6379?ssl_cert_reqs=required" \
  SUPABASE_URL="https://XXXXX.supabase.co" \
  SUPABASE_ANON_KEY="eyJ..." \
  SUPABASE_SERVICE_KEY="eyJ..." \
  SUPABASE_JWT_SECRET="..." \
  CF_AUD_TAG="..." \
  CF_TEAM_DOMAIN="https://TEAM.cloudflareaccess.com" \
  STRIPE_SECRET_KEY="sk_live_..." \
  STRIPE_WEBHOOK_SECRET="whsec_..." \
  GEMINI_API_KEY="..." \
  FRONTEND_URL="https://cyphronsec.com" \
  BACKEND_URL="https://cyphron-backend.fly.dev" \
  STRIPE_PRICE_ID_COMPLETO="price_..."
```
[VERIFIED: fly.io/docs/apps/secrets]

### Exemplo 2: Primeiro deploy no Fly.io
```bash
# Source: https://fly.io/docs/getting-started/launch/

cd backend

# Criar o app (nao faz deploy ainda)
fly launch --no-deploy --name cyphron-backend --region gru

# Editar fly.toml gerado (ou sobrescrever com o template pesquisado)

# Configurar secrets (exemplo acima)

# Deploy
fly deploy
```
[VERIFIED: fly.io/docs/flyctl/launch]

### Exemplo 3: Verificar deploy
```bash
# Ver status das machines
fly status

# Ver logs em tempo real
fly logs

# Testar healthcheck
curl https://cyphron-backend.fly.dev/health
```
[VERIFIED: fly.io/docs/flyctl]

### Exemplo 4: Escalar machines
```bash
# Ver machines atuais
fly scale show

# Escalar worker (se precisar mais concorrencia)
fly scale count worker=2

# NUNCA escalar beat acima de 1
fly scale count beat=1
```
[VERIFIED: fly.io/docs/app-guides/multiple-processes]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| docker-compose em VPS (deploy.sh) | Fly.io managed containers | Esta fase | Elimina gerenciamento de VPS, auto-restart, rolling deploys |
| Redis local (docker-compose) | Upstash serverless Redis | Esta fase | Zero ops, TLS automatico, free tier |
| PostgreSQL local ou single Supabase | Supabase production separado | Esta fase | Isolamento dev/prod, backups automaticos (Pro plan) |
| Cloudflare Tunnel (CF Access) | Fly.io + Cloudflare DNS proxy | Esta fase | Backend diretamente na internet via Fly.io, protegido por Cloudflare proxy |

**Deprecated/outdated:**
- `deploy.sh`: Script de deploy para VPS com docker-compose. NAO USAR para Fly.io.
- `docker-compose.prod.yml`: Configurado para VPS com postgres local + cloudflared tunnel. NAO USAR em producao Fly.io.
- `nginx/`: Reverse proxy nao necessario no Fly.io (Fly.io faz TLS termination + proxy automaticamente).

## Assumptions Log

> Lista de todas as claims marcadas [ASSUMED] nesta pesquisa.

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | auto_stop_machines deve ser false para worker/beat | Anti-Patterns | Se true, Celery para de processar tasks quando idle; tasks agendadas nao executam |
| A2 | CF_AUD_TAG e obrigatorio para primeiro deploy -- opcoes para resolver | Pitfall 4 | Deploy falha com FATAL error; pode atrasar a fase se CF Access nao estiver configurado |
| A3 | Upstash disponivel em sa-east-1 (regiao Brasil/SA) | Pitfall 7 | Se nao disponivel, latencia maior; fallback us-east-1 |

## Open Questions

1. **CF_AUD_TAG no primeiro deploy**
   - What we know: `_validate_production_config()` exige CF_AUD_TAG nao-vazio para `is_prod=True`. Cloudflare Access precisa ser configurado para obter essa tag.
   - What's unclear: O usuario quer configurar Cloudflare Access nesta fase, ou relaxar a validacao temporariamente?
   - Recommendation: Configurar Cloudflare Access basico nesta fase (apenas para o dominio do backend) para nao comprometer seguranca. Alternativa: usar Stripe test keys + CF Access placeholder, mas isso requer mudanca temporaria no codigo.

2. **Dominio cyphronsec.com registrado?**
   - What we know: O usuario mencionou que cyphron.com pode estar ocupado. cyphronsec.com e o dominio escolhido.
   - What's unclear: Se o dominio ja foi registrado ou precisa ser comprado nesta fase.
   - Recommendation: Incluir registro do dominio como primeira task manual da fase. Cloudflare Registrar e a opcao ideal ($10.46/ano, zero markup).

3. **Stripe keys: live ou test para primeiro deploy?**
   - What we know: CNPJ pendente bloqueia Stripe PIX. Mas STRIPE_SECRET_KEY e obrigatorio para o app iniciar.
   - What's unclear: Usar live keys (inativas) ou test keys?
   - Recommendation: Usar live keys do Stripe (modo live com PIX desabilitado, como ja configurado com `STRIPE_PIX_ENABLED=False`). As keys live podem ser obtidas mesmo sem CNPJ.

4. **Upstash 500K commands/mes e suficiente?**
   - What we know: Celery beat tem ~15 tasks agendadas, varias rodando a cada 3-5 minutos. Estimativa: ~500 execucoes/dia * ~5 commands/task = ~2500 Redis commands/dia = ~75K/mes.
   - What's unclear: Overhead exato do Celery (heartbeats, acks, results) pode multiplicar isso.
   - Recommendation: Comecar com free tier. Se exceder, Upstash Pay-as-You-Go cobra $0.20/100K commands extras. Monitorar no dashboard Upstash.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | Dockerfile build | Yes | 29.3.1 | -- |
| flyctl CLI | Fly.io deploy | **No** | -- | Instalar via PowerShell (pwsh -Command "iwr https://fly.io/install.ps1 -useb \| iex") |
| Python 3 | Gerar secrets | Yes | 3.14.3 | -- |
| GitHub CLI (gh) | Phase 17 (CI/CD) | Yes | 2.67.0 | -- |
| Node.js | Phase 17 (frontend) | Yes | 24.14.0 | -- |

**Missing dependencies with no fallback:**
- Nenhum (flyctl pode ser instalado facilmente)

**Missing dependencies with fallback:**
- `flyctl`: Nao instalado. Instalar como primeira task da fase.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-asyncio |
| Config file | backend/pyproject.toml |
| Quick run command | `cd backend && python -m pytest tests/test_config_validation.py -x` |
| Full suite command | `cd backend && python -m pytest tests/ -x --timeout=30` |

### Phase Requirements -> Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DNS-01 | Dominio resolve via Cloudflare | manual-only | `nslookup cyphronsec.com` (post-deploy) | N/A manual |
| DNS-02 | SSL valido no browser | manual-only | `curl -I https://cyphronsec.com` (post-deploy) | N/A manual |
| DNS-03 | WAF ativo no Cloudflare | manual-only | Verificar no Cloudflare Dashboard | N/A manual |
| BACK-01 | Dockerfile build com healthcheck | smoke | `docker build -t cyphron-test ./backend && docker run --rm cyphron-test python -c "print('ok')"` | N/A smoke |
| BACK-02 | Backend responde /health em prod | smoke | `curl https://cyphron-backend.fly.dev/health` (post-deploy) | N/A smoke |
| BACK-03 | Celery worker roda | smoke | `fly logs --process worker` (post-deploy) | N/A smoke |
| BACK-04 | Celery beat roda | smoke | `fly logs --process beat` (post-deploy) | N/A smoke |
| BACK-05 | Supabase prod conectado | smoke | Healthcheck retorna 200 (DB connected) | N/A smoke |
| BACK-06 | Upstash Redis conectado | smoke | Healthcheck retorna 200 (broker connected) | N/A smoke |

### Sampling Rate

- **Per task commit:** Build Docker image localmente para verificar syntax
- **Per wave merge:** `fly deploy` + verificar `fly status` + `curl /health`
- **Phase gate:** Todos os 5 success criteria verificados manualmente

### Wave 0 Gaps

- [ ] Nenhum teste automatizado novo necessario para esta fase (infraestrutura validada por smoke tests manuais pos-deploy)
- [ ] O teste existente `test_config_validation.py` pode ser rodado para verificar que as env vars de producao passam na validacao

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | Indiretamente | CF Access JWT validation (middleware existente) |
| V3 Session Management | Nao | Nao muda nesta fase |
| V4 Access Control | Indiretamente | CF Access protege rotas admin |
| V5 Input Validation | Nao | Nao muda nesta fase |
| V6 Cryptography | Sim | TLS obrigatorio (Cloudflare SSL + Upstash rediss://) |
| V9 Communications | Sim | HTTPS enforced (Cloudflare + Fly.io force_https) |
| V10 Malicious Code | Nao | Nao muda nesta fase |
| V14 Configuration | Sim | Secrets em vault (Fly.io secrets), nao .env commitado |

### Known Threat Patterns for Deploy Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Secrets vazando em logs | Information Disclosure | `fly secrets set` (encrypted vault); nunca echo env vars |
| Man-in-the-middle (DB connection) | Tampering | Supabase SSL enforced; Upstash TLS obrigatorio |
| Backend exposto sem WAF | Denial of Service | Cloudflare proxy (orange cloud) com DDoS protection |
| Credentials em .env commitado | Information Disclosure | .gitignore ja inclui .env; usar `fly secrets` exclusivamente |
| DNS hijacking | Spoofing | Cloudflare DNS + DNSSEC (se disponivel no free plan) |

## Sources

### Primary (HIGH confidence)
- [fly.io/docs/reference/configuration] - fly.toml full reference: processes, http_service, deploy, checks, env, vm
- [fly.io/docs/app-guides/multiple-processes] - Multi-process groups architecture and entrypoint interaction
- [fly.io/docs/apps/secrets] - Secrets management via flyctl
- [fly.io/docs/about/pricing] - Machine pricing per hour/month
- [upstash.com/docs/redis/integrations/celery] - Celery + Upstash Redis TLS configuration
- [upstash.com/docs/redis/overall/pricing] - Free tier: 500K commands/month, 256MB
- [supabase.com/docs/guides/database/connecting-to-postgres] - Connection string formats and pooler modes
- [developers.cloudflare.com/waf/get-started] - Free WAF managed ruleset auto-deployed
- [Codebase analysis] - backend/app/config.py, celery_app.py, database.py, entrypoint.sh, Dockerfile, docker-compose.yml

### Secondary (MEDIUM confidence)
- [fly.io/django-beats/celery-async-tasks-on-fly-machines] - Celery + Fly.io patterns (Django but applicable)
- [github.com/supabase/supabase/issues/39227] - asyncpg prepared statements issue with transaction mode
- [cloudflare.com/plans/free] - Free plan features overview

### Tertiary (LOW confidence)
- [community.fly.io threads] - Community patterns for Flask/Django Celery, adaptados para FastAPI

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Todas as tecnologias verificadas em documentacao oficial com pricing atual
- Architecture: HIGH - Fly.io multi-process documentado oficialmente com exemplos; fly.toml reference completo
- Pitfalls: HIGH - Pitfalls 1-3 derivados de analise direta do codigo-fonte; 4-7 de documentacao oficial

**Research date:** 2026-04-15
**Valid until:** 2026-05-15 (30 dias - stack estavel, pricing pode mudar)
