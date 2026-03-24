# Arquitetura Cyphron — Guia Completo

> **Cyphron** — Plataforma AIOps de Monitoramento Contínuo de Segurança
> Versão: v1.0 | Data: Março 2026

---

## 1. Visão Geral

O Cyphron é uma plataforma interna de monitoramento contínuo de segurança para múltiplos clientes. Ele verifica websites e aplicações web 24/7, detecta anomalias, escaneia vulnerabilidades e gera relatórios profissionais em PDF.

**Público-alvo:** 2 operadores internos (Henrique + Igor), suportando 1–5 clientes simultâneos.

---

## 2. Tecnologias e Para Que Serve Cada Uma

### Backend (Python)

| Tecnologia | Versão | Para que serve |
|------------|--------|----------------|
| **FastAPI** | 0.115+ | Framework web assíncrono — recebe requisições HTTP do frontend |
| **Python** | 3.12+ | Linguagem principal do backend |
| **SQLAlchemy** | 2.0+ | ORM — mapeia tabelas do banco para classes Python |
| **Alembic** | 1.15+ | Migrações — versiona alterações no esquema do banco |
| **Celery** | 5.5+ | Fila de tarefas — executa monitores em background |
| **Redis** | 7 | Broker de mensagens — transporta tarefas entre Beat e Worker |
| **PostgreSQL** | 16 | Banco de dados relacional — armazena tudo |
| **asyncpg** | 0.30+ | Driver assíncrono — conecta FastAPI ao PostgreSQL sem bloquear |
| **psycopg** | 3.3+ | Driver síncrono — conecta Celery Workers ao PostgreSQL |
| **httpx** | 0.28+ | Cliente HTTP assíncrono — faz os checks de uptime |
| **WeasyPrint** | 68+ | Gera PDFs a partir de HTML/CSS |
| **matplotlib** | 3.10+ | Gera gráficos (gauge, barras, linhas) para os relatórios |
| **nvdlib** | 0.8+ | Consulta CVEs no NVD (National Vulnerability Database) |
| **anthropic** | 0.86+ | Integra com Claude AI para gerar resumos inteligentes |
| **pydnsbl** | 1.1+ | Verifica IPs em listas negras (blacklists DNS) |
| **python-whois** | 0.9+ | Consulta dados WHOIS de domínios |
| **geoip2** | 5.2+ | Localiza IPs geograficamente (MaxMind) |
| **slowapi** | 0.1+ | Rate limiting — protege endpoints contra abuso |
| **python-jose** | 3.4+ | Gera e valida tokens JWT para autenticação |
| **fastapi-mail** | 1.4+ | Envia emails (reset de senha, notificações) |

### Frontend (TypeScript/React)

| Tecnologia | Versão | Para que serve |
|------------|--------|----------------|
| **React** | 19 | Framework de UI — renderiza a interface |
| **Vite** | 8.0 | Bundler — compila e serve o frontend rapidamente |
| **TypeScript** | 5.9 | Tipagem estática — previne erros em tempo de desenvolvimento |
| **TailwindCSS** | 4.2 | Framework CSS — estilização com classes utilitárias |
| **shadcn/ui** | 4.1 | Componentes prontos — botões, cards, tabelas, modais |
| **Radix UI** | 1.4 | Componentes headless acessíveis (base do shadcn) |
| **React Router** | 7 | Roteamento — navegação entre páginas |
| **Zustand** | 5.0 | Estado global — gerencia dados compartilhados entre componentes |
| **TanStack Query** | 5.91 | Data fetching — cache e sincronização de dados do servidor |
| **Recharts** | 3.8 | Gráficos interativos no dashboard |
| **Lucide React** | 0.577 | Ícones SVG |
| **date-fns** | 4.1 | Formatação e manipulação de datas |
| **sonner** | 2.0 | Notificações toast (sucesso, erro, etc.) |

### Infraestrutura

