# Phase 3: Deep Monitoring - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-23
**Phase:** 03-deep-monitoring
**Areas discussed:** Ingestão de logs, Detecção de ataques, CVE scanning + fingerprinting, Cloudflare + AI summaries

---

## Ingestão de logs

### Como logs chegam ao sistema

| Option | Description | Selected |
|--------|-------------|----------|
| Upload manual | Operador faz upload de arquivos pela UI. Simples, sem instalar nada. | |
| API push endpoint | Endpoint HTTP POST, cliente configura rsyslog/filebeat. Automático. | ✓ |
| Cloudflare Logpush | Cloudflare envia logs automaticamente. Só pra clientes CF. | |

**User's choice:** API push endpoint
**Notes:** Configuração única por cliente no onboarding (~15min). Evita gargalo de upload manual se múltiplos clientes tiverem incidentes simultâneos. Mantém filosofia de automação máxima junto com Cloudflare API.

### Formatos de log aceitos (multi-select)

| Option | Description | Selected |
|--------|-------------|----------|
| Nginx access log | Formato combined/custom do nginx | ✓ |
| Apache access log | Formato combined/common do Apache | ✓ |
| Cloudflare JSON | JSON nativo do Cloudflare Logpush | ✓ |
| JSON genérico | Qualquer JSON com campos mapeáveis | |

**User's choice:** Nginx, Apache, Cloudflare JSON

### Política de retenção

| Option | Description | Selected |
|--------|-------------|----------|
| 30 dias | Logs brutos por 30 dias, depois só agregados | |
| 90 dias | Retenção mais longa pra análise histórica | ✓ |
| Você decide | Claude escolhe valor sensato | |

**User's choice:** 90 dias

### Autenticação do endpoint

| Option | Description | Selected |
|--------|-------------|----------|
| API key por cliente | Key única gerada no cadastro, fácil de revogar | ✓ |
| Token JWT | Token assinado com expiração | |
| IP allowlist + API key | Combina API key com whitelist de IPs | |

**User's choice:** API key por cliente

### Storage de logs

| Option | Description | Selected |
|--------|-------------|----------|
| PostgreSQL | Tudo no banco, queries SQL, simplicidade | ✓ |
| Arquivos + metadata no DB | Logs em .gz, metadata no PostgreSQL | |
| Você decide | Claude escolhe | |

**User's choice:** PostgreSQL

### LGPD para IPs

| Option | Description | Selected |
|--------|-------------|----------|
| Armazenar normalmente | Legítimo interesse, retenção limitada | ✓ |
| Anonimizar após análise | IP completo por 7 dias, depois anonimiza | |
| Você decide | Claude avalia | |

**User's choice:** Armazenar IPs normalmente

---

## Detecção de ataques

### Níveis de severidade

| Option | Description | Selected |
|--------|-------------|----------|
| 3 níveis: INFO + HIGH + CRITICAL | INFO pra rate spikes leves e geo suspeita. HIGH pra patterns. CRITICAL pra brute force ativo. | ✓ |
| Só HIGH + CRITICAL | Consistente com Phase 2 | |
| Você decide | Claude define | |

**User's choice:** 3 níveis com INFO para logs

### Rate spikes

| Option | Description | Selected |
|--------|-------------|----------|
| Baseline automático | Aprende volume normal em 7 dias, alerta em 3x média | ✓ |
| Threshold fixo | Operador define manualmente | |
| Você decide | Claude escolhe | |

**User's choice:** Baseline automático

### Geolocalização suspeita

| Option | Description | Selected |
|--------|-------------|----------|
| Lista de países esperados | Operador configura países permitidos por cliente | ✓ |
| Detecção por anomalia | Sistema aprende geolocal habitual | |
| Você decide | Claude escolhe | |

**User's choice:** Lista de países esperados por cliente

### Integração com pipeline de alertas

