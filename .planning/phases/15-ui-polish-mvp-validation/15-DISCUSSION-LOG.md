# Phase 15: UI Polish & MVP Validation — Discussion Log

**Date:** 2026-04-12
**Participants:** Henrique (user), Claude (builder)

## Pre-Discussion Context

- [accelerator program] já viu landing page, dashboard cliente e admin
- Duas orientações diretas da [accelerator program]: (1) remover WhatsApp, (2) mais imagens do sistema
- Deadline: reunião [accelerator program] 2026-04-15
- Formulário de lead capture será providenciado pela [accelerator program] (com Trello)

## Gray Areas Discussed

### 1. Conteúdo das imagens

**Q: Quais telas do sistema devem aparecer na seção "Veja o Cyphron em ação"?**
- Options: Dashboard Overview, Alertas, Resumos AI, Vulnerabilidades (CVE)
- **Answer:** Todas as 4 telas selecionadas

**Q: O mockup JSX atual deve ser substituído pelas imagens reais?**
- Options: Substituir tudo (recomendado), Manter mockup + adicionar
- **Answer:** Substituir tudo

**Q: Quantas imagens devem aparecer na seção?**
- Options: 3-4 (recomendado), 2, 5-6
- **Answer:** 3-4 imagens

### 2. Formato visual

**User input (free text):** Sugeriu tabs interativas (Overview, Alertas, AI, CVE) com efeito de transição ao clicar. "A ideia é mostrar pro cliente como ele vai ser atendido." Também mencionou preocupação com performance — "de vez em quando sinto que ele está travado".

**Q: As imagens devem ter moldura de browser?**
- Options: Browser frame (recomendado), Sem moldura, Você decide
- **Answer:** Você decide (Claude's discretion)

### 3. CTA após WhatsApp

**Q: O que fazer com o botão 'Solicitar Demonstração' no Hero?**
- Options: Scroll para #contato (recomendado), Remover por enquanto, Manter sem link
- **Answer:** Scroll para #contato

**Q: O que fazer com a seção CTAFinal?**
- Options: Manter formulário sem WhatsApp (recomendado), Remover seção inteira, Só texto + email
- **Answer:** Manter formulário sem WhatsApp

## Additional Items

- Mensagem para [accelerator program] sobre formulário de lead capture foi redigida
- 2 bug fixes (botão "Novo cliente" + 500 em /api/reports/) incluídos no final da fase
- Performance da landing page adicionada ao escopo após feedback do usuário
