# Phase 12: Admin Panel & Billing - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-09
**Phase:** 12-admin-panel-billing
**Areas discussed:** Painel Admin, Planos e Tiers, Integração Stripe, Feature Gating

---

## Painel Admin

| Option | Description | Selected |
|--------|-------------|----------|
| Seção no dashboard operador | Adicionar aba "Admin" na sidebar existente do operador | |
| App separada /admin | Painel admin em rotas próprias /admin/* com layout dedicado | ✓ |
| Página única de métricas | Uma única página com todas as métricas em cards/widgets | |

**User's choice:** App separada /admin — segurança máxima, zero interferência na landing page
**Notes:** Usuário priorizou segurança sobre conveniência. Questionou se /admin na URL é falha de segurança — explicado que Cloudflare Access protege a nível de rede.

### Métricas (multiSelect)

| Option | Description | Selected |
|--------|-------------|----------|
| Negócio (MRR, clientes, planos) | ADMIN-01 | ✓ |
| Saúde do sistema | ADMIN-04 | ✓ |
| Overview de clientes | ADMIN-03 | ✓ |
| Gestão de planos | ADMIN-02 | ✓ |

**User's choice:** Todas as 4 seções

### Atualização

| Option | Description | Selected |
|--------|-------------|----------|
| Refresh manual | Dados carregam no page load + botão refresh | ✓ |
| Auto-refresh periódico | Dados atualizam a cada 30-60s via polling | |

**User's choice:** Refresh manual

### Organização de domínio

| Option | Description | Selected |
|--------|-------------|----------|
| Subdomínios separados | cyphron.com.br, app.cyphron.com.br, admin.cyphron.com.br | |
| Mesmo domínio com paths | cyphron.com.br/, /login, /admin | ✓ (Claude's Discretion) |
| Landing separada + app junto | Landing estática separada + app com tudo junto | |

**User's choice:** Delegou ao Claude — mesmo domínio com paths recomendado por simplicidade de deploy e separação visual já garantida pelo modelo invite-only.

---

## Planos e Tiers

| Option | Description | Selected |
|--------|-------------|----------|
| 2 planos (Básico + Pro) | Simples, fácil de vender | |
| 3 planos (Starter + Business + Enterprise) | Escala clássica SaaS | |
| Claude decide a estrutura | Modelo flexível no banco | ✓ |

**User's choice:** Claude decide — modelo flexível que suporte N planos
**Notes:** Usuário revelou que não havia pensado em tiers. Modelo atual é pacote único (R$4.500 setup + R$600/mês). [accelerator program] vai ajudar a definir pricing. Decisão: 1 plano completo agora, estrutura flexível para tiers futuros.

### Limites do plano

**User's choice:** Não havia pensado em limites diferenciados. Plano único = acesso completo. Estrutura no banco suporta limites configuráveis (domínios, endpoints, frequência, features) para quando tiver múltiplos tiers.

---

## Integração Stripe

| Option | Description | Selected |
|--------|-------------|----------|
| Após ativação da conta | Cliente ativa → vê dashboard → Stripe Checkout | ✓ |
| Antes de acessar dashboard | Stripe Checkout antes de ver dados | |
| Operador cobra manualmente | Link de pagamento por fora | |

**User's choice:** Integrado após ativação
**Notes:** Usuário pediu comparação entre opção 1 e 3. Após análise de prós/contras, escolheu integrado. Wow moment (ver dados antes de pagar) foi fator decisivo.

### Conta Stripe

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, já tenho | Conta ativa | |
| Não, preciso criar | Sem conta Stripe | ✓ |
| Em processo | Começou mas não finalizou | |

**User's choice:** Não tem conta Stripe ainda. Também não tem CNPJ/MEI. [accelerator program] vai orientar. Desenvolvimento usa modo teste.

### Métodos de pagamento

| Option | Description | Selected |
|--------|-------------|----------|
| Cartão de crédito | Visa, Master, recorrente automático | ✓ (adicionado por recomendação) |
| PIX | Essencial para PMEs brasileiras | ✓ |
| Boleto bancário | Prazo mais longo | |

**User's choice:** PIX como prioridade + cartão por recomendação (zero trabalho extra no Stripe Checkout)

---

## Feature Gating

| Option | Description | Selected |
|--------|-------------|----------|
| Bloqueia acesso ao dashboard | Página "assinatura inativa" + Stripe Customer Portal | ✓ |
| Modo somente leitura | Vê dashboard mas sem downloads/novos resumos | |
| Operador resolve manualmente | Alerta de inadimplência, decisão manual | |

**User's choice:** Bloqueia acesso ao dashboard

### Grace Period

| Option | Description | Selected |
|--------|-------------|----------|
| 7 dias | 1 semana, Stripe envia lembretes | ✓ |
| 3 dias | Mais urgente | |
| 14 dias | Mais tolerante | |

**User's choice:** 7 dias

### Visão do plano pelo cliente

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, nas configurações | Seção "Meu Plano" + Stripe Customer Portal | ✓ |
| Não, operador informa | Sem detalhes no sistema | |

**User's choice:** Sim, na página de configurações

---

## Claude's Discretion

- Layout visual das páginas admin
- Schema das tabelas Plan e Subscription
- Todos os endpoints admin e billing
- Stripe Customer Portal config
- Lógica de cálculo de MRR
- Página de bloqueio por inadimplência
- Enforcement de feature limits

## Deferred Ideas

- Criação de CNPJ/MEI ([accelerator program] orienta)
- Verificação PIX Automático (depende conta Stripe Brasil)
- Múltiplos tiers (banco suporta, [accelerator program] define)
- Preços na landing page
- Self-service troca de plano
