# Cyphron — Visão e Conceito

> Documento fundacional. Define o quê, pra quem, e por quê. Toda decisão técnica deve ser coerente com este documento.
> Última atualização: 2026-03-25

---

## O problema

Empresas brasileiras têm sites e aplicações web expostos na internet sem nenhum monitoramento de segurança contínuo. Não sabem quando o site cai, quando o certificado SSL vai expirar, se o IP está em blacklist, ou se estão sendo atacados. Quando descobrem, já é tarde.

E o risco não é só técnico — é jurídico. Desde 2020, a **LGPD (Lei 13.709/2018)** obriga toda empresa que trata dados pessoais a adotar medidas técnicas e administrativas de segurança. As sanções são reais:

- **Multa de até 2% do faturamento**, limitada a R$ 50 milhões por infração (Art. 52)
- **Bloqueio ou eliminação dos dados pessoais** relacionados à infração
- **Publicização da infração** — a ANPD pode obrigar a empresa a divulgar publicamente que sofreu um vazamento
- **Responsabilidade solidária** — se um prestador de serviço (processador) causar o vazamento, a empresa contratante também responde (Art. 42)

A ANPD (Autoridade Nacional de Proteção de Dados) já está ativa e aplicando sanções. Empresas que não conseguem demonstrar que tomam medidas preventivas de segurança ficam expostas — não só a ataques, mas a processos e multas.

O problema é que a maioria das PMEs brasileiras:
- Não tem equipe de segurança
- Não monitora nada ativamente
- Não tem como provar que adota "medidas técnicas adequadas" (exigência da LGPD)
- Só descobre vulnerabilidades depois de um incidente — quando a multa já está batendo na porta

Ferramentas dedicadas existem (UptimeRobot, Qualys, Sucuri, Datadog), mas:
- São fragmentadas (uma pra cada coisa)
- São em inglês
- São caras quando somadas
- Geram dados técnicos que o cliente não entende
- Não entregam documentação pronta para demonstrar conformidade com a LGPD

## O diferencial

Existem ferramentas no mercado que fazem individualmente cada uma das funções que o Cyphron oferece — e algumas fazem melhor em escopo isolado. O valor do Cyphron **não está em competir ferramenta por ferramenta**, mas em três coisas que nenhuma ferramenta isolada entrega:

1. **Solução integrada** — uptime, SSL, domínio, blacklist, CVE, logs e Cloudflare num único painel, com score unificado. O cliente não precisa de 5 ferramentas separadas.
2. **Narrativa LGPD** — o relatório mensal não é só um dashboard técnico. É um documento que demonstra diligência e medidas técnicas de segurança, exigido pela lei.
3. **Especialista por trás** — não é um software self-service. É um serviço operado por um profissional de cibersegurança que interpreta os dados, prioriza os riscos e comunica em linguagem clara.

A profundidade técnica de cada monitor evolui com o tempo. O valor imediato está no conjunto + conformidade + operação humana.

## A solução

Cyphron é um **serviço de monitoramento contínuo de segurança web**, operado por um especialista (Henrique), que entrega para o cliente:

1. **Vigilância 24/7** — monitoramento automatizado de uptime, SSL, domínio, blacklist, vulnerabilidades (CVE), logs de acesso e eventos Cloudflare
2. **Alertas com recomendação** — quando algo crítico acontece, o cliente é notificado com explicação clara e orientação sobre o que fazer (sem jargão técnico)
3. **Relatório mensal em PDF** — documento profissional consolidando a saúde do site, vulnerabilidades encontradas, incidentes do período, e score de segurança. Serve como **evidência documental de medidas técnicas de segurança**, exigência da LGPD (Art. 46 e 50)
4. **Tranquilidade jurídica e técnica** — o cliente sabe que um especialista está vigiando, e tem documentação para demonstrar diligência em caso de incidente ou fiscalização da ANPD

## Para quem

### Fase 1 — Clientes diretos (agora)
Empresas brasileiras (PMEs) que têm site/aplicação web e não têm equipe de segurança interna. Especialmente:
- Empresas com presença digital relevante (e-commerce, portais, SaaS) que coletam dados de usuários
- Empresas que precisam demonstrar conformidade com a LGPD mas não sabem como
- Empresas que já sofreram incidentes ou fiscalização e querem prevenção
- Empresas que terceirizam desenvolvimento e não têm visibilidade sobre a segurança do que foi entregue