| Tecnologia | Para que serve |
|------------|----------------|
| **Docker** | Containeriza cada serviço em ambientes isolados |
| **Docker Compose** | Orquestra todos os containers com um único comando |
| **Git** | Controle de versão do código |

---

## 3. Componentes e Como se Conectam

```
┌─────────────────────────────────────────────────────────────┐
│                      NAVEGADOR DO OPERADOR                  │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              FRONTEND (React + Vite)                  │  │
│  │         http://localhost:5173                          │  │
│  │                                                       │  │
│  │  Dashboard │ Clientes │ Alertas │ Configurações       │  │
│  └──────────────────────┬────────────────────────────────┘  │
│                         │ HTTP (fetch API)                   │
└─────────────────────────┼───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                  BACKEND (FastAPI)                           │
│              http://localhost:8000                           │
│                                                             │
│  /api/auth/*       → Autenticação (login, logout, reset)    │
│  /api/clients/*    → CRUD de clientes, domínios, endpoints  │
│  /api/dashboard/*  → Dados consolidados para o painel       │
│  /api/monitors/*   → Config de monitores, sparklines, CVEs  │
│  /api/alerts/*     → Listagem e gestão de alertas           │
│  /api/reports/*    → Geração e download de PDFs             │
│  /api/scores/*     → Scores de segurança                    │
│  /api/log-ingest/* → Recebimento de logs de acesso          │
└──────┬──────────────────────────────────┬───────────────────┘
       │ asyncpg (async)                  │ publica tarefas
       ▼                                  ▼
┌──────────────┐                 ┌────────────────┐
│              │                 │                │
│  PostgreSQL  │◄────────────────│     Redis      │
│   (porta     │  psycopg       │   (porta       │
│    5432)     │  (sync)        │    6379)       │
│              │       ▲        │                │
│  20+ tabelas │       │        │  Broker de     │
│  5 migrações │       │        │  mensagens     │
│              │       │        │                │
└──────────────┘       │        └───────┬────────┘
                       │                │
                       │                │ consome tarefas
                       │                ▼
                ┌──────┴──────────────────────────┐
                │        CELERY WORKER            │
                │                                 │
                │  Executa os 7 tipos de          │
                │  monitoramento em background    │
                │                                 │
                │  • Uptime (a cada 3 min)        │
                │  • SSL (diário 3h UTC)          │
                │  • Domínio (diário 3:30h UTC)   │
                │  • Blacklist (a cada 1h)        │
                │  • Logs (a cada 5 min)          │
                │  • CVEs (semanal seg 4h UTC)    │
                │  • Cloudflare (a cada 1h)       │
                │  • AI Summary (diário 6h UTC)   │
                │  • Score (diário 6:30h UTC)     │
                └─────────────────────────────────┘
                                 ▲
                                 │ agenda tarefas
                ┌────────────────┴────────────────┐
                │        CELERY BEAT              │
                │                                 │
                │  Scheduler — dispara tarefas    │
                │  nos horários configurados      │
                └─────────────────────────────────┘
```

### Resumo das Conexões

| De → Para | Protocolo | Propósito |
|-----------|-----------|-----------|
| Frontend → Backend | HTTP (fetch) | Requisições da API REST |
| Backend → PostgreSQL | asyncpg (TCP) | Leituras/escritas assíncronas |
| Backend → Redis | Celery | Publicar tarefas na fila |
| Celery Worker → Redis | Celery | Consumir tarefas da fila |
| Celery Worker → PostgreSQL | psycopg (TCP) | Salvar resultados dos monitores |
| Celery Beat → Redis | Celery | Agendar execução periódica |
| Celery Worker → APIs externas | HTTPS | NVD, Cloudflare, Claude AI, Telegram |

---

## 4. Fluxo de Dados: Do Check ao Dashboard

### Passo a Passo — Exemplo: Check de Uptime

