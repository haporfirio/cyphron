# Phase 15: UI Polish & MVP Validation — Context

**Gathered:** 2026-04-12
**Status:** Ready for planning
**Depends on:** 14-product-completeness

<domain>
## Phase Boundary

Polimento visual da landing page para atender feedback da equipe [accelerator program] + correção de 2 bugs pendentes. Escopo limitado à landing page — dashboard do cliente e admin NÃO entram.

**Escopo da fase:**
1. Remover botão/link do WhatsApp de toda a landing page (prioridade [accelerator program])
2. Substituir mockup JSX da seção "Veja o Cyphron em ação" por screenshots reais do sistema com tabs interativas
3. Otimização de performance da landing page (animações framer-motion causando lentidão percebida)
4. Bug fix: botão "Novo cliente" faltando em `/admin/clientes`
5. Bug fix: 500 em `/api/reports/` (possível regressão da 14-03)

**Fora do escopo:**
- Formulário de lead capture com integração Trello ([accelerator program] vai providenciar — aguardar)
- Deploy para produção (próximo milestone)
- Polimento visual de dashboard do cliente ou admin
- Novas features ou capabilities

**Deadline:** Reunião [accelerator program] 2026-04-15

</domain>

<decisions>
## Implementation Decisions

### Remoção do WhatsApp
- **D-01:** Remover TODAS as referências ao WhatsApp da landing page: Hero CTA, CTAFinal botão, CTAFinal form submit, e qualquer constante `WHATSAPP_URL`.
- **D-02:** Hero CTA "Solicitar Demonstração" muda de link WhatsApp para `scroll to #contato` (âncora para a seção CTAFinal no final da página).
- **D-03:** CTAFinal: remover botão "Falar pelo WhatsApp" e remover a lógica de abrir WhatsApp no submit do formulário. Formulário continua existindo visualmente como placeholder até [accelerator program] enviar a integração Trello. Submit pode mostrar mensagem de confirmação sem ação externa.

### Seção "Veja o Cyphron em ação" (ProductPreview)
- **D-04:** Substituir o mockup JSX codificado (dashboard fake com dados hardcoded) por **screenshots reais do sistema** em formato de carrossel com tabs.
- **D-05:** Tabs interativas: 4 botões (Overview, Alertas, IA, CVE) no topo da seção. Ao clicar, troca a imagem exibida com efeito de transição suave. Objetivo: mostrar ao potencial cliente como ele será atendido dentro do sistema.
- **D-06:** Telas a exibir (4 screenshots):
  1. **Dashboard Overview** — Score de segurança, indicadores, gráfico de tendência
  2. **Alertas** — Lista de alertas com severidade e filtros
  3. **Resumos AI** — Aba de resumos da IA em português (diferencial competitivo)
  4. **Vulnerabilidades (CVE)** — CVEs agrupados por tecnologia
- **D-07:** Screenshots devem ser imagens estáticas (PNG/WebP) colocadas em `public/` ou similar. Dados nas screenshots devem ser realistas mas não conter informações sensíveis de clientes reais.

### Formato visual das imagens
- **D-08:** Claude's discretion: decidir se usa browser frame (3 dots + barra URL) ou imagem pura, baseado no que ficar melhor no layout final.

### Performance da landing page
- **D-09:** Auditar e otimizar animações framer-motion que causam lentidão percebida. Priorizar performance sobre efeitos visuais — reduzir animações desnecessárias, lazy load de componentes pesados, otimizar re-renders.

### Bug fixes (final da fase)
- **D-10:** Adicionar botão "Novo cliente" na página `/admin/clientes` (gap encontrado durante smoke test da 14-04).
- **D-11:** Investigar e corrigir 500 em `/api/reports/` (visto durante smoke test da 14-04, possível regressão da 14-03).

### Claude's Discretion
- Escolha de formato das imagens (browser frame vs puro) — D-08
- Implementação do efeito de transição entre tabs (fade, slide, etc.)
- Estratégia específica de otimização de performance (quais animações reduzir, lazy loading approach)
- Layout responsivo da seção de tabs em mobile (stack vertical, swipe, etc.)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Landing page (código existente)
- `frontend/src/pages/LandingPage.tsx` — Composição da landing page (13 componentes)
- `frontend/src/components/landing/ProductPreview.tsx` — Seção "Veja o Cyphron em ação" (SERÁ REESCRITA — mockup JSX → screenshots com tabs)
- `frontend/src/components/landing/CTAFinal.tsx` — Seção CTA final com formulário + WhatsApp (WhatsApp SERÁ REMOVIDO)
- `frontend/src/components/landing/Hero.tsx` — Hero com CTA "Solicitar Demonstração" (link WhatsApp → scroll to #contato)

### Dashboard do cliente (fonte dos screenshots)
- `frontend/src/pages/dashboard/Overview.tsx` — Tela de overview (screenshot 1)
- `frontend/src/pages/dashboard/AlertsPage.tsx` — Tela de alertas (screenshot 2)
- `frontend/src/pages/dashboard/AISummariesPage.tsx` — Tela de resumos AI (screenshot 3)
- `frontend/src/pages/dashboard/Vulnerabilities.tsx` — Tela de CVEs (screenshot 4)

### Bug fixes
- `frontend/src/pages/admin/AdminClients.tsx` — Página admin clientes (falta botão "Novo cliente")
- Backend `/api/reports/` — Endpoint com 500 (investigar)

### Projeto
- `.planning/PROJECT.md` — Stack, paleta Orbit Navy + Electric Blue
- `.planning/codebase/CONVENTIONS.md` — Padrões de código frontend

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `framer-motion` já instalado e usado em todos os componentes landing — mas é a possível causa de lentidão
- Componentes shadcn/ui disponíveis: `tabs.tsx`, `card.tsx`, `button.tsx` — podem ser usados na seção de tabs
- `AnimatedLandingLayout.tsx` — wrapper de animação da landing

### Established Patterns
- Landing page usa Tailwind CSS com classes inline (não CSS modules)
- Animações via `motion.div` com `whileInView` e `viewport: { once: true }`
- Paleta: backgrounds `#0D1117`, `#030712`, texto `#F8FAFC`, accent `#00C853`, muted `#94A3B8`
- Ícones via `lucide-react`

### Integration Points
- `LandingPage.tsx` compõe todos os componentes — ponto de entrada
- `ProductPreview` é um componente standalone que será completamente reescrito
- `CTAFinal` precisa de edição cirúrgica (remover WhatsApp, manter formulário)
- `Hero` precisa de edição mínima (trocar href WhatsApp por scroll to #contato)

</code_context>

<specifics>
## Specific Ideas

- **Feedback direto da [accelerator program]:** "Remover botão do WhatsApp" (prioridade) + "Adicionar mais imagens do sistema" na seção "Veja o Cyphron em ação"
- **Visão do usuário para as tabs:** "Uma tela com os botões Overview, Alertas, AI, CVE e quando o cliente clicar, faz um efeito trocando de tela" — objetivo é mostrar como o cliente será atendido dentro do sistema
- **Performance:** Usuário relata lentidão percebida na landing page ("de vez em quando sinto que ele está travado")
- **Formulário de contato:** [accelerator program] vai providenciar formulário com integração Trello — NÃO implementar agora, manter placeholder visual

</specifics>

<deferred>
## Deferred Ideas

- Formulário de lead capture com integração Trello — aguardando [accelerator program] providenciar
- Deploy para produção — próximo milestone dedicado
- Polimento visual do dashboard do cliente e admin — fora do escopo desta fase

</deferred>

---

*Phase: 15-ui-polish-mvp-validation*
*Context gathered: 2026-04-12*