### Fase 2 — Plataforma para consultores (futuro, após validação)
Consultores de TI e agências digitais que querem oferecer monitoramento de segurança como serviço para seus próprios clientes, usando o Cyphron como infraestrutura.

### Fase 3 — Mercado internacional (futuro distante)
Expansão para mercado americano com precificação em dólar.

## O que o cliente recebe

| Entregável | Frequência | Descrição |
|-----------|-----------|-----------|
| Monitoramento contínuo | 24/7 (automático) | Uptime, SSL, domínio, blacklist, CVE, logs, Cloudflare |
| Alertas críticos | Quando necessário | Notificação + explicação em linguagem clara + recomendação de ação |
| Relatório PDF | Mensal | Score de segurança, incidentes, vulnerabilidades, status geral — funciona como evidência de conformidade LGPD |
| Reunião de acompanhamento | Mensal (opcional, por tier) | Apresentação do relatório com explicação e priorização |

## O que o Cyphron NÃO é

- **Não é self-service.** O cliente não acessa um painel. Ele recebe relatórios e alertas do operador.
- **Não é remediação.** Cyphron detecta e recomenda. Não corrige problemas no ambiente do cliente. Responsabilidade de execução é do cliente ou da equipe de TI dele.
- **Não é pentest.** É monitoramento contínuo, não teste de invasão pontual. (Pentest pode ser vendido como serviço separado.)
- **Não é SOC.** Não tem resposta a incidentes em tempo real com analista dedicado.
- **Não é SaaS público (Fase 1).** O painel é restrito ao operador. O cliente não tem login.

## Modelo de receita

### Fase 1 — Serviço direto

| Item | Valor |
|------|-------|
| Implementação (setup único) | R$ 3.000 – 4.500 |
| Monitoramento mensal | R$ 600/mês |

O setup cobre: onboarding do cliente, configuração de domínios e endpoints, primeiro scan de vulnerabilidades, configuração de alertas, primeiro relatório.

**Projeção com clientes diretos:**

| Clientes | MRR | Observação |
|----------|-----|------------|
| 5 | R$ 3.000 | Validação inicial |
| 10 | R$ 6.000 | Operação estável |
| 20 | R$ 12.000 | Teto solo confortável |

### Fase 2 — Plataforma (após validação)

Consultores pagam por cliente monitorado. Preço e modelo a definir com base na experiência da Fase 1.

## Como funciona (operação)

```
Cliente contrata
    │
    ▼
Operador configura domínios, endpoints, integrações no Cyphron
    │
    ▼
Cyphron monitora 24/7 automaticamente
    │
    ├── Tudo normal → dados acumulam para relatório mensal
    │
    ├── Alerta crítico → operador analisa → notifica cliente com recomendação
    │
    └── Fim do mês → relatório PDF gerado → operador revisa → envia ao cliente
```

**Trabalho manual do operador por cliente:** ~1-2 horas/mês (análise de alertas + revisão de relatório)

## LGPD como diferencial competitivo

A LGPD não é só um risco para os clientes — é o principal argumento de venda do Cyphron.

### O que a LGPD exige (e o Cyphron entrega)

| Exigência LGPD | Artigo | O que o Cyphron faz |
|----------------|--------|---------------------|
| Adotar medidas técnicas de segurança | Art. 46 | Monitoramento contínuo de vulnerabilidades, SSL, blacklist, ataques |
| Comunicar incidentes de segurança à ANPD | Art. 48 | Detecção em tempo real + histórico documentado de incidentes |
| Manter registro das operações de tratamento | Art. 37 | Relatório mensal com log completo de eventos de segurança |
| Implementar programa de governança em privacidade | Art. 50 | Score de segurança + relatórios periódicos demonstram processo contínuo |
| Demonstrar medidas eficazes de proteção | Art. 6, X | Histórico de monitoramento + relatórios servem como evidência documental |

### O pitch para o cliente

> "Se a ANPD bater na sua porta amanhã perguntando que medidas técnicas de segurança você adota, o que você mostra? O Cyphron te dá essa resposta: um relatório mensal documentando monitoramento contínuo, vulnerabilidades identificadas e ações recomendadas. Isso é a diferença entre uma multa de até R$ 50 milhões e uma demonstração de diligência."

### O que o Cyphron NÃO garante sobre LGPD