```
PASSO 1: AGENDAMENTO
━━━━━━━━━━━━━━━━━━━━
Celery Beat (rodando 24/7)
  └─ A cada 3 minutos → envia tarefa "check_all_endpoints" para o Redis

PASSO 2: EXECUÇÃO
━━━━━━━━━━━━━━━━━
Celery Worker recebe a tarefa do Redis
  └─ Para cada cliente:
       ├─ Verifica se já checou recentemente (intervalo configurável por cliente)
       │   └─ Se checou há menos de 3 min → pula este cliente
       └─ Para cada endpoint do cliente:
            └─ Faz requisição HTTP GET com timeout de 10s
                 ├─ Resposta OK (200, <2s) → status = "up"
                 └─ Timeout ou erro → status = "down"

PASSO 3: ARMAZENAMENTO
━━━━━━━━━━━━━━━━━━━━━━
Worker salva no PostgreSQL (tabela monitor_results):
  {
    client_id: 1,
    monitor_type: "uptime",
    target: "https://api.cliente.com",
    status: "up",
    response_time_ms: 145,
    status_code: 200,
    checked_at: "2026-03-23T12:03:00Z"
  }

PASSO 4: ALERTAS (se necessário)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Se status = "down" ou response_time > 2000ms:
  ├─ Primeira falha → cria alerta HIGH
  ├─ Falha contínua >10 min → escala para CRITICAL
  ├─ Anti-flapping: agrupa 3+ falhas em 10min num único alerta
  └─ Envia notificação via Telegram (se configurado)

Se status = "up" e tinha alerta aberto:
  └─ Auto-resolve: fecha o alerta automaticamente

PASSO 5: DASHBOARD
━━━━━━━━━━━━━━━━━━
Operador abre o navegador → Frontend faz GET /api/dashboard/
  └─ Backend consulta:
       ├─ Último MonitorResult por tipo (uptime, ssl, domain, blacklist)
       ├─ Resumo de CVEs por severidade
       ├─ Detecções de log recentes
       ├─ Snapshot Cloudflare (se configurado)
       ├─ Último resumo AI
       └─ Score de segurança atual
  └─ Frontend renderiza:
       ├─ Card de saúde por cliente (verde/amarelo/vermelho)
       ├─ Badges de CVEs encontradas
       ├─ Gráficos de sparkline (uptime das últimas 24h)
       └─ Score geral de segurança
```

### Diagrama do Fluxo de Dados

```
                    ┌──────────┐
                    │  Celery  │
                    │   Beat   │
                    └────┬─────┘
                         │ agenda tarefa
                         ▼
                    ┌──────────┐      ┌──────────────────┐
                    │  Redis   │─────▶│  Celery Worker   │
                    │  (fila)  │      │                  │
                    └──────────┘      │  check_uptime()  │
                                      │  check_ssl()     │
                                      │  check_domain()  │
                                      │  scan_cves()     │
                                      │  analyze_logs()  │
                                      └────────┬─────────┘
                                               │
                         ┌─────────────────────┼─────────────────────┐
                         │                     │                     │
                         ▼                     ▼                     ▼
                  ┌──────────────┐    ┌──────────────┐     ┌──────────────┐
                  │   Salva      │    │ Cria/Escala  │     │   Notifica   │
                  │  Resultado   │    │   Alerta     │     │  Telegram    │
                  │  (monitor_   │    │  (alerts)    │     │  (se config) │
                  │   results)   │    │              │     │              │
                  └──────┬───────┘    └──────┬───────┘     └──────────────┘
                         │                   │
                         ▼                   ▼
                  ┌─────────────────────────────────────┐
                  │            PostgreSQL                │
                  │                                     │
                  │  monitor_results │ alerts │ clients  │
                  │  cve_findings │ log_detections       │
                  │  security_scores │ ai_summaries      │
                  └──────────────────┬──────────────────┘
                                     │
                                     │ consulta (asyncpg)
                                     ▼
                  ┌─────────────────────────────────────┐
                  │          FastAPI Backend             │
                  │     GET /api/dashboard/              │
                  │     consolida todos os dados         │
                  └──────────────────┬──────────────────┘
                                     │
                                     │ JSON response
                                     ▼
                  ┌─────────────────────────────────────┐
                  │          React Frontend              │
                  │                                     │
                  │  ┌─────┐ ┌─────┐ ┌─────┐ ┌──────┐  │
                  │  │Saúde│ │CVEs │ │Logs │ │Score │  │
                  │  │Cards│ │Badge│ │Detect│ │Gauge │  │
                  │  └─────┘ └─────┘ └─────┘ └──────┘  │
                  └─────────────────────────────────────┘
```

