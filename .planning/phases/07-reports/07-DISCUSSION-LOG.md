# Phase 7: Reports - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-27
**Phase:** 07-reports
**Areas discussed:** Logo e capa do PDF, Seção LGPD, Gráfico de tendência do score, Email: fluxo e destinatários

---

## Logo e Capa do PDF

**Q: Como deve aparecer o logo do Cyphron na capa do relatório PDF?**
Options: Logo rhino + texto / Só imagem do rhino / Manter texto "CYPHRON" / Logo + refinamento de layout

**A:** "Tem que ser algo bem formal, se for usar a logo (foto do rhino com Cyphron em baixo). Mas ai você decide."

**Decision captured:** Logo formal — foto rhino + "Cyphron" abaixo. Layout a critério do Claude.

---

## Seção LGPD

**Q: O conteúdo da seção LGPD deve ser:**
Options: Fixo para todos os clientes / Editável pelo operador / Você decide

**A:** Fixo para todos os clientes

**Q: O tom da seção LGPD deve ser:**
Options: Técnico-jurídico / Executivo simplificado / Híbrido

**A:** "Híbrido, executivo + tabela mapeando os artigos. Deve ser de uma forma em que o cliente que não entende de nada de cyber, consiga ler o relatório, ver que eu tenho credibilidade, ver a questão dos cuidados com a LGPD, e ao mesmo tempo entender. Não precisa explicar como se fosse um bebê, mas mantendo o tom formal e lembrando que não devemos utilizar termos muito técnicos."

**Q: A tabela de mapeamento LGPD deve mostrar:**
Options: Artigo → O que Cyphron faz / Feature → Artigo coberto / Você decide

**A:** Você decide

**Decision captured:** Tom híbrido, intro executiva + tabela "Artigo → O que Cyphron faz". Conteúdo fixo. Posição: segunda seção (após Resumo Executivo).

**Q: A seção LGPD aparece em qual posição no relatório?**
Options: No final / Logo após o Resumo Executivo / Você decide

**A:** Logo após o Resumo Executivo

---

## Gráfico de Tendência do Score (RPT-03)

**Q: O gráfico de tendência do score deve mostrar quantos meses de histórico?**
Options: 6 meses / 12 meses / Você decide

**A:** "Não entendi muito bem, o relatório não vai ser semanal/a cada 15 dias? ou mensal sla. Mensal eu penso que é demonstrar pouco serviço."

*(Contexto fornecido: score é calculado diariamente, relatório gerado mensalmente. Gráfico pode mostrar 30 pontos diários.)*

**Q: Tipo de gráfico para a tendência do score:**
Options: Linha com pontos / Barras por mês / Você decide

**A:** Linha com pontos

**Q: Qual deve ser a frequência do relatório gerado automaticamente?**
Options: Mensal / Quinzenal / Semanal

**A:** "To na duvida, mensal ou quinzenal. O único medo do mensal é o cliente não ver taaaaanto serviço, mas não sei também."

*(Contexto fornecido: gráfico mostrará 30 pontos de score diário + alertas em tempo real Fase 8 demonstram atividade. Relatório mensal é entregável formal do ciclo de cobrança.)*

**Q: Com isso em mente, como fechamos a frequência dos relatórios automáticos?**
Options: Mensal — fecha o ciclo de cobrança / Quinzenal — muda RPT-05

**A:** Mensal — fecha o ciclo de cobrança

**Q: O gráfico de tendência dentro do relatório deve mostrar:**
Options: Score diário dos últimos 30 dias / Score semanal dos últimos 3 meses / Score mensal dos últimos 6 meses

**A:** Score diário dos últimos 30 dias

**Decision captured:** Relatório mensal. Gráfico: linha com pontos, score diário últimos 30 dias.

---

## Email: Fluxo e Destinatários (RPT-04, RPT-05, RPT-06)

**Q: Quem recebe o PDF do relatório por email automaticamente?**
(Clarificado: "operador" = Henrique, "cliente" = empresa PME atendida)
Options: Só cliente PME / Você + cliente PME / Só você (por enquanto)

**A:** Você + cliente PME

**Q: Além do envio automático mensal, o botão de geração manual também envia email?**
Options: Sim, com opção de não enviar / Não — manual só gera PDF / Sempre envia ao gerar

**A:** Sim, com opção de não enviar

**Q: O email que acompanha o PDF deve ter qual conteúdo?**
Options: Curto e formal / Detalhado com destaques / Você decide

**A:** Curto e formal

**Decision captured:** Operador (Henrique) sempre recebe + cliente quando email_report_enabled=True. Geração manual com flag "enviar email". Template curto e formal com logo Cyphron.

---

*Generated: 2026-03-27*