- Cyphron **não é consultoria jurídica** e não substitui um DPO (Data Protection Officer)
- Cyphron **não garante conformidade total** com a LGPD — cobre a parte de segurança técnica (Art. 46), não mapeamento de dados, consentimento, ou políticas de privacidade
- O relatório é **evidência de medida técnica**, não um certificado de conformidade

Essa delimitação é importante: vender mais do que se entrega gera responsabilidade legal.

## Arquitetura de superfícies

O Cyphron tem duas superfícies completamente separadas, sem nenhuma conexão entre elas:

### 1. Site institucional (público)

Site comercial para captura de clientes. Não tem conexão com a plataforma operacional.

- **Objetivo:** presença online, SEO, Google Ads, conversão
- **Conteúdo:** o problema (riscos + LGPD), a solução, benefícios, tipos de serviço, depoimentos
- **Conversão:** botão "Agende uma call" (Calendly ou similar), formulário de contato
- **Hospedagem:** qualquer lugar (Vercel, Netlify, etc.) — é um site estático/simples
- **Dados sensíveis:** zero. Não tem login, não tem painel, não tem dados de clientes
- **Stack:** pode ser qualquer coisa — até um WordPress, Framer, ou landing page builder

### 2. Plataforma operacional (restrita)

O Cyphron em si. Dashboard, monitores, alertas, relatórios. Acesso zero-trust.

- **Acesso:** apenas via Cloudflare Tunnel + Cloudflare Access (sem portas expostas na internet)
- **Quem acessa:** apenas o operador (Henrique). Nenhum cliente tem login
- **Entregáveis ao cliente:** enviados por canais seguros (email, Microsoft Teams, Google Meet)
- **Dados isolados:** cada cliente isolado no banco de dados
- **Conformidade própria:** a operação do Cyphron deve seguir a LGPD no tratamento dos dados dos clientes

### Por que separar?

- O site institucional pode ser público, indexado, otimizado para SEO — sem risco nenhum
- A plataforma operacional fica invisível na internet — sem superfície de ataque
- Se o site institucional for comprometido, nenhum dado de cliente é afetado
- São codebases, deploys e infraestruturas independentes

## Hardening de segurança

O código atual foi desenvolvido em modo de prototipação rápida ("vibecoding"). Antes de operar com dados reais de clientes, é necessária uma fase dedicada de hardening. Isso inclui:

- **Auditoria de inputs:** validação Pydantic rigorosa em todos os endpoints
- **Autenticação:** revisão do fluxo JWT, expiração de tokens, refresh seguro
- **Headers HTTP:** CSP, HSTS, X-Frame-Options, X-Content-Type-Options
- **Rate limiting:** em endpoints de autenticação e APIs expostas
- **Secrets:** verificar que nenhuma chave está hardcoded, tudo via variáveis de ambiente
- **Isolamento de dados:** garantir que queries nunca cruzam dados entre clientes
- **Criptografia:** HTTPS em trânsito (já via Cloudflare), avaliar criptografia at-rest para dados sensíveis
- **Retenção de dados:** política clara de purge (logs 90 dias, dados de monitoramento conforme necessidade)
- **Logs de auditoria:** registrar acessos e ações sensíveis do operador

Esta fase é **obrigatória no próximo milestone**, antes de qualquer operação com clientes reais.

## Parcerias e independência

- Cyphron é um negócio independente de Henrique
- Parcerias ([ex-partner], outros) são canais complementares, não a base do negócio
- Nenhuma parceria deve controlar a relação com o cliente, a receita, ou a direção do produto
- O produto deve funcionar e gerar receita com ou sem qualquer parceiro

## Decisões em aberto

| Decisão | Status | Quando decidir |
|---------|--------|---------------|
| Tiers de preço (básico/business/enterprise) | A definir | Após 3-5 clientes ativos |
| Reunião mensal inclusa ou paga à parte | A definir | Após feedback do primeiro cliente |
| Canal de notificação do cliente (email, Telegram, WhatsApp) | A definir | Fase 1 — testar com primeiro cliente |
| Portal read-only para cliente (Fase 2) | A definir | Após validar Fase 1 |
| White-label para consultores (Fase 2) | A definir | Após validar Fase 1 |
| Expansão para mercado americano (Fase 3) | A definir | Após estabilizar receita Brasil |
| Migração para Supabase | Decidido | Próximo milestone |

---

*Este documento substitui a visão original do PROJECT.md (ferramenta interna Henrique + [ex-partner]) e reflete a direção atual do projeto a partir de 2026-03-25.*