---

## 5. Os 7 Tipos de Monitoramento

| # | Monitor | Frequência | O que faz | Fonte |
|---|---------|------------|-----------|-------|
| 1 | **Uptime** | 3 min | Verifica se endpoints HTTP respondem com status 200 e tempo < 2s | Requisição HTTP direta |
| 2 | **SSL** | Diário (3h UTC) | Verifica validade do certificado SSL e dias para expirar | Conexão TLS direta |
| 3 | **Domínio** | Diário (3:30h UTC) | Verifica expiração do registro de domínio via WHOIS | python-whois |
| 4 | **Blacklist** | Horário | Verifica se IPs do cliente estão em listas negras de DNS | pydnsbl |
| 5 | **Logs** | 5 min | Analisa logs de acesso para detectar SQLi, XSS, brute force, etc. | Logs ingeridos via API |
| 6 | **CVE** | Semanal (seg 4h UTC) | Escaneia vulnerabilidades conhecidas nas tecnologias detectadas | NVD (nvdlib) |
| 7 | **Cloudflare** | Horário | Puxa métricas de WAF, DDoS, DNS e cache do Cloudflare | Cloudflare GraphQL |

**Extras automáticos:**
- **AI Summary** (diário 6h UTC) — Claude AI gera resumo inteligente das últimas 24h
- **Security Score** (diário 6:30h UTC) — calcula score ponderado de 5 categorias

---

## 6. Estrutura do Banco de Dados

### Tabelas Principais (20+)

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│     users       │     │    sessions     │     │    clients      │
├─────────────────┤     ├─────────────────┤     ├─────────────────┤
│ id              │     │ id              │     │ id              │
│ email           │◄────│ user_id (FK)    │     │ name            │
│ name            │     │ token           │     │ contact_email   │
│ password_hash   │     │ expires_at      │     │ api_key         │
│ is_active       │     └─────────────────┘     │ cloudflare_token│
└─────────────────┘                             │ expected_countries│
                                                └────────┬────────┘
                                                         │
                              ┌───────────────┬──────────┼──────────┬───────────────┐
                              ▼               ▼          ▼          ▼               ▼
                       ┌───────────┐  ┌───────────┐ ┌─────────┐ ┌────────────┐ ┌──────────┐
                       │  domains  │  │ endpoints │ │ alerts  │ │monitor_    │ │ monitor_ │
                       │           │  │           │ │         │ │ results    │ │ configs  │
                       │ domain    │  │ url       │ │severity │ │monitor_type│ │uptime_   │
                       │ client_id │  │ client_id │ │status   │ │target      │ │ interval │
                       └───────────┘  └───────────┘ │alert_type│ │status     │ │blacklist_│
                                                    │title    │ │response_ms│ │ interval │
                                                    │descript.│ │details    │ └──────────┘
                                                    │tech_data│ │checked_at │
                                                    └─────────┘ └───────────┘

                       ┌───────────────┐  ┌───────────────┐  ┌───────────────┐
                       │ technologies  │  │ cve_findings  │  │ access_logs   │
                       ├───────────────┤  ├───────────────┤  ├───────────────┤
                       │ client_id     │  │ client_id     │  │ client_id     │
                       │ name          │  │ technology_id │  │ source_ip     │
                       │ version       │  │ cve_id        │  │ method, path  │
                       └───────────────┘  │ cvss_score    │  │ status_code   │
                                          │ cvss_severity │  │ user_agent    │
                                          └───────────────┘  │ country_code  │
                                                             └───────────────┘

                       ┌───────────────┐  ┌───────────────┐  ┌───────────────┐
                       │log_detections │  │ ai_summaries  │  │security_scores│
                       ├───────────────┤  ├───────────────┤  ├───────────────┤
                       │ client_id     │  │ client_id     │  │ client_id     │
                       │detection_type │  │ summary_text  │  │ total         │
                       │ severity      │  │ generated_at  │  │ level         │
                       │ source_ip     │  └───────────────┘  │ categories    │
                       │matched_pattern│                     │ penalties     │
                       │ count         │  ┌───────────────┐  └───────────────┘
                       └───────────────┘  │   reports     │
                                          ├───────────────┤  ┌───────────────────┐
                                          │ client_id     │  │cloudflare_snapshots│
                                          │ title         │  ├───────────────────┤
                                          │ pdf_path      │  │ client_id         │
                                          └───────────────┘  │ snapshot_data     │
                                                             └───────────────────┘