| Option | Description | Selected |
|--------|-------------|----------|
| Mesmo pipeline | Usa monitor_service existente, novos alert_types | ✓ |
| Pipeline separado | Regras próprias de agrupamento | |
| Você decide | Claude avalia | |

**User's choice:** Mesmo pipeline

---

## CVE scanning + fingerprinting

### Profundidade do fingerprinting

| Option | Description | Selected |
|--------|-------------|----------|
| Headers + HTML + JS libs | Passive fingerprint, cobre 80% | |
| Wappalyzer-style completo | Padrões extensos de detecção | |
| Scan ativo com requests | Passive + requests a paths conhecidos | ✓ |

**User's choice:** Scan ativo com requests

### Fonte de dados CVE

| Option | Description | Selected |
|--------|-------------|----------|
| NVD API direta | Consulta API do NIST sob demanda | ✓ |
| Base local sincronizada | Dump NVD no PostgreSQL | |
| Você decide | Claude escolhe | |

**User's choice:** NVD API direta

### Frequência de scan

| Option | Description | Selected |
|--------|-------------|----------|
| 1x por semana | Scan manual disponível | ✓ |
| 1x por dia | Mais agressivo | |
| Você decide | Claude define | |

**User's choice:** 1x por semana

### Exibição no dashboard

| Option | Description | Selected |
|--------|-------------|----------|
| Indicador + lista detalhada | Card mostra contagem, expandido lista CVEs | ✓ |
| Só indicador resumido | Contagem + cor, detalhes na página de alertas | |
| Você decide | Claude define UX | |

**User's choice:** Indicador no card + lista detalhada

---

## Cloudflare + AI summaries

### Dados Cloudflare (multi-select)

| Option | Description | Selected |
|--------|-------------|----------|
| WAF events | Requisições bloqueadas/desafiadas | ✓ |
| DDoS mitigation stats | Volume de ataques mitigados | ✓ |
| Bot scores | Distribuição humano vs bot | ✓ |
| Bandwidth/cache stats | Total bandwidth, cache hit ratio | ✓ |

**User's choice:** Todos os 4 módulos

### Clientes sem Cloudflare

| Option | Description | Selected |
|--------|-------------|----------|
| Seção oculta | Só aparece pra quem tem CF configurado | ✓ |
| Seção com 'Não configurado' | Visível pra todos com mensagem | |
| Você decide | Claude escolhe UX | |

**User's choice:** Seção oculta

### Configuração Cloudflare

| Option | Description | Selected |
|--------|-------------|----------|
| API token por cliente | Token read-only na página de edição | ✓ |
| API token global | Um token pra todas as zones | |
| Você decide | Claude escolhe | |

**User's choice:** API token por cliente

### Modelo AI

| Option | Description | Selected |
|--------|-------------|----------|
| Claude API | Haiku/Sonnet via Anthropic SDK | ✓ |
| OpenAI GPT | GPT-4o-mini via OpenAI | |
| Modelo local (Ollama) | Llama/Mistral local | |
| Você decide | Claude escolhe | |

**User's choice:** Claude API

### Trigger e exibição de AI summaries

| Option | Description | Selected |
|--------|-------------|----------|
| On-demand por anomalia | Gera quando anomalia detectada, no detalhe do alerta | |
| Summary diário agendado | Consolida eventos 24h, card no dashboard | |
| Ambos | On-demand + diário | ✓ |

**User's choice:** Ambos

---

## Claude's Discretion

- Parser de logs (nginx/Apache/Cloudflare regex/parsing)
- Regex patterns para detecção de ataques
- Thresholds de brute force
- Lista de user-agents maliciosos
- Paths conhecidos para fingerprinting ativo
- Prompt engineering para AI summaries
- Estrutura de tabela PostgreSQL para logs
- Retry logic para NVD API e Cloudflare API
- Frequência de pull Cloudflare
- GeoIP database/service

## Deferred Ideas

None — discussion stayed within phase scope
