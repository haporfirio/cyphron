# Requirements: AIOps

**Defined:** 2026-03-19
**Core Value:** Operadores (Henrique e Igor) conseguem monitorar múltiplos clientes em um único dashboard e gerar relatórios profissionais que justificam a cobrança mensal.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Authentication

- [x] **AUTH-01**: Operador pode fazer login com email e password
- [x] **AUTH-02**: Sessão do operador persiste entre refreshes do browser
- [x] **AUTH-03**: Operador pode fazer logout de qualquer página

### Client Management

- [x] **CLNT-01**: Operador pode adicionar novo cliente com nome, domínios e endpoints
- [x] **CLNT-02**: Operador pode editar configurações de um cliente existente
- [x] **CLNT-03**: Operador pode remover um cliente e seus dados associados
- [x] **CLNT-04**: Operador pode visualizar lista de todos os clientes com status resumido

### Dashboard

- [x] **DASH-01**: Operador vê dashboard multi-cliente com cards de status por cliente
- [x] **DASH-02**: Dashboard mostra health status consolidado (uptime, SSL, CVEs, blacklist) por cliente
- [x] **DASH-03**: Dashboard tem centro de notificações com histórico de alertas (read/unread)
- [x] **DASH-04**: Operador pode filtrar alertas por cliente e severidade

### Uptime Monitoring

- [x] **UPTM-01**: Sistema verifica HTTP health de endpoints cadastrados a cada 1-5 minutos
- [x] **UPTM-02**: Sistema registra response time e HTTP status code de cada check
- [x] **UPTM-03**: Sistema gera alerta no dashboard quando endpoint está down ou response time excede threshold

### SSL & Domain Monitoring

- [x] **CERT-01**: Sistema verifica expiração de certificado SSL de cada domínio cadastrado
- [x] **CERT-02**: Sistema gera alerta 30, 14 e 7 dias antes da expiração do SSL
- [x] **DOMN-01**: Sistema verifica expiração de domínio via WHOIS lookup
- [x] **DOMN-02**: Sistema gera alerta 60, 30 e 14 dias antes da expiração do domínio

### IP Blacklist Monitoring

- [x] **BLST-01**: Sistema verifica IPs dos clientes contra DNSBLs (Spamhaus, Barracuda, etc.)
- [x] **BLST-02**: Sistema gera alerta quando IP é detectado em blacklist

### Log Analysis & Anomaly Detection

- [x] **LOGS-01**: Sistema ingere e armazena access logs (nginx/Apache/Cloudflare JSON)
- [x] **LOGS-02**: Sistema detecta picos anormais de requisições (rate spikes)
- [x] **LOGS-03**: Sistema detecta geolocalizações suspeitas em acessos
- [x] **LOGS-04**: Sistema detecta user-agents maliciosos conhecidos
- [x] **LOGS-05**: Sistema gera alertas no dashboard para anomalias detectadas
- [x] **LOGS-06**: Sistema detecta tentativas de SQL Injection (patterns em parâmetros de URL/body)
- [x] **LOGS-07**: Sistema detecta tentativas de XSS (patterns de script injection em requests)
- [x] **LOGS-08**: Sistema detecta brute force (threshold de falhas de auth por IP em janela de tempo)
- [x] **LOGS-09**: Sistema detecta directory traversal e fuzzing (patterns de path manipulation)
- [x] **LOGS-10**: Sistema detecta SSRF patterns (requests internos/metadata endpoints)

### CVE Scanning

- [x] **VULN-01**: Sistema escaneia tecnologias do cliente (CMS, frameworks, JS libs, headers) contra base NVD/CVE
- [x] **VULN-02**: Sistema classifica vulnerabilidades encontradas por severidade (CVSS)
- [x] **VULN-03**: Sistema gera alerta para CVEs de severidade alta/crítica

### Technology Fingerprinting

- [x] **TECH-01**: Sistema auto-detecta CMS, frameworks e bibliotecas JS do site do cliente
- [x] **TECH-02**: Resultados do fingerprinting alimentam automaticamente o scan de CVE

### AI Log Summaries

- [x] **AISM-01**: Sistema gera resumo em linguagem natural das anomalias detectadas nos logs
- [x] **AISM-02**: Resumos AI são incluídos nos dados disponíveis para relatórios

### Operator Alerts

- [x] **ALRT-01**: Operador recebe notificação interna (dashboard + opcional Telegram pessoal) quando evento HIGH ou CRITICAL é detectado em qualquer monitor

### Cloudflare Integration

- [x] **CFIR-01**: Sistema puxa WAF events da API Cloudflare para clientes que usam Cloudflare
- [x] **CFIR-02**: Sistema puxa DDoS mitigation stats e bot scores da API Cloudflare
- [x] **CFIR-03**: Dados do Cloudflare são exibidos no dashboard do cliente

### Reports