```

---

## 7. Deploy Local vs Produção

### Deploy Local (Desenvolvimento)

```bash
# 1. Subir infraestrutura (PostgreSQL + Redis + Celery)
docker compose up -d

# 2. Backend (terminal 1)
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# 3. Frontend (terminal 2)
cd frontend
npm install
npm run dev  # porta 5173
```

**O que roda onde:**

| Componente | Onde roda | Porta |
|------------|-----------|-------|
| PostgreSQL | Container Docker | 5432 |
| Redis | Container Docker | 6379 |
| Celery Worker | Container Docker | — |
| Celery Beat | Container Docker | — |
| FastAPI Backend | Local (uvicorn --reload) | 8000 |
| React Frontend | Local (Vite dev server) | 5173 |

### Deploy em Produção

Para produção, todos os componentes rodam em containers Docker, idealmente em um VPS/cloud:

```yaml
# docker-compose.prod.yml (exemplo)
services:
  postgres:
    image: postgres:16
    volumes:
      - pgdata:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: cyphron
      POSTGRES_USER: cyphron
      POSTGRES_PASSWORD: ${DB_PASSWORD}  # senha forte
    restart: always

  redis:
    image: redis:7-alpine
    restart: always

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://cyphron:${DB_PASSWORD}@postgres:5432/cyphron
      - REDIS_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      # ... demais variáveis
    depends_on:
      - postgres
      - redis
    restart: always

  celery-worker:
    build: ./backend
    command: celery -A app.celery_app worker --loglevel=info
    # ... mesmas variáveis do backend
    depends_on:
      - postgres
      - redis
    restart: always

  celery-beat:
    build: ./backend
    command: celery -A app.celery_app beat --loglevel=info
    depends_on:
      - postgres
      - redis
    restart: always

  frontend:
    build: ./frontend
    ports:
      - "443:80"  # com HTTPS via reverse proxy
    restart: always
