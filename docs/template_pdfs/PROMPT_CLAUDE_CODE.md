# Prompt para Claude Code — Geração de Relatórios de Segurança Cyphron

## Contexto

Você é um engenheiro Python especialista em geração de PDFs com ReportLab. Você tem acesso ao template base `cyphron_report.py` que gera o **Relatório de Segurança Mensal** da plataforma Cyphron.

O template gera um PDF de 14 páginas A4 com a seguinte estrutura:

| Página | Seção |
|--------|-------|
| 1 | Capa (fundo escuro, logo, gauge de score, dados do cliente) |
| 2 | Sumário (índice com 12 seções) |
| 3 | Resumo Executivo |
| 4 | Security Score (gauge + gráfico de tendência + tabela categorias) |
| 5 | Uptime (KPI + sparkline + tabela de incidentes) |
| 6 | SSL/TLS (tabela de certificados) |
| 7 | Domínios (tabela + WHOIS) |
| 8 | CVEs (cards de resumo + tabela de vulnerabilidades) |
| 9 | Logs (KPIs + barras horizontais + tabela IPs) |
| 10 | Blacklist (status + tabela de verificação) |
| 11 | Cloudflare (cards de status + regras WAF) |
| 12 | LGPD (score + checklist visual) |
| 13 | Resumo IA (análise textual com labels em destaque) |
| 14 | Recomendações (cards priorizados com badges) |

---

## Sua Tarefa

Gere um novo relatório de segurança mensal Cyphron baseado nos dados fornecidos abaixo. Use o template `cyphron_report.py` como base e **substitua todos os dados placeholder pelos dados reais** do cliente.

### Dados do Relatório

Substitua os seguintes valores no script:

```
CLIENTE: [NOME DO CLIENTE]
CNPJ: [CNPJ]
PERÍODO: [DD/MM/AAAA] a [DD/MM/AAAA]
DATA DE GERAÇÃO: [DD/MM/AAAA] às [HH:MM]
SECURITY SCORE: [0-100]
```

### Dados por Seção

Forneça os dados para cada seção no formato abaixo. Se uma seção não tiver dados, use "N/A" e o script deve exibir "Sem dados para este período".

```yaml
resumo_executivo:
  texto: |
    [3-4 parágrafos descrevendo a situação geral de segurança]
  analista: "Cyphron AI Engine v2.4"

security_score:
  score_geral: 87
  tendencia_30d: [84, 85, 85, ...]  # 30 valores
  categorias:
    - nome: "SSL/TLS"
      score: 95
      peso: 20
      status: "Bom"  # Bom | Atenção | Crítico
    - nome: "Uptime"
      score: 92
      peso: 20
      status: "Bom"
    # ...
  penalidades:
    - "CVE-XXXX-XXXX não corrigida (>15 dias) -> -5 pontos"
    - "Política de cookies desatualizada -> -3 pontos"

uptime:
  percentual: "99.94%"
  dados_diarios: [99.99, 100, ...]  # 30 valores
  incidentes:
    - data: "12/03/2026"
      inicio: "03:42"
      duracao: "47 min"
      url: "api.exemplo.com.br"
      causa: "Timeout upstream"
  total_downtime: "62 minutos"

ssl:
  certificados:
    - dominio: "exemplo.com.br"
      emissor: "Let's Encrypt"
      emissao: "01/02/2026"
      expiracao: "02/05/2026"
      dias_restantes: 35
      status: "Válido"  # Válido | Expirado
  protocolo: "TLS 1.3"
  cipher: "TLS_AES_256_GCM_SHA384"
  hsts: "Ativo"

dominios:
  lista:
    - dominio: "exemplo.com.br"
      registrador: "Registro.br"
      registro: "15/06/2019"
      expiracao: "15/06/2026"
      auto_renovacao: "Sim"
      status: "Ativo"
  whois:
    dominio_principal: "exemplo.com.br"
    titular: "Empresa Ltda."
    cnpj: "12.345.678/0001-90"
    dns: ["ns1.cloudflare.com", "ns2.cloudflare.com"]
    dnssec: "Ativo"

cves:
  resumo:
    criticas: 3
    medias: 5
    baixas: 12
  lista:
    - id: "CVE-2026-1234"
      cvss: 9.1
      severidade: "Crítica"
      componente: "OpenSSL 3.0.x"
      descricao: "Buffer overflow em handshake TLS"
      status: "Aberta"  # Aberta | Em correção | Corrigida

logs:
  total_eventos: "1.247"
  ips_bloqueados: "89"
  invasoes: "0"
  ataques_por_tipo:
    - tipo: "SQL Injection"
      quantidade: 423
    - tipo: "XSS"
      quantidade: 312
  top_ips:
    - ip: "185.220.101.42"
      pais: "Rússia"
      eventos: "312"
      tipo: "SQL Injection"
      acao: "Bloqueado"

blacklist:
  status_geral: "LIMPO"  # LIMPO | LISTADO
  verificacoes:
    - provider: "Spamhaus ZEN"
      ip: "203.0.113.10"
      status: "Limpo"
      ultima_verificacao: "28/03/2026 12:00"

cloudflare:
  waf: "ATIVO"
  ddos: "ATIVO"
  bot_mgmt: "ATIVO"
  regras:
    - regra: "OWASP Core Ruleset"
      acoes: "847"
      modo: "Block"
      status: "Ativo"
  trafego:
    total_requests: "2.4M"
    bloqueados: "1.338 (0.056%)"
    cache_hit: "94.2%"

lgpd:
  score: "82%"
  nivel: "ADEQUADO"  # CONFORME | ADEQUADO | INADEQUADO
  checklist:
    - ok: true
      texto: "Política de Privacidade publicada e acessível"
    - ok: false
      texto: "Banner de cookies necessita atualização"
  pendencias:
    - "Atualizar banner de cookies com categorias granulares"

resumo_ia:
  analises:
    - label: "TENDÊNCIA DE SEGURANÇA"
      texto: "A postura de segurança apresenta tendência estável..."
  modelo: "Cyphron AI Engine v2.4"
  confianca: "94%"
  dados_processados: "2.4M eventos"

recomendacoes:
  - numero: 1
    titulo: "Atualizar OpenSSL para versão 3.0.15+"
    descricao: "Corrige CVE-2026-1234 (CVSS 9.1)..."
    prioridade: "CRÍTICA"  # CRÍTICA | ALTA | MÉDIA | BAIXA
    prazo: "48 horas"
    setor: "Infraestrutura"
```

