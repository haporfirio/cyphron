# Briefing de Redesign — CYPHRON

## Sobre o Projeto

O **Cyphron** é uma plataforma SaaS de cibersegurança voltada para monitoramento contínuo de domínios e infraestrutura digital de empresas brasileiras. O produto é oferecido por meio de parceiros de TI (modelo white-label/parceria).

**Tagline atual:** "AIOPS CYBERSECURITY"

**Público-alvo:**
- Parceiros de TI que revendem o serviço para seus clientes
- Empresas brasileiras de médio porte que precisam de monitoramento de segurança
- Decisores técnicos (CTOs, gerentes de TI)

**Tom da marca:** Profissional, moderno, confiável, tecnológico, mas acessível

---

## Stack Tecnológica

- **Frontend:** React 19 + TypeScript + Vite + TailwindCSS v4
- **UI Components:** ShadcN UI (baseado em Radix UI)
- **Ícones:** Lucide React
- **Gráficos:** Recharts
- **Backend:** FastAPI (Python)
- **PDF Reports:** Templates HTML/Jinja2 convertidos via Playwright
- **Fontes atuais:** Fira Sans (títulos), Inter (corpo), Fira Code (monospace)

---

## Identidade Visual Atual

### Paleta de Cores
| Nome | Hex | Uso |
|------|-----|-----|
| Orbit Navy | `#0A1024` | Background principal, textos |
| Electric Blue | `#0066FF` | Destaques, CTAs, branding |
| Card BG | `#0c1228` | Fundo de cards no dashboard |
| Surface BG | `#090d1f` | Fundo de superfícies |
| Hover BG | `#111830` | Estados hover |
| Primary Text | `#eaf0f7` | Texto principal |
| Secondary Text | `#8fa3b8` | Texto secundário |
| Muted Text | `#6a8099` | Texto terciário |
| Accent Blue | `#4d70ff` | Botões, links, focus |
| Success | `#1dc87a` / `#22c55e` | Status OK |
| Warning | `#f5a31a` / `#f59e0b` | Status Atenção |
| Critical | `#f03c3c` / `#ef4444` | Status Crítico |
| Border | `#1a2540` | Bordas de elementos |

### Logo Atuals
- Ícone: A definir.. Gosto da ideia de algum animal que se relacione a segurança
- Texto: "CYPHRON" com subtítulo "AIOPS CYBERSECURITY"
- Variantes: horizontal (navbar), vertical (login), ícone solo (favicon)
- O nome "Cyphron" vem de "Cypher" (cifra/criptografia) + sufixo tech

### Tema
- Dark mode forçado (todo o app é dark)
- Bordas sutis com baixa opacidade
- Cantos arredondados (radius base: 10px)
- Espaçamento generoso, layout limpo

---

## Páginas do Sistema (Frontend)

### 1. Login (`/login`)
- Formulário centralizado com logo vertical
- Campos: email + senha
- Link "Esqueceu a senha?"
- Fundo escuro com card centralizado

### 2. Dashboard (`/`)
- Cards por cliente mostrando saúde geral
- Sparklines de uptime (últimos 30 dias)
- Alertas recentes por cliente
- Badge com contagem de alertas não lidos
- Auto-refresh a cada 60s

### 3. Clientes (`/clientes`)
- Lista de clientes com CRUD
- Wizard de onboarding (passo a passo)
- Configurações por cliente: domínios, endpoints, API keys, tokens Cloudflare

### 4. Alertas (`/alertas`)
- Tabs por cliente
- Filtros: severidade (critical/high/medium/low/info), tipo, lido/não lido
- Seleção em massa para deletar
- Badge de severidade com cores (vermelho, laranja, amarelo, cinza, verde)
- Bloco resumo de contagem por severidade

### 5. Relatórios (`/relatorios`)
- Criar relatório (com opção de pré-preenchimento por IA)
- Editor de seções (habilitar/desabilitar, editar conteúdo)
- Preview HTML em iframe
- Download PDF
- Filtros por cliente e status (rascunho/publicado)

### 6. Configurações (`/configuracoes`)
- Configurações do operador/admin

---