```

### Diferenças Local vs Produção

| Aspecto | Local | Produção |
|---------|-------|----------|
| Backend | `uvicorn --reload` (hot reload) | `uvicorn` sem reload ou gunicorn |
| Frontend | Vite dev server (HMR) | Build estático (`npm run build`) |
| Banco | Sem senha, porta exposta | Senha forte, porta interna |
| HTTPS | Não | Sim (Let's Encrypt / Cloudflare) |
| Variáveis | `.env` local | Secrets gerenciados |
| Logs | Console | Arquivo / serviço de logs |
| Backup | Não | Backup automático do PostgreSQL |

---

## 8. Estimativa de Custos de Infraestrutura (Produção)

### Cenário: 1–5 Clientes, 2 Operadores

#### Opção 1: VPS Único (Recomendado para Início)

| Recurso | Especificação | Custo Mensal (USD) |
|---------|---------------|-------------------|
| VPS (Hetzner/DigitalOcean) | 4 vCPU, 8GB RAM, 80GB SSD | $24–48 |
| Domínio (.com) | Registro anual | ~$1/mês |
| SSL | Let's Encrypt (gratuito) | $0 |
| **Subtotal Fixo** | | **$25–49/mês** |

#### APIs e Serviços Externos

| Serviço | Tier | Custo Mensal (USD) |
|---------|------|-------------------|
| Anthropic (Claude AI) | Pay-per-use* | $5–15 |
| NVD API | Gratuito (com API key) | $0 |
| MaxMind GeoIP | Lite (gratuito) | $0 |
| Cloudflare | Gratuito (para analytics) | $0 |
| Telegram Bot API | Gratuito | $0 |
| Email (SMTP) | Gmail ou serviço | $0–5 |
| **Subtotal APIs** | | **$5–20/mês** |

*\* Estimativa Claude AI: ~2 resumos diários/cliente × 5 clientes = 10 chamadas/dia. Haiku (on-demand) + Sonnet (diário) ≈ $0.15–0.50/dia.*

#### Custo Total Estimado

| Cenário | Mensal (USD) | Mensal (BRL)* |
|---------|-------------|---------------|
| **Mínimo** (1–2 clientes, VPS básica) | $30–40 | R$150–200 |
| **Médio** (3–5 clientes, VPS robusta) | $50–70 | R$250–350 |
| **Máximo** (5 clientes, tudo habilitado) | $70–100 | R$350–500 |

*\*Câmbio estimado: 1 USD = 5 BRL*

#### Opção 2: Cloud (AWS/GCP/Azure)

| Recurso | Serviço | Custo Mensal (USD) |
|---------|---------|-------------------|
| Compute | EC2 t3.medium / GCE e2-medium | $30–50 |
| Database | RDS PostgreSQL (db.t3.micro) | $15–25 |
| Cache | ElastiCache (cache.t3.micro) | $12–18 |
| Storage | EBS/PD (50GB) | $5 |
| **Subtotal Cloud** | | **$62–98/mês** |

> **Recomendação:** Para 1–5 clientes, um VPS único de $30–40/mês é suficiente. Todos os componentes (PostgreSQL, Redis, Celery, Backend, Frontend) cabem em 4 vCPU + 8GB RAM.

---

## 9. Diagrama de Arquitetura Simplificado

```
╔══════════════════════════════════════════════════════════════════════╗
║                        CYPHRON v1.0                                 ║
╠══════════════════════════════════════════════════════════════════════╣
║                                                                     ║
║  ┌─────────────┐        HTTP/JSON          ┌──────────────────┐    ║
║  │  FRONTEND   │◄─────────────────────────▶│    BACKEND       │    ║
║  │             │                           │                  │    ║
║  │  React 19   │    Cookies (sessão)       │  FastAPI         │    ║
║  │  Vite 8     │                           │  9 routers       │    ║
║  │  Tailwind 4 │                           │  Rate limiting   │    ║
║  │  shadcn/ui  │                           │  JWT auth        │    ║
║  │  Recharts   │                           │                  │    ║
║  │  Zustand    │                           │  Repositories    │    ║
║  │  React Query│                           │  Services        │    ║
║  │             │                           │  Schemas         │    ║
║  └─────────────┘                           └───────┬──────────┘    ║
║                                                    │               ║
║                                          ┌─────────┼─────────┐    ║
║                                          │         │         │    ║
║                                          ▼         ▼         ▼    ║
║  ┌───────────────────┐          ┌──────────┐  ┌──────────┐        ║
║  │  CELERY BEAT      │          │PostgreSQL│  │  Redis   │        ║
║  │  (Agendador)      │          │   16     │  │  7       │        ║
║  │                   │          │          │  │          │        ║
║  │  11 tarefas       │──────────┤ 20+      │  │ Broker   │        ║
║  │  periódicas       │  agenda  │ tabelas  │  │ de       │        ║
║  │                   │──via────▶│          │  │ tarefas  │        ║
║  └───────────────────┘  Redis   │ 5        │  │          │        ║
║                                 │ migrações│  └────┬─────┘        ║
║  ┌───────────────────┐          └──────────┘       │              ║
║  │  CELERY WORKER    │◄────────────────────────────┘              ║
║  │  (Executor)       │     consome tarefas                        ║
║  │                   │                                            ║
║  │  7 monitores      │────────▶ APIs Externas:                    ║
║  │  + AI summary     │           • NVD (CVEs)                     ║
║  │  + Score calc     │           • Cloudflare (WAF)               ║
║  │                   │           • Claude AI (Resumos)            ║
║  │  Alert engine:    │           • Telegram (Notificações)        ║
║  │  • Auto-escalação │           • DNSBL (Blacklists)             ║
║  │  • Anti-flapping  │           • WHOIS (Domínios)               ║
║  │  • Auto-resolve   │           • GeoIP (Localização)            ║
║  └───────────────────┘                                            ║
║                                                                   ║
║  ┌──────────────────────────────────────────────────────────────┐ ║
║  │                    DOCKER COMPOSE                            │ ║
║  │  Containers: postgres │ redis │ celery-worker │ celery-beat  │ ║
║  │  Volume: pgdata (persistência do banco)                     │ ║
║  └──────────────────────────────────────────────────────────────┘ ║
╚══════════════════════════════════════════════════════════════════════╝
```

---

## 10. Rotas do Frontend

| Rota | Página | Acesso |
|------|--------|--------|
| `/login` | Login | Público |
| `/forgot-password` | Recuperação de senha | Público |
| `/reset-password` | Reset de senha | Público |
| `/` | Dashboard principal | Protegido |
| `/clientes` | Gestão de clientes | Protegido |
| `/alertas` | Lista de alertas | Protegido |
| `/alertas/:id` | Detalhe do alerta | Protegido |
| `/configuracoes` | Configurações do operador | Protegido |

---

## 11. Sistema de Alertas

### Severidades e Fluxo

```
Condição detectada
       │
       ▼
  ┌──────────┐    primeira     ┌──────┐    >10 min     ┌──────────┐
  │  Normal  │────falha───────▶│ HIGH │────contínuo───▶│ CRITICAL │
  │          │                 │      │                │          │
  └──────────┘                 └──┬───┘                └──────────┘
       ▲                          │                         │
       │      auto-resolve        │                         │
       └──────────────────────────┘                         │
       │                                                    │
       └────────────────────────────────────────────────────┘
                        auto-resolve