---

## Design System (Referência Rápida)

### Paleta de Cores
| Token | Hex | Uso |
|-------|-----|-----|
| Orbit Navy | #0A1024 | Fundo capa |
| Electric Blue | #0066FF | Destaques, títulos |
| White | #FFFFFF | Texto sobre fundo escuro |
| Light Gray BG | #F4F6F8 | Linhas alternadas tabelas |
| Border Gray | #D0D5DD | Bordas |
| Status Green | #00C853 | OK / Bom |
| Status Orange | #FF9800 | Atenção / Médio |
| Status Red | #FF1744 | Crítico / Ruim |
| Dark Text | #1A1A2E | Texto corpo |
| Muted Text | #6B7280 | Textos secundários |

### Tipografia (Fallback)
- Títulos: Helvetica-Bold, 18-22pt
- Corpo: Helvetica, 10-11pt
- Tabelas: Helvetica, 8.5pt
- Dados técnicos: Courier, 8pt
- Score (capa): Helvetica-Bold, 48pt

### Componentes Disponíveis no Template
- `SectionHeader(number, title)` — Título de seção com número decorativo
- `GaugeChart(score, radius)` — Gauge semicircular colorido
- `LineChart(data, y_min, y_max, ref_line, title)` — Gráfico de linha com área
- `Sparkline(data, line_color, title)` — Mini gráfico de linha
- `KPIBoxes([(valor, label), ...])` — Caixas de KPI em linha
- `StatusBoxes([(valor, label, bg, cor), ...])` — Caixas de status coloridas
- `HorizontalBarChart([(label, valor), ...], title)` — Barras horizontais
- `InfoBox([(texto, fonte, tamanho, cor), ...])` — Box com borda lateral
- `RecommendationCard(num, titulo, desc, prio, cor, prazo, setor)` — Card de recomendação
- `LGPDChecklist([(ok, texto), ...])` — Checklist com ícones desenhados
- `_make_table(data, col_widths)` — Tabela estilizada padrão
- `_status_dot(texto, cor)` — Dot colorido + texto para células de tabela

---

## Regras de Implementação

1. **NÃO altere a estrutura de 14 páginas** — mantenha sempre a mesma ordem.
2. **Use proporções para larguras de coluna** (`cw * 0.25` em vez de valores fixos) para evitar quebra de texto.
3. **Mantenha espaçamento adequado** entre elementos — use `Spacer(1, 16)` ou mais entre KPIs e gráficos para evitar sobreposição.
4. **Use os componentes Flowable do template** em vez de reinventar — eles já estão calibrados.
5. **Status colors**: Verde para >= 80, Laranja para 60-79, Vermelho para < 60.
6. **Não use Unicode especial** (emojis, subscripts, superscripts) — as fontes Helvetica/Courier não suportam. Use os componentes `LGPDChecklist` e `_status_dot` que desenham os ícones com Canvas.
7. **Fontes**: Use apenas Helvetica, Helvetica-Bold, e Courier (embutidas no ReportLab).
8. **Dependências**: Apenas `reportlab` e `pypdf`.
9. **Saída**: `cyphron_relatorio_seguranca.pdf` no diretório atual.

---

## Exemplo de Uso

```bash
# Instalar dependências
pip install reportlab pypdf

# Gerar relatório
python3 cyphron_report.py
```

Para personalizar, edite a função `build_story()` substituindo os dados placeholder pelos dados reais do cliente. A função `build_cover()` controla a capa e também precisa ser atualizada com os dados do cliente.

---

## Checklist de Qualidade

Antes de entregar o PDF, verifique:

- [ ] 14 páginas exatas
- [ ] Capa com fundo #0A1024, logo, gauge, dados do cliente
- [ ] Sumário com numeração de páginas correta
- [ ] Header "CYPHRON" + nome do cliente em todas as páginas (exceto capa)
- [ ] Footer "Gerado por Cyphron · Confidencial" + "Página X de 14" (exceto capa)
- [ ] Nenhum texto sobreposto ou cortado
- [ ] Tabelas com colunas proporcionais (sem quebra de header)
- [ ] Cores de status consistentes (verde/laranja/vermelho)
- [ ] Gráficos e sparklines renderizando corretamente
- [ ] Ícones da checklist LGPD sem quadrados pretos
- [ ] Cards de recomendação com badges de prioridade visíveis
