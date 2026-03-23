# AIOps — Monitoramento Contínuo com IA

## What This Is

Ferramenta interna de monitoramento contínuo de segurança para clientes da parceria Henrique (cybersecurity) + Igor (IA + web dev). O AIOps monitora sites e aplicações web dos clientes 24/7, detecta anomalias, escaneia vulnerabilidades e gera relatórios — transformando serviços de segurança pontuais em receita recorrente mensal (MRR).

## Core Value

Operadores (Henrique e Igor) conseguem monitorar múltiplos clientes em um único dashboard e gerar relatórios profissionais que justificam a cobrança mensal.

## Requirements

### Validated

- [x] Autenticação para operadores (Henrique + Igor) — Validated in Phase 01: Foundation
- [x] Dashboard interno multi-cliente para operadores (Henrique + Igor) — Validated in Phase 01: Foundation
- [x] Gerenciamento de clientes (adicionar/remover sites monitorados) — Validated in Phase 01: Foundation
- [x] Alertas automáticos via email e dashboard — Validated in Phase 01: Foundation (dashboard alerts; email pending Phase 02)

### Active

- [x] Monitoramento contínuo de logs de acesso e detecção de anomalias (picos de requisição, geolocalizações suspeitas, user-agents maliciosos) — Validated in Phase 03: Deep Monitoring
- [x] Scan periódico automatizado de vulnerabilidades conhecidas (CVEs) — Validated in Phase 03: Deep Monitoring
- [x] Monitoramento de certificados SSL e expiração de domínios — Validated in Phase 02: Simple Monitors
- [x] Verificação contínua de blacklists e reputação de IP — Validated in Phase 02: Simple Monitors
- [x] Geração semi-automática de relatórios (dashboard gera dados, operador monta relatório final em PDF) — Validated in Phase 04: Reports and Score
- [ ] Suporte para 1-5 clientes simultâneos no MVP

### Out of Scope

- SaaS multi-tenant (cliente com login próprio) — v2, após validar como ferramenta interna
- Site portfólio/vitrine — Igor faz vendas presenciais por enquanto
- Alertas via WhatsApp/Telegram — complexidade de integração, email + dashboard suficiente no MVP
- Relatórios 100% automatizados — semi-auto no MVP, operador cuida do formato final
- App mobile — web dashboard é suficiente
- Chatbot IA para clientes — responsabilidade separada do Igor, não entra neste repositório

## Context

- Parceria entre dois profissionais: Henrique Almeida Porfirio (cybersecurity) e Igor (IA + web dev)
- Segmento: serviços digitais para PMEs a grande porte no Brasil
- Modelo de negócio: 3 tiers (Starter, Business, Enterprise) com AIOps como add-on ou incluso
- AIOps é a principal fonte de receita recorrente (MRR) — meta: R$ 500/mês por cliente
- Igor faz prospecção presencial com propostas em mãos
- Stack de pentest já definida: Burp Suite, Wireshark, Kali Linux, OWASP ZAP, ffuf, dirb, hydra
- Proteção via Cloudflare (WAF, DDoS, DNS, SSL/TLS, bot management)
- Várias decisões de negócio pendentes (nome da marca, divisão de receita, formato legal, precificação)

## Constraints

- **Stack backend**: Python + Celery (já decidido para tasks assíncronas e monitoramento)
- **Frontend**: A definir — pesquisa vai recomendar
- **Hosting**: Em decisão entre Vercel, AWS ou similar
- **Escala MVP**: 1-5 clientes (não precisa otimizar para centenas)
- **Operadores**: 2 usuários (Henrique + Igor) — não precisa de sistema de roles complexo
- **Budget**: Startup bootstrapped, manter custos operacionais baixos

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Ferramenta interna (não SaaS) | Validar conceito com poucos clientes antes de investir em multi-tenancy | — Pending |
| Todos os 4 monitoramentos no MVP | Cliente precisa perceber valor completo para justificar MRR | — Pending |
| Relatórios semi-automáticos | Balanceia automação com qualidade — operador faz curadoria final | — Pending |
| Email + Dashboard para alertas | Simplicidade no MVP, canais adicionais (Telegram/WhatsApp) no v2 | — Pending |
| Sem site portfólio | Igor faz vendas presenciais, investir tempo no produto não em marketing | — Pending |

---
*Last updated: 2026-03-23 after Phase 04 completion*