```

### Anti-Flapping
Se 3+ falhas ocorrem em 10 minutos, são agrupadas em um único alerta ao invés de criar um alerta para cada falha.

### Tipos de Alerta

| Tipo | Gatilho |
|------|---------|
| `uptime_down` | Endpoint não responde |
| `uptime_slow` | Resposta > 2 segundos |
| `ssl_expiring` | Certificado expira em < 30 dias |
| `domain_expiring` | Domínio expira em < 30 dias |
| `blacklisted` | IP encontrado em blacklist DNS |
| `cve_found` | CVE crítica/alta encontrada |
| `log_rate_spike` | Pico anormal de requisições |
| `log_brute_force` | Tentativas de brute force detectadas |
| `log_sqli` | Tentativa de SQL injection |
| `log_xss` | Tentativa de Cross-Site Scripting |

---

## 12. Resumo Executivo

O Cyphron é uma plataforma de monitoramento de segurança construída com tecnologias modernas e comprovadas:

- **Frontend React** com componentes profissionais (shadcn/ui) e gráficos interativos
- **Backend FastAPI** assíncrono e performático com autenticação JWT
- **Celery + Redis** para execução paralela de 7 tipos de monitoramento 24/7
- **PostgreSQL** como banco relacional robusto com 20+ tabelas
- **Docker Compose** para deploy simplificado em um único comando
- **IA integrada** (Claude) para resumos inteligentes das últimas 24h
- **Relatórios PDF** profissionais com gráficos gerados automaticamente

**Custo estimado para rodar em produção:** R$150–350/mês (1–5 clientes).

**Tudo isso é gerenciado por 2 operadores, sem necessidade de equipe de infraestrutura dedicada.**