- [x] **REPT-01**: Sistema gera dados agregados em template de relatório para operador revisar
- [x] **REPT-02**: Operador pode editar/customizar o relatório antes de exportar
- [x] **REPT-03**: Operador pode exportar relatório final em PDF
- [x] **REPT-04**: Relatório inclui security score unificado (0-100) por cliente

### Security Score

- [x] **SCOR-01**: Sistema calcula score 0-100 baseado em uptime, SSL, CVEs, blacklist e anomalias
- [x] **SCOR-02**: Score é exibido no dashboard e incluído nos relatórios

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Alertas para Cliente (v2 — modelo operador-centric no v1)

- **ALRT-02**: Alertas por email direto ao cliente (configurável por severidade)
- **ALRT-03**: Alertas via Telegram bot para cliente
- **ALRT-04**: Alertas via WhatsApp Business API para cliente

### Análise Avançada

- **ADVN-01**: Trend analysis com comparação mês a mês de métricas
- **ADVN-02**: Incident timeline (cronologia de eventos correlacionados)
- **ADVN-03**: Custom alert rules (operador define thresholds customizados)
- **ADVN-04**: Automated remediation suggestions por CVE encontrado

### Portal do Cliente

- **PORT-01**: Cliente acessa portal read-only para ver seus relatórios
- **PORT-02**: SaaS multi-tenant com login próprio por cliente

## Out of Scope

| Feature | Reason |
|---------|--------|
| Full penetration testing automation | Henrique já tem stack manual (Burp Suite, ZAP). Automação de pentest é outro produto. |
| Real-time log streaming UI | Complexidade alta (WebSockets, virtual scrolling), pouco valor para workflow check-twice-daily |
| Mobile app | Dashboard responsivo no browser é suficiente para 2 operadores |
| Complex RBAC / permissions | 2 operadores com acesso idêntico. Roles quando equipe crescer |
| Client self-service onboarding | Igor faz onboarding presencial |
| SIEM-grade log correlation | Outro produto. AIOps foca em website monitoring, não SIEM genérico |
| Compliance mapping (SOC2, ISO) | PMEs brasileiras não exigem. Só se enterprise demandar |
| Plugin/extension system | 2 operadores, sem devs terceiros. Hardcode integrações |
| Alertas diretos ao cliente (v1) | Modelo operador-centric: operador filtra falsos positivos e apresenta com propriedade profissional. Cliente nunca vê dado bruto. |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| AUTH-01 | Phase 1 | Complete |
| AUTH-02 | Phase 1 | Complete |
| AUTH-03 | Phase 1 | Complete |
| CLNT-01 | Phase 1 | Complete |
| CLNT-02 | Phase 1 | Complete |
| CLNT-03 | Phase 1 | Complete |
| CLNT-04 | Phase 1 | Complete |
| DASH-01 | Phase 1 | Complete |
| DASH-02 | Phase 1 | Complete |
| DASH-03 | Phase 1 | Complete |
| DASH-04 | Phase 1 | Complete |
| UPTM-01 | Phase 2 | Complete |
| UPTM-02 | Phase 2 | Complete |
| UPTM-03 | Phase 2 | Complete |
| CERT-01 | Phase 2 | Complete |
| CERT-02 | Phase 2 | Complete |
| DOMN-01 | Phase 2 | Complete |
| DOMN-02 | Phase 2 | Complete |
| BLST-01 | Phase 2 | Complete |
| BLST-02 | Phase 2 | Complete |
| ALRT-01 | Phase 2 | Complete |
| LOGS-01 | Phase 3 | Complete |
| LOGS-02 | Phase 3 | Complete |
| LOGS-03 | Phase 3 | Complete |
| LOGS-04 | Phase 3 | Complete |
| LOGS-05 | Phase 3 | Complete |
| LOGS-06 | Phase 3 | Complete |
| LOGS-07 | Phase 3 | Complete |
| LOGS-08 | Phase 3 | Complete |
| LOGS-09 | Phase 3 | Complete |
| LOGS-10 | Phase 3 | Complete |
| VULN-01 | Phase 3 | Complete |
| VULN-02 | Phase 3 | Complete |
| VULN-03 | Phase 3 | Complete |
| TECH-01 | Phase 3 | Complete |
| TECH-02 | Phase 3 | Complete |
| AISM-01 | Phase 3 | Complete |
| AISM-02 | Phase 3 | Complete |
| CFIR-01 | Phase 3 | Complete |
| CFIR-02 | Phase 3 | Complete |
| CFIR-03 | Phase 3 | Complete |
| REPT-01 | Phase 4 | Complete |
| REPT-02 | Phase 4 | Complete |
| REPT-03 | Phase 4 | Complete |
| REPT-04 | Phase 4 | Complete |
| SCOR-01 | Phase 4 | Complete |
| SCOR-02 | Phase 4 | Complete |

**Coverage:**
- v1 requirements: 47 total
- Mapped to phases: 47/47
- Unmapped: 0

---
*Requirements defined: 2026-03-19*
*Last updated: 2026-03-19 after roadmap creation*