## Relatório PDF (12 seções)

O relatório é o principal entregável para clientes finais. Formato A4, profissional.

### Capa
- Logo + nome "CYPHRON"
- Nome do cliente
- "Relatório de Segurança Mensal"
- Período (datas)
- Gauge SVG semicircular com score de segurança
- Score numérico grande (0-100) com cor dinâmica

### Seções
1. **Resumo Executivo** — Texto livre gerado/editado
2. **Score de Segurança** — Gauge, tendência 30 dias, tabela de categorias, penalidades
3. **Domínios** — Tabela com expiração de domínios e status
4. **SSL** — Tabela de certificados SSL com validade e status
5. **Uptime** — KPI de disponibilidade (%), sparkline 30d, incidentes
6. **CVEs** — Total de vulnerabilidades, tabela com CVSS e severidade
7. **Logs** — Detecções por tipo/severidade, sparkline de volume
8. **Blacklist** — Verificação de IPs (limpo/listado)
9. **Cloudflare** — Eventos WAF, estatísticas DDoS, bot management
10. **LGPD** — Tabela de conformidade (artigo, obrigação, entrega Cyphron)
11. **Resumo IA** — Análises geradas por inteligência artificial
12. **Recomendações** — Cards de ações priorizadas

### Estilo do PDF
- Fundo branco (diferente do app que é dark)
- Títulos com borda esquerda azul (3px)
- Tabelas limpas com headers cinza claro
- Cards de recomendação com fundo azul claro
- Cards de penalidade com fundo vermelho claro
- Rodapé: "Gerado por Cyphron" + numeração de página

---

## O Que Preciso do Redesign

### 1. Logo
- Redesenhar a logo do Cyphron
- Manter a ideia do rinoceronte OU propor um novo conceito que remeta a cibersegurança + proteção + tecnologia
- Versões: ícone solo, horizontal (navbar), vertical (login)
- Deve funcionar bem em fundo escuro E fundo claro (para o PDF)
- Estilo moderno, clean, memorável

### 2. Paleta de Cores
- Posso manter a base Orbit Navy (#0A1024) + Electric Blue (#0066FF) ou estou aberto a variações
- Quero que a paleta passe: confiança, tecnologia, segurança
- Preciso de cores para: backgrounds, textos, status (ok/warn/critical), CTAs, borders

### 3. Dashboard e Páginas
- Sugestões de layout e visual para:
  - Tela de login (mais impactante)
  - Dashboard (melhor hierarchy visual)
  - Cards de clientes
  - Sistema de alertas (badges, filtros)
  - Página de relatórios
- Referências visuais de painéis de cibersegurança que sejam modernos

### 4. Relatório PDF
- Redesign da capa (mais impactante e profissional)
- Redesign do layout das seções (tabelas, gauges, cards)
- Melhor uso de gráficos e elementos visuais
- O PDF precisa impressionar o cliente final — é o "cartão de visitas" do serviço

### 5. Tipografia
- Sugestão de fontes que combinem com o novo visual
- Para: títulos, corpo, dados/números, código

---

## Restrições Técnicas

- O frontend usa TailwindCSS — cores são definidas como tokens CSS
- O PDF é gerado via HTML/CSS (não é um design tool) — precisa ser implementável em CSS
- O app é dark mode only (por enquanto)
- O PDF é fundo branco (formato A4, para impressão e envio por email)
- Ícones são do Lucide (outline style)

---

## Referências de Estilo que Gosto

- Dashboards de segurança como CrowdStrike, SentinelOne, Wiz
- Design system escuro como Linear, Vercel, Raycast
- Relatórios profissionais como os da Qualys, Rapid7, Tenable

---

## Como Prefiro Receber as Sugestões

1. **Conceitos visuais** — Mockups, wireframes, ou descrições detalhadas
2. **Paleta de cores** — Com hex codes e uso de cada cor
3. **Logo** — Conceitos ou direções visuais (posso iterar depois)
4. **Código CSS** — Se possível, já me dê variáveis CSS/tokens
5. **Prioridade** — Comece pela logo e paleta, depois páginas, depois PDF

Vamos começar!
