# Cyphron

Plataforma SaaS de monitoramento continuo de seguranca digital para PMEs brasileiras.

**Stack:** FastAPI + Celery + PostgreSQL (Supabase) + Redis | React 19 + Vite + Tailwind + shadcn/ui

## Arquitetura

```
frontend/          React 19 SPA (Vite + Tailwind + shadcn/ui)
backend/           FastAPI + SQLAlchemy async + Celery
  app/api/         Rotas REST (operador + cliente)
  app/monitors/    11 modulos de monitoramento (15 beat tasks)
  app/services/    Servicos de negocio (alertas, AI, email, PDF)
  app/models/      SQLAlchemy models (multi-tenant com RLS)
docker-compose.yml Redis + Celery Worker + Celery Beat
```

## Setup Local

### Pre-requisitos

- Python 3.12+
- Node.js 20+
- Docker e Docker Compose (para Redis e Celery)
- Conta Supabase (banco de dados gerenciado)

### 1. Clonar o repositorio

```bash
git clone <repo-url>
cd cyphron
```

### 2. Configurar variaveis de ambiente do backend

```bash
cp backend/.env.example backend/.env
```

Editar `backend/.env` com:

| Variavel | Descricao | Como obter |
|----------|-----------|------------|
| `DATABASE_URL` | URL do banco Supabase | Supabase Dashboard > Settings > Database > Connection string (usar `postgresql+asyncpg://`) |
| `SUPABASE_URL` | URL do projeto Supabase | Supabase Dashboard > Settings > API > Project URL |
| `SUPABASE_SERVICE_KEY` | Chave de servico Supabase | Supabase Dashboard > Settings > API > service_role key |
| `SUPABASE_ANON_KEY` | Chave anonima Supabase | Supabase Dashboard > Settings > API > anon key |
| `SUPABASE_JWT_SECRET` | Secret JWT do Supabase | Supabase Dashboard > Settings > API > JWT Secret |
| `ENCRYPTION_KEY` | Chave Fernet para encriptar dados sensiveis | Gerar com: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `SECRET_KEY` | Chave de sessao do operador | Trocar do valor padrao para producao |
| `GEMINI_API_KEY` | API key do Google Gemini (resumos AI) | Google AI Studio > API keys |
| `REDIS_URL` | URL do Redis | Padrao: `redis://localhost:6379/0` |

### 3. Configurar variaveis de ambiente do frontend

Criar `frontend/.env`:

```env
VITE_API_URL=http://localhost:8080
VITE_SUPABASE_URL=<sua-url-supabase>
VITE_SUPABASE_ANON_KEY=<sua-anon-key-supabase>
```

### 4. Subir servicos Docker (Redis, Celery)

```bash
docker compose up -d
```

Isso inicia: Redis, Celery Worker e Celery Beat.

### 5. Backend

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
python -m uvicorn app.main:app --port 8080 --reload
```

O backend roda em `http://localhost:8080`.

### 6. Frontend (outra janela de terminal)

```bash
cd frontend
npm install
npm run dev
```

O frontend roda em `http://localhost:5173`.

### 7. Celery (modo alternativo sem Docker)

Se preferir rodar Celery sem Docker (requer Redis local):

```bash
# Terminal 3 - Worker
cd backend
celery -A app.celery_app worker --loglevel=info

# Terminal 4 - Beat scheduler
cd backend
celery -A app.celery_app beat --loglevel=info
```

## Credenciais de Teste

### Operador (admin)

O operador de teste e criado pela fixture de testes:

| Campo | Valor |
|-------|-------|
| Email | `operator@cyphron.com` |
| Senha | `TestPass123!` |
| URL de acesso | `http://localhost:5173/admin/login` |

> **Nota:** Essas credenciais existem apenas no ambiente de testes (pytest). Para desenvolvimento local, crie um operador via seed ou diretamente no banco.

### Cliente

Clientes nao criam conta sozinhos. O fluxo de onboarding e controlado pelo operador:

1. Operador cria convite no painel admin (email + empresa)
2. Cliente recebe email com link de ativacao
3. Cliente define senha e acessa via `http://localhost:5173/login`

## Fluxo de Onboarding

1. **Operador loga** em `/admin/login` com credenciais de operador
2. **Operador cria convite** para o cliente (Painel Admin > Convites > Novo Convite)
3. **Cliente recebe email** com link de ativacao contendo token unico
4. **Cliente ativa conta** definindo senha no formulario de ativacao
5. **Cliente acessa** `/login` com email e senha
6. **Dashboard do cliente** exibe: score de seguranca, alertas ativos, resumos AI, relatorios PDF

## Endpoints da API

### Operador (autenticacao via cookie session)

| Prefixo | Descricao |
|---------|-----------|
| `/api/auth` | Login, logout, sessao do operador |
| `/api/dashboard` | Dashboard interno multi-cliente |
| `/api/clients` | CRUD de clientes, dominios, endpoints |
| `/api/alerts` | Gestao de alertas (listar, ler, resolver) |
| `/api/monitors` | Resultados dos monitores |
| `/api/scores` | Scores de seguranca |
| `/api/reports` | Relatorios PDF |
| `/api/logs` | Ingestao de logs (nginx, Apache, Cloudflare) |
| `/api/settings` | Configuracoes do sistema |

### Admin (autenticacao via cookie session)

