# Phase 11: Signup & Onboarding - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-08
**Phase:** 11-signup-onboarding
**Areas discussed:** Fluxo de convite, Landing page, Wizard de onboarding, Validação de domínio

---

## Fluxo de Convite

| Option | Description | Selected |
|--------|-------------|----------|
| Link com token (Recomendado) | Operador clica "Convidar cliente", envia email com link único (48h expiry). Cliente define senha e acessa. | ✓ |
| Credenciais manuais | Operador cria usuário com senha temporária. Simples mas pouco profissional. | |
| Cadastro com código de acesso | Signup público com código de convite. Meio-termo. | |

**User's choice:** Link com token
**Notes:** Nenhuma nota adicional.

| Option | Description | Selected |
|--------|-------------|----------|
| Tudo pré-configurado (Recomendado) | Operador configura domínio/endpoints/monitors antes de convidar. Cliente vê dados reais no primeiro acesso. | ✓ |
| Só empresa + email | Cliente precisa configurar via wizard após login. | |
| Operador escolhe | Flexível mas complexo. | |

**User's choice:** Tudo pré-configurado
**Notes:** Experiência "wow" no primeiro acesso.

---

## Landing Page

| Option | Description | Selected |
|--------|-------------|----------|
| Vitrine institucional (Recomendado) | Página pública que explica o produto, CTA "Solicitar demonstração". Sem signup. | ✓ |
| Vitrine + signup controlado | Landing + botão criar conta com aprovação pendente. | |
| Sem landing pública | Só tela de login. Landing depois. | |

**User's choice:** Vitrine institucional

| Option | Description | Selected |
|--------|-------------|----------|
| Limpar e adaptar (Recomendado) | Manter estrutura, remover elementos AI Studio. | |
| Reescrever do zero | Descartar landing atual, construir nova. | ✓ |
| Vc decide | Claude escolhe abordagem. | |

**User's choice:** Reescrever do zero
**Notes:** Elementos do AI Studio (14 dias grátis, signup, preços) não fazem parte do planejamento.

---

## Wizard de Onboarding

| Option | Description | Selected |
|--------|-------------|----------|
| Ativação simples (Recomendado) | Define senha e cai no dashboard. Sem wizard. | |
| Tour guiado rápido | Após definir senha, 3-4 telas mostrando highlights. | |
| Wizard de configuração | Cliente ajusta preferências via wizard. | |

**User's choice:** Mistura do 1 e 2 (Ativação simples + Tour guiado)
**Notes:** Define senha + tour rápido mostrando score/alertas/AI/configurações + cai no dashboard.

---

## Validação de Domínio

| Option | Description | Selected |
|--------|-------------|----------|
| Validação de alcançabilidade (Recomendado) | HTTP check + DNS resolve quando operador adiciona domínio. | ✓ |
| DNS TXT completo | Operador gera registro TXT, cliente adiciona no DNS. Prova ownership. | |
| Confiar no operador | Sem validação automática. | |

**User's choice:** Validação de alcançabilidade (inclinação do usuário + decisão Claude)
**Notes:** DNS TXT deferido para self-service futuro.

## Claude's Discretion

- Design visual da landing page
- Template do email de convite
- Implementação do tour guiado (biblioteca)
- Schema do endpoint de convite
- Tabela de invitations
- Remoção da página /signup

## Deferred Ideas

- Self-service signup (futuro)
- DNS TXT verification (futuro, ONBRD-05)
- Seleção de plano (Phase 12)
- Preços na landing (Phase 12)
