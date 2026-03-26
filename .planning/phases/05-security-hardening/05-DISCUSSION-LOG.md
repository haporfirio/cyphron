# Phase 5: Security Hardening - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-26
**Phase:** 05-security-hardening
**Areas discussed:** Audit log design, Criptografia de credenciais, Rate limiting e thresholds, Politica de headers (CSP)

---

## Audit Log Design

### Armazenamento

| Option | Description | Selected |
|--------|-------------|----------|
| Tabela no mesmo banco | Tabela audit_logs no Supabase, mesmo banco dos dados. Simples, consultavel via SQL, sem infra extra. | ✓ |
| Tabela separada + arquivo | Grava no banco E num arquivo de log estruturado (JSON lines). Redundancia, mas mais complexo. | |
| Voce decide | Claude escolhe a abordagem mais pragmatica. | |

**User's choice:** Tabela no mesmo banco (Recomendado)
**Notes:** None

### Escopo de Acoes

| Option | Description | Selected |
|--------|-------------|----------|
| So mutacoes | Criar/editar/deletar cliente, resolver alerta, editar config, gerar relatorio, login/logout. | ✓ |
| Mutacoes + leituras sensiveis | Tudo acima + visualizar credenciais, exportar dados, acessar relatorios. | |
| Voce decide | Claude define o escopo baseado nos requisitos HARD-05. | |

**User's choice:** So mutacoes (Recomendado)
**Notes:** None

### Interface no Dashboard

| Option | Description | Selected |
|--------|-------------|----------|
| Nao, so backend | Dados consultaveis via SQL/Supabase UI. Sem UI de auditoria no dashboard. | ✓ |
| Pagina simples de log | Tabela basica no dashboard mostrando ultimas acoes. | |
| Voce decide | Claude avalia se vale a pena ter UI nesta fase. | |

**User's choice:** Nao, so backend (Recomendado)
**Notes:** None

### Retencao

| Option | Description | Selected |
|--------|-------------|----------|
| 90 dias | Mesmo periodo dos logs de acesso (LOG_RETENTION_DAYS). Cleanup automatico via Celery Beat. | ✓ |
| Sem limite | Manter tudo para sempre. Volume baixo com 1-5 clientes. | |
| Voce decide | Claude define retencao pragmatica. | |

**User's choice:** 90 dias (Recomendado)
**Notes:** None

---

## Criptografia de Credenciais

### Gerenciamento de Chave Fernet

| Option | Description | Selected |
|--------|-------------|----------|
| Variavel de ambiente separada | ENCRYPTION_KEY como env var propria. Independente do SECRET_KEY. | |
| Derivar do SECRET_KEY | Usar PBKDF2/HKDF para derivar chave Fernet do SECRET_KEY existente. | |
| Voce decide | Claude escolhe a abordagem mais segura e pragmatica. | |

**User's choice:** Other — "O que seja menos complexo de eu entender e eficiente ao mesmo tempo, nao precisa ser a coisa mais seria do mundo, mas algo seguro."
**Notes:** Interpretado como ENCRYPTION_KEY separada (mais simples de entender) com implementacao pragmatica.

### Migracao de Valores em Texto Plano

| Option | Description | Selected |
|--------|-------------|----------|
| Migracao automatica no startup | Detecta valores nao-cifrados e criptografa automaticamente na primeira execucao. | |
| Script Alembic de migracao | Migracao unica via Alembic que criptografa todos os valores existentes. | |
| Voce decide | Claude define estrategia de migracao. | |

**User's choice:** Other — "Nao faco ideia."
**Notes:** Delegado ao Claude's discretion.

### Startup Validation

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, obrigatorio em producao | ENCRYPTION_KEY validada no startup junto com SECRET_KEY (HARD-06). Dev pode ter fallback. | ✓ |
| Nao, fallback para SECRET_KEY | Se ENCRYPTION_KEY nao definida, usa SECRET_KEY como fallback. | |

**User's choice:** Sim, obrigatorio em producao (Recomendado)
**Notes:** None

---

## Rate Limiting e Thresholds

### Endpoints Protegidos

| Option | Description | Selected |
|--------|-------------|----------|
| CRUD de clientes + config | Proteger endpoints de criacao/edicao/delecao de clientes, configuracoes e geracao de relatorios. | ✓ |
| Todos os endpoints da API | Rate limit global em todas as rotas. | |
| Voce decide | Claude define quais endpoints sao 'sensiveis'. | |

**User's choice:** CRUD de clientes + config (Recomendado)
**Notes:** None

### Threshold

| Option | Description | Selected |
|--------|-------------|----------|
| 30 req/min por IP | Generoso o suficiente para uso normal do operador. | |
| 60 req/min por IP | Mais relaxado. Menos chance de falso positivo. | ✓ |
| Voce decide | Claude define thresholds baseado no padrao de uso. | |

**User's choice:** 60 req/min por IP
**Notes:** None

---

## Politica de Headers (CSP)

### Nivel de Restricao CSP

| Option | Description | Selected |
|--------|-------------|----------|
| Moderado | Bloqueia scripts externos e iframes, permite inline styles (necessario pro shadcn/ui). | ✓ |
| Restritivo | Bloqueia tudo: inline scripts, inline styles, eval. Pode quebrar shadcn/ui. | |
| Voce decide | Claude define CSP que funciona com o stack atual. | |

**User's choice:** Moderado (Recomendado)
**Notes:** None

### Local de Aplicacao

| Option | Description | Selected |
|--------|-------------|----------|
| Middleware FastAPI | Aplicar via middleware no backend. Funciona em dev e prod. | |
| Voce decide | Claude define onde aplicar baseado na arquitetura. | ✓ |

**User's choice:** Voce decide
**Notes:** Delegado ao Claude's discretion.

---

## Claude's Discretion

- Estrategia de migracao de credenciais em texto plano (Alembic vs startup)
- Local de aplicacao dos security headers (middleware FastAPI vs outro)
- Detalhes tecnicos Fernet (campo types, encoding)
- Profundidade da validacao de inputs Pydantic (HARD-04)
- Formato do registro de audit log
- Supressao de stack traces em producao (HARD-10)

## Deferred Ideas

None — discussion stayed within phase scope