| Prefixo | Descricao |
|---------|-----------|
| `/api/admin/invitations` | Convites para clientes |
| `/api/admin/metrics` | Metricas da plataforma |
| `/api/admin/plans` | Gestao de planos de assinatura |
| `/api/admin/clients` | Gestao administrativa de clientes |
| `/api/admin/system-health` | Saude do sistema |

### Cliente (autenticacao via Supabase JWT)

| Prefixo | Descricao |
|---------|-----------|
| `/api/client/auth` | Login, logout, signup do cliente |
| `/api/client/dashboard` | Dashboard do cliente (score, alertas, resumos) |
| `/api/client/alerts` | Alertas do cliente |
| `/api/client/reports` | Relatorios PDF do cliente |
| `/api/client/lgpd` | Conformidade LGPD (evidencias Art. 46/48/37/50) |
| `/api/client/ai-summaries` | Resumos AI com sugestoes de remediacao |
| `/api/client/settings` | Configuracoes da conta do cliente |
| `/api/client/billing` | Assinatura e cobranca (Stripe) |

### Integracao

| Prefixo | Descricao |
|---------|-----------|
| `/api/webhooks/stripe` | Webhook Stripe para eventos de assinatura |
| `/health` | Health check (sem autenticacao) |

## Monitores (Celery Beat)

15 tasks agendadas executam monitoramento continuo:

| Task | Frequencia | Descricao |
|------|-----------|-----------|
| Uptime check | 3 min | Verifica disponibilidade de endpoints HTTP |
| Blacklist check | 1 hora | Verifica IPs em 15 listas DNSBL |
| SSL check | Diario 03:00 | Verifica validade de certificados SSL |
| Domain check | Diario 03:30 | Verifica expiracao de dominios |
| Rate spike detection | 5 min | Detecta picos anormais de trafego |
| Brute force detection | 5 min | Detecta tentativas de forca bruta |
| Log purge | Diario 03:00 | Remove logs antigos (>90 dias) |
| CVE scan | Semanal (seg 04:00) | Scan de vulnerabilidades via NVD |
| Cloudflare pull | 1 hora | Coleta dados WAF, DDoS, bots |
| AI summaries | Diario 06:00 | Gera resumos AI dos ultimos 24h |
| Score calculation | Diario 06:30 | Recalcula score de seguranca 0-100 |
| Monitor results purge | Diario 02:00 | Remove resultados antigos |
| Audit logs purge | Diario 02:30 | Remove logs de auditoria antigos |
| Monthly reports | Mensal (dia 1, 08:00) | Gera relatorios PDF mensais |
| Session purge | Diario 01:30 | Remove sessoes expiradas |

## Testes

```bash
cd backend
pytest --timeout=30 -v
```

Para rodar apenas os testes de Celery Beat:

```bash
pytest tests/test_celery_beat_tasks.py -v
```

## Testing Stripe Webhooks Locally

Stripe envia eventos de webhook para uma URL publica. Para desenvolvimento
local, use o Stripe CLI para encaminhar eventos do modo teste para o backend
rodando na porta 8080.

### Setup inicial (uma vez)

1. Instalar o Stripe CLI:
   - Windows: `winget install stripe.stripe-cli`
   - Outros: ver [docs.stripe.com/stripe-cli/install](https://docs.stripe.com/stripe-cli/install)
2. Autenticar contra sua conta de test mode: `stripe login` (abre o navegador).

### Encaminhar webhooks (rodar em um terminal separado)

```bash
stripe listen --forward-to localhost:8080/api/webhooks/stripe
```

O CLI imprime um signing secret de sessao no startup:

```
> Ready! Your webhook signing secret is whsec_xxxxxxxxxxxxxxxx (^C to quit)
```

Copie esse valor `whsec_...` para `backend/.env`:

```
STRIPE_WEBHOOK_SECRET=whsec_xxxxxxxxxxxxxxxx
```

Em seguida reinicie o backend para ele carregar o novo secret. O webhook
secret e **escopo de sessao** — cada nova execucao de `stripe listen` gera
um secret diferente, entao atualize `.env` sempre que reiniciar o CLI.

### Disparar um evento de teste

Com `stripe listen` rodando e o backend reiniciado, dispare um evento falso:

```bash
stripe trigger checkout.session.completed
```

O CLI registra o evento, o backend recebe em `/api/webhooks/stripe`, e o
handler em `stripe_webhooks.py` processa (cria Subscription row, atualiza o
`setup_status` do cliente, etc.).

### Smoke test end-to-end (fluxo admin envia link de pagamento)

1. Rodar `stripe listen --forward-to localhost:8080/api/webhooks/stripe` no terminal A
2. Rodar o backend: `cd backend && uvicorn app.main:app --port 8080 --reload`
3. Rodar o frontend: `cd frontend && npm run dev`
4. Logar como operador em http://localhost:5173/admin/login
5. Ir em /admin/clientes, escolher um cliente e clicar em "Enviar link de pagamento"
6. Abrir o email do cliente e clicar no link de checkout
7. Completar o checkout com o cartao de teste `4242 4242 4242 4242`,
   qualquer validade futura, qualquer CVC
8. O Stripe dispara `checkout.session.completed`
9. O backend em `stripe_webhooks.py` processa: cria Subscription row e flipa
   status para `active`
10. Verificar: logar como cliente em http://localhost:5173/login, confirmar
    que o dashboard esta acessivel

## Licenca

Proprietario. Todos os direitos reservados.
