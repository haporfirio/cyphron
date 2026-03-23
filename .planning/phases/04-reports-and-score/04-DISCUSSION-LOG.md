# Phase 4: Reports and Score - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-23
**Phase:** 04-reports-and-score
**Areas discussed:** Conteúdo do relatório, Editor do operador, Cálculo do security score, Visual e branding do PDF

---

## Conteúdo do relatório

| Option | Description | Selected |
|--------|-------------|----------|
| Completo por monitor | Executive summary + Score + seção por monitor + AI Summary + recomendações | ✓ |
| Resumo compacto | Score + snapshot + top alertas + recomendações (2-3 páginas) | |
| Modular por tier | Conteúdo varia por tier do cliente (Starter/Business/Enterprise) | |

**User's choice:** Completo por monitor
**Notes:** 11 seções cobrindo todos os monitors

| Option | Description | Selected |
|--------|-------------|----------|
| Últimos 30 dias | Relatório mensal alinhado com ciclo de cobrança | ✓ |
| Período customizável | Operador escolhe data início e fim | |
| Mensal + semanal | Dois templates: completo mensal + resumo semanal | |

**User's choice:** Últimos 30 dias

| Option | Description | Selected |
|--------|-------------|----------|
| Omitir seção CF | Seção não aparece se cliente não tem CF. Consistente com Phase 3 D-16 | ✓ |
| Mostrar "não configurado" | Nota informando que CF não está integrado | |

**User's choice:** Omitir seção

| Option | Description | Selected |
|--------|-------------|----------|
| Português BR | Clientes PMEs brasileiras, termos técnicos em EN quando necessário | ✓ |
| Bilingual PT-BR/EN | Template PT-BR, seções técnicas em EN | |
| Configurável por cliente | Operador escolhe idioma por cliente | |

**User's choice:** Português BR

---

## Editor do operador

| Option | Description | Selected |
|--------|-------------|----------|
| Campos estruturados | Textareas editáveis pré-preenchidas, checkboxes por seção, sem rich text | ✓ |
| Rich text editor | WYSIWYG completo (TipTap/Slate) | |
| Markdown editor | Markdown com preview lado a lado | |

**User's choice:** Campos estruturados

| Option | Description | Selected |
|--------|-------------|----------|
| Sim, salvar rascunho | Status draft/published, histórico por cliente | ✓ |
| Não, sessão única | Gera/edita/exporta tudo de uma vez | |

**User's choice:** Sim, salvar rascunho

| Option | Description | Selected |
|--------|-------------|----------|
| AI gera rascunho | Claude gera resumo executivo e recomendações via Anthropic SDK | ✓ |
| Operador escreve | Campos vazios, operador escreve manualmente | |
| Template fixo | Texto padrão com variáveis substituídas | |

**User's choice:** AI gera rascunho

| Option | Description | Selected |
|--------|-------------|----------|
| Preview inline | Botão "Pré-visualizar" mostra PDF renderizado na página | ✓ |
| Sem preview | Exporta direto sem visualizar | |

**User's choice:** Preview inline

---

## Cálculo do security score

| Option | Description | Selected |
|--------|-------------|----------|
| Peso por impacto de segurança | CVEs 25%, Logs 25%, Uptime 20%, SSL 15%, Blacklist 15% + penalidades extras | ✓ |
| Pesos iguais | 5 categorias x 20% cada | |
| Você decide | Claude escolhe pesos sensatos | |

**User's choice:** Peso por impacto de segurança

| Option | Description | Selected |
|--------|-------------|----------|
| 4 níveis com cores | Excelente 90-100 verde, Bom 70-89 azul, Atenção 50-69 amarelo, Crítico 0-49 vermelho | ✓ |
| 5 níveis (A-F) | Nota estilo escolar | |
| 3 níveis simples | Seguro/Atenção/Risco | |

**User's choice:** 4 níveis com cores

| Option | Description | Selected |
|--------|-------------|----------|
| Diário + on-demand | Celery 06:30 UTC + ao gerar relatório. Dashboard mostra último score | ✓ |
| Tempo real | Recalcula a cada resultado de monitor | |
| Só na geração | Calculado apenas ao gerar relatório | |

**User's choice:** Diário + on-demand

---

## Visual e branding do PDF

| Option | Description | Selected |
|--------|-------------|----------|
| Tema claro profissional | Branco, texto escuro, acentos #0066FF. Otimizado para impressão | ✓ |
| Tema dark | Igual dashboard #0A1024. Consistente mas imprime mal | |
| Híbrido | Capa dark, páginas internas claras | |

**User's choice:** Tema claro profissional
**Notes:** "O cliente vai imprimir esse PDF ou abrir no celular. Dark mode em PDF fica horrível impresso. Toda consultoria séria (Deloitte, PwC, CrowdStrike) entrega relatório em tema claro. Dashboard pode ser dark porque é ferramenta interna. PDF é a cara do serviço pro cliente — tem que ser limpo e profissional."

| Option | Description | Selected |
|--------|-------------|----------|
| Logo Cyphron + dados do cliente | Capa com logo, nome, período, score. Rodapé com "Gerado por Cyphron" + paginação | ✓ |
| White-label | Operador configura marca própria | |
| Sem branding | PDF genérico | |

**User's choice:** Logo Cyphron + dados do cliente

| Option | Description | Selected |
|--------|-------------|----------|
| Gráficos + tabelas | Sparklines, gauge, barras de severidade + tabelas de dados. Server-side rendering | ✓ |
| Só tabelas e texto | Dados em tabelas formatadas, sem charts | |
| Você decide | Claude escolhe por seção | |

**User's choice:** Gráficos + tabelas

---

## Claude's Discretion

- Biblioteca PDF (WeasyPrint vs ReportLab — validar Docker deps)
- Biblioteca de gráficos server-side
- Schema do model Report
- Template HTML/CSS do PDF
- Prompt engineering para AI prefill
- Fórmula exata do score por subcategoria
- Estrutura das APIs
- Implementação do preview

## Deferred Ideas

None — discussion stayed within phase scope
