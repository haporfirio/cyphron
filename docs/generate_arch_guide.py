#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cyphron - Guia de Arquitetura para Operadores
Versao 1.0 - Marco 2025
Gera PDF educativo para operadores com background em seguranca/redes
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable, Preformatted,
)
import os

# ── Colors ───────────────────────────────────────────────────
NAVY      = HexColor("#0A1024")
DARK_CARD = HexColor("#0F1629")
CARD      = HexColor("#1A2238")
CARD2     = HexColor("#14203A")
BLUE      = HexColor("#0066FF")
BLUE_DIM  = HexColor("#0044BB")
WHITE_TXT = HexColor("#E2E8F0")
MUTED     = HexColor("#94A3B8")
GREEN     = HexColor("#22C55E")
AMBER     = HexColor("#F59E0B")
RED_C     = HexColor("#EF4444")
BORDER    = HexColor("#334155")
YELLOW    = HexColor("#FDE68A")

PAGE_W, PAGE_H = A4
MARGIN = 2.2 * cm
CW = PAGE_W - 2 * MARGIN   # content width ~166mm

# ── Page background callbacks ─────────────────────────────────
def draw_cover(c, doc):
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=True, stroke=False)
    c.setFillColor(BLUE)
    c.rect(0, 0, 8*mm, PAGE_H, fill=True, stroke=False)
    c.setFillColor(BLUE)
    c.rect(0, 0, PAGE_W, 4*mm, fill=True, stroke=False)
    c.restoreState()

def draw_page(c, doc):
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=True, stroke=False)
    c.setFillColor(BLUE)
    c.rect(0, PAGE_H - 3*mm, PAGE_W, 3*mm, fill=True, stroke=False)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7)
    c.drawString(MARGIN, PAGE_H - 10*mm, "CYPHRON — Guia de Arquitetura para Operadores  |  Confidencial")
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 10*mm, "v1.0 Marco/2025")
    c.setFillColor(BORDER)
    c.rect(MARGIN, 16*mm, CW, 0.4*mm, fill=True, stroke=False)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7)
    c.drawString(MARGIN, 9*mm, "FastAPI + React + PostgreSQL + Redis + Celery + Docker")
    c.drawRightString(PAGE_W - MARGIN, 9*mm, f"Pagina {doc.page}")
    c.restoreState()

# ── Styles ────────────────────────────────────────────────────
def S(name, **kw):
    return ParagraphStyle(name, **kw)

BODY   = S("body",   fontName="Helvetica",      fontSize=10, textColor=WHITE_TXT, leading=15, spaceBefore=3, spaceAfter=3, alignment=TA_JUSTIFY)
BODY_L = S("bodyl",  fontName="Helvetica",      fontSize=10, textColor=WHITE_TXT, leading=15, spaceBefore=3, spaceAfter=3, alignment=TA_LEFT)
BODY_S = S("bodys",  fontName="Helvetica",      fontSize=9,  textColor=MUTED,    leading=13, spaceBefore=2, spaceAfter=2, alignment=TA_LEFT)
H1     = S("h1",     fontName="Helvetica-Bold", fontSize=22, textColor=white,    leading=28, spaceBefore=12, spaceAfter=6,  alignment=TA_LEFT)
H2     = S("h2",     fontName="Helvetica-Bold", fontSize=14, textColor=BLUE,     leading=18, spaceBefore=14, spaceAfter=5,  alignment=TA_LEFT)
H3     = S("h3",     fontName="Helvetica-Bold", fontSize=11, textColor=GREEN,    leading=15, spaceBefore=10, spaceAfter=4,  alignment=TA_LEFT)
H4     = S("h4",     fontName="Helvetica-Bold", fontSize=10, textColor=YELLOW,   leading=14, spaceBefore=8,  spaceAfter=3,  alignment=TA_LEFT)
CHNUM  = S("chnum",  fontName="Helvetica-Bold", fontSize=10, textColor=BLUE,     leading=14, spaceBefore=0,  spaceAfter=2,  alignment=TA_LEFT)
CODE_S = S("codes",  fontName="Courier",        fontSize=8,  textColor=GREEN,    leading=11, spaceBefore=4,  spaceAfter=4,  alignment=TA_LEFT,
           backColor=DARK_CARD, leftIndent=10, rightIndent=10, borderPad=6)
BULLET = S("bullet", fontName="Helvetica",      fontSize=10, textColor=WHITE_TXT, leading=14, spaceBefore=2, spaceAfter=2, leftIndent=18, firstLineIndent=-10, alignment=TA_LEFT)
NOTE   = S("note",   fontName="Helvetica",      fontSize=9,  textColor=YELLOW,   leading=13, spaceBefore=4,  spaceAfter=4,  leftIndent=10, alignment=TA_LEFT)
CVR_T  = S("cvrt",   fontName="Helvetica-Bold", fontSize=34, textColor=white,    leading=40, spaceBefore=0,  spaceAfter=8,  alignment=TA_CENTER)
CVR_S  = S("cvrs",   fontName="Helvetica",      fontSize=17, textColor=BLUE,     leading=22, spaceBefore=0,  spaceAfter=6,  alignment=TA_CENTER)
CVR_M  = S("cvrm",   fontName="Helvetica",      fontSize=11, textColor=MUTED,    leading=16, spaceBefore=0,  spaceAfter=4,  alignment=TA_CENTER)
TOC_CH = S("tocch",  fontName="Helvetica-Bold", fontSize=11, textColor=WHITE_TXT, leading=16, spaceBefore=6,  spaceAfter=2, leftIndent=0)
TOC_SC = S("tocsc",  fontName="Helvetica",      fontSize=9,  textColor=MUTED,    leading=13, spaceBefore=1,  spaceAfter=1,  leftIndent=15)

def P(text, style=None):
    return Paragraph(text, style or BODY)

def sp(h=6):
    return Spacer(1, h*mm)

def hr():
    return HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=4, spaceBefore=4)

def code(text):
    return Preformatted(text, CODE_S)

def section(title):
    return [hr(), P(title, H2)]

def subsec(title):
    return [P(title, H3)]

def bullet(items):
    return [P(f"<b><font color='#0066FF'>&#x25B8;</font></b>  {it}", BULLET) for it in items]

def note_box(text):
    inner = ParagraphStyle("ni", fontName="Helvetica", fontSize=9, textColor=YELLOW,
                           leading=13, alignment=TA_LEFT)
    t = Table([[Paragraph(f"<b>NOTA:</b> {text}", inner)]],
              colWidths=[CW],
              style=TableStyle([
                  ("BACKGROUND", (0,0),(-1,-1), CARD2),
                  ("BOX",        (0,0),(-1,-1), 1.2, AMBER),
                  ("LEFTPADDING",(0,0),(-1,-1), 10),
                  ("RIGHTPADDING",(0,0),(-1,-1), 10),
                  ("TOPPADDING", (0,0),(-1,-1), 7),
                  ("BOTTOMPADDING",(0,0),(-1,-1), 7),
              ]))
    return t

def info_box(text):
    inner = ParagraphStyle("ii", fontName="Helvetica", fontSize=9, textColor=WHITE_TXT,
                           leading=13, alignment=TA_LEFT)
    t = Table([[Paragraph(text, inner)]],
              colWidths=[CW],
              style=TableStyle([
                  ("BACKGROUND", (0,0),(-1,-1), CARD),
                  ("BOX",        (0,0),(-1,-1), 1.2, BLUE),
                  ("LEFTPADDING",(0,0),(-1,-1), 10),
                  ("RIGHTPADDING",(0,0),(-1,-1), 10),
                  ("TOPPADDING", (0,0),(-1,-1), 7),
                  ("BOTTOMPADDING",(0,0),(-1,-1), 7),
              ]))
    return t

def mk_table(headers, rows, widths=None):
    if widths is None:
        n = len(headers)
        widths = [CW / n] * n
    data = [[P(f"<b>{h}</b>", S("th", fontName="Helvetica-Bold", fontSize=9,
               textColor=white, leading=12, alignment=TA_CENTER)) for h in headers]]
    for row in rows:
        data.append([P(str(cell), S("td", fontName="Helvetica", fontSize=9,
                       textColor=WHITE_TXT, leading=12, alignment=TA_LEFT)) for cell in row])
    sty = TableStyle([
        ("BACKGROUND", (0,0),(-1,0), BLUE_DIM),
        ("BACKGROUND", (0,1),(-1,-1), CARD),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [CARD, DARK_CARD]),
        ("GRID", (0,0),(-1,-1), 0.4, BORDER),
        ("LEFTPADDING",(0,0),(-1,-1), 6),
        ("RIGHTPADDING",(0,0),(-1,-1), 6),
        ("TOPPADDING",(0,0),(-1,-1), 4),
        ("BOTTOMPADDING",(0,0),(-1,-1), 4),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ])
    return Table(data, colWidths=widths, style=sty, repeatRows=1)

def ch_header(num, title):
    bar = Table([[""]], colWidths=[CW], rowHeights=[3])
    bar.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1), BLUE),
                              ("TOPPADDING",(0,0),(-1,-1),0),
                              ("BOTTOMPADDING",(0,0),(-1,-1),0)]))
    return [sp(4), bar, sp(2), P(f"CAPITULO {num}", CHNUM), P(title, H1), sp(2), hr()]


# ══════════════════════════════════════════════════════════════════
#  CAPA
# ══════════════════════════════════════════════════════════════════
def build_cover(story):
    story.append(sp(30))
    story.append(P("CYPHRON", CVR_T))
    story.append(P("Guia de Arquitetura para Operadores", CVR_S))
    story.append(sp(4))
    story.append(HRFlowable(width="50%", thickness=1.5, color=BLUE, spaceAfter=8, spaceBefore=0))
    story.append(P("Entendendo seu projeto do zero ao deploy", CVR_M))
    story.append(sp(16))
    meta = mk_table(
        ["Campo", "Valor"],
        [
            ["Versao", "1.0"],
            ["Data", "Marco / 2025"],
            ["Operadores", "Henrique Almeida Porfirio"],
            ["Classificacao", "Confidencial — Uso Interno"],
            ["Stack", "FastAPI + React + PostgreSQL + Redis + Celery + Docker"],
            ["Clientes suportados", "1 a 5 clientes"],
        ],
        widths=[4*cm, 12.6*cm],
    )
    story.append(meta)
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  INDICE
# ══════════════════════════════════════════════════════════════════
def build_toc(story):
    story += ch_header("—", "Indice")
    chapters = [
        ("1",  "O Que e o Cyphron — Visao de Alto Nivel"),
        ("2",  "As Pecas do Sistema — Componentes Explicados"),
        ("3",  "Como os Dados Fluem — Fluxo de Dados"),
        ("4",  "Onde os Dados Ficam — Banco de Dados"),
        ("5",  "Os 7 Monitores em Detalhe"),
        ("6",  "Sistema de Alertas e Notificacoes"),
        ("7",  "Como Tudo Roda Hoje — Ambiente Local"),
        ("8",  "Como Colocar em Producao — Deploy"),
        ("9",  "Custos Detalhados"),
        ("10", "Os Agentes de IA — De Onde Vem e Como Funcionam"),
        ("11", "Como as APIs Externas se Conectam"),
        ("12", "Glossario"),
        ("13", "Perguntas Frequentes"),
    ]
    for num, title in chapters:
        story.append(P(f"Cap. {num}  —  {title}", TOC_CH))
    story.append(sp(4))
    story.append(hr())
    story.append(P("Este documento foi gerado automaticamente com base no codigo-fonte real do projeto Cyphron. "
                   "Todas as frequencias, limites, modelos de IA e nomes de variaveis refletem o estado atual "
                   "da implementacao.", BODY_S))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 1 — VISAO DE ALTO NIVEL
# ══════════════════════════════════════════════════════════════════
def build_cap1(story):
    story += ch_header("1", "O Que e o Cyphron")

    story.append(P("Imagine uma <b>central de monitoramento de seguranca predial</b>. Ela tem cameras em varios "
                   "andares, sensores de fumaca, detectores de movimento, um painel central onde aparecem os "
                   "alarmes, e um sistema que liga automaticamente para a seguranca quando algo critico acontece. "
                   "O Cyphron e exatamente isso — mas para a seguranca digital dos seus clientes.", BODY))
    story.append(sp(3))
    story.append(P("Cada cliente e um <b>predio</b> sendo monitorado. Os sensores sao os monitores automaticos "
                   "(uptime, SSL, CVE, etc). A central de alarme e o banco de dados. O painel e o dashboard React "
                   "que voce ve no browser. E os operadores (voce e [ex-partner]) sao a equipe de seguranca que responde "
                   "aos alertas.", BODY))

    story += section("A Analogia Completa")
    rows = [
        ["Camera de seguranca", "Monitor de Uptime", "Verifica a cada 3 min se o site do cliente responde"],
        ["Sensor de fumaca",    "Monitor SSL/Dominio","Avisa quando o certificado ou dominio esta prestes a vencer"],
        ["Lista negra de visitantes", "Monitor Blacklist","Verifica se o IP do cliente aparece em listas de spam/malware"],
        ["Analise de comportamento", "Log Analyzer",  "Detecta SQL injection, brute force, geo-anomalias nos logs"],
        ["Relatorio de vulnerabilidades", "CVE Scanner", "Varre as tecnologias do cliente e busca CVEs conhecidas"],
        ["Camera externa (Cloudflare)", "Monitor Cloudflare","Puxa dados de WAF, DDoS e bots do Cloudflare do cliente"],
        ["Relatorio do consultor de seguranca", "AI Summary","Claude AI analisa tudo e gera resumo executivo em portugues"],
        ["Nota de avaliacao do predio", "Security Score","Calcula nota 0-100 baseada em todos os fatores de seguranca"],
        ["Walkie-talkie da equipe", "Bot do Telegram","Envia alertas HIGH/CRITICAL direto no celular dos operadores"],
        ["Central de alarme", "PostgreSQL",        "Armazena todos os dados, resultados e historico"],
        ["Painel de controle", "Dashboard React",  "Interface web que voce usa para ver tudo"],
        ["Agendador de rondas", "Celery Beat",      "Dispara os monitores automaticamente nos horarios programados"],
    ]
    story.append(mk_table(["Analogia Fisica", "Componente Cyphron", "O que faz"], rows,
                          widths=[4.5*cm, 4.5*cm, 7.6*cm]))
    story.append(sp(4))

    story += section("Diagrama de Alto Nivel")
    story.append(code(
"""
  [ OPERATOR ]
       |  (browser)
       v
  +------------------+        +------------------+
  |   React Frontend  |  HTTP  |  FastAPI Backend  |
  |   (porta 5173)   |<------>|   (porta 8000)    |
  +------------------+        +------------------+
                                      |   |
                          +-----------+   +----------+
                          v                          v
                  +---------------+       +------------------+
                  |  PostgreSQL 16 |       |   Redis 7        |
                  |  (porta 5432)  |       |  (porta 6379)    |
                  +---------------+       +------------------+
                                                    ^
                                          +---------+---------+
                                          |                   |
                                  +-------+------+   +--------+-----+
                                  | Celery Worker|   | Celery Beat  |
                                  | (executa os  |   | (agenda os   |
                                  |  monitores)  |   |  monitores)  |
                                  +--------------+   +--------------+
                                          |
                              +-----------+-----------+
                              v           v           v
                         [Anthropic]  [Cloudflare] [NVD/NIST]
                          API Claude   API Tokens  API CVEs
"""
    ))
    story.append(info_box(
        "<b>Em resumo:</b> O Cyphron funciona como uma central de NOC/SOC automatizada. "
        "Ele monitora continuamente os ativos dos seus clientes, detecta anomalias, "
        "gera alertas, consulta IAs externas para analise, e te notifica pelo Telegram. "
        "Tudo roda em containers Docker na sua maquina (local) ou em um VPS (producao)."
    ))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 2 — COMPONENTES
# ══════════════════════════════════════════════════════════════════
def build_cap2(story):
    story += ch_header("2", "As Pecas do Sistema — Componentes Explicados")
    story.append(P("O Cyphron e composto por 8 pecas principais. Cada uma tem uma funcao especifica e depende "
                   "das outras para funcionar. Vamos entender cada uma no contexto do que voce ja conhece de "
                   "infraestrutura e redes.", BODY))

    # ── FastAPI ──
    story += section("FastAPI — O Backend (Servidor da Aplicacao)")
    story.append(P("<b>O que e:</b> O FastAPI e o servidor que processa todas as requisicoes da sua plataforma. "
                   "Ele expoe uma API REST via HTTP na porta 8000.", BODY_L))
    story.append(P("<b>Analogia de rede:</b> Pense nele como um servidor web/reverse proxy — igual ao Nginx ou "
                   "Apache — mas especializado em processar logica de negocio. E como um Nginx que, em vez de "
                   "apenas servir arquivos estaticos, executa codigo Python em cada requisicao.", BODY_L))
    story.append(P("<b>Por que o Cyphron precisa:</b> O FastAPI e o cerebro operacional. Ele recebe os comandos "
                   "do frontend (criar cliente, buscar alertas, triggar scan), valida as permissoes, executa a "
                   "logica, consulta o banco, e devolve os dados formatados em JSON.", BODY_L))
    story.append(P("<b>Se parar:</b> O dashboard para de funcionar completamente. Os monitores Celery continuam "
                   "rodando (sao independentes), mas voce nao consegue ver nada nem executar acoes manuais.", BODY_L))
    story.append(code(
"Porta TCP 8000 — escuta conexoes HTTP do frontend e do agente de ingestao de logs\n"
"Rota principal de administracao: /api/...\n"
"Autenticacao: sessoes com token SHA-256 armazenadas no PostgreSQL (tabela sessions)\n"
"Framework: FastAPI (Python) com SQLAlchemy async para consultas ao banco"
    ))

    # ── React ──
    story += section("React — O Frontend (Interface do Operador)")
    story.append(P("<b>O que e:</b> O React e a interface web que voce abre no browser. E o painel visual "
                   "do Cyphron — o dashboard que mostra clientes, alertas, scores e monitores.", BODY_L))
    story.append(P("<b>Analogia:</b> Compare com a interface web de um firewall Fortinet ou do Graylog. "
                   "Voce acessa via browser, ve graficos e alertas, clica em botoes para executar acoes — "
                   "mas quem realmente faz o trabalho e o backend atras. O React e so a tela.", BODY_L))
    story.append(P("<b>Se parar:</b> Voce perde acesso visual, mas todo o monitoramento automatico continua. "
                   "Os alertas continuam sendo criados e as notificacoes do Telegram continuam chegando.", BODY_L))
    story.append(code(
"Porta TCP 5173 — servidor de desenvolvimento Vite (local)\n"
"Em producao: arquivos estaticos servidos pelo Nginx na porta 443 (HTTPS)\n"
"Tecnologia: React 19 + TypeScript + Tailwind CSS\n"
"Comunicacao: chamadas HTTP/JSON para o FastAPI backend na porta 8000"
    ))

    # ── PostgreSQL ──
    story += section("PostgreSQL — O Banco de Dados (Armazenamento Permanente)")
    story.append(P("<b>O que e:</b> O PostgreSQL e o banco de dados relacional onde TUDO e armazenado "
                   "de forma permanente: clientes, alertas, resultados de monitores, logs, scores, sumarios.", BODY_L))
    story.append(P("<b>Analogia:</b> Pense nele como o armazenamento de logs de um SIEM — igual ao Elasticsearch "
                   "do Elastic Stack ou o armazenamento do Splunk. Tudo que acontece no sistema e indexado e "
                   "persistido aqui. A diferenca e que o PostgreSQL usa tabelas relacionais com SQL, "
                   "nao indices invertidos.", BODY_L))
    story.append(P("<b>Se parar:</b> Sistema para completamente. FastAPI nao consegue ler nem escrever nada. "
                   "Celery workers falham ao tentar salvar resultados. Voce perde acesso a todo o historico.", BODY_L))
    story.append(code(
"Porta TCP 5432 — aceita conexoes do FastAPI e dos workers Celery\n"
"Banco: cyphron | Usuario: cyphron | Versao: PostgreSQL 16\n"
"Conexao assincrona: asyncpg (driver async para Python)\n"
"5 grupos de tabelas: auth, clientes, monitoramento, seguranca, relatorios"
    ))

    # ── Redis ──
    story += section("Redis — O Cache e Fila de Mensagens")
    story.append(P("<b>O que e:</b> O Redis e um banco de dados em memoria ultrarapido. No Cyphron ele tem "
                   "dois papeis: (1) broker de mensagens para o Celery e (2) backend de resultados do Celery.", BODY_L))
    story.append(P("<b>Analogia:</b> Pense no Redis como o cache de DNS do seu resolver ou como a tabela ARP "
                   "de um switch — dados acessados com frequencia, armazenados em RAM para acesso instantaneo. "
                   "Mas tambem funciona como uma fila de pacotes: igual ao buffer de uma interface de rede "
                   "que segura pacotes esperando processamento.", BODY_L))
    story.append(P("<b>Por que broker Celery:</b> Quando o FastAPI precisa executar uma tarefa pesada "
                   "(ex: triggar um scan CVE), ele nao faz diretamente — ele coloca uma mensagem na fila do "
                   "Redis. O Celery Worker pega essa mensagem e executa. Isso evita travar o servidor web.", BODY_L))
    story.append(P("<b>Se parar:</b> O Celery para de receber novos trabalhos. Monitores programados param. "
                   "Scans manuais nao funcionam. O FastAPI ainda responde ao frontend, mas sem capacidade de "
                   "executar tarefas em background.", BODY_L))
    story.append(code(
"Porta TCP 6379 — aceita conexoes do FastAPI e dos workers Celery\n"
"Banco 0: fila de tarefas Celery (broker)\n"
"Banco 1: resultados de tarefas Celery (backend)\n"
"Dados: temporarios — se o Redis reiniciar, as tarefas em fila sao perdidas\n"
"Os dados permanentes (resultados dos monitores) ficam no PostgreSQL, nao no Redis"
    ))

    # ── Celery Worker ──
    story += section("Celery Worker — O Agente de Monitoramento")
    story.append(P("<b>O que e:</b> O Celery Worker e o processo que realmente executa os monitores. "
                   "Ele fica em loop esperando tarefas chegar na fila do Redis e as executa.", BODY_L))
    story.append(P("<b>Analogia:</b> Compare com o Zabbix Agent ou o agente do Nagios. No Zabbix, o agente "
                   "roda no servidor monitorado e coleta metricas. Aqui o Worker roda no seu servidor "
                   "e executa as verificacoes de seguranca (HTTP ping, TLS handshake, WHOIS, etc.) em nome "
                   "dos clientes cadastrados.", BODY_L))
    story.append(P("<b>Se parar:</b> Todo monitoramento automatico para. Nenhum alerta novo e criado. "
                   "O dashboard mostra dados antigos. O FastAPI continua funcionando normalmente.", BODY_L))
    story.append(code(
"Nao expoe porta TCP — apenas consome da fila do Redis\n"
"Concorrencia: 4 processos paralelos (padrao Celery)\n"
"Executa: check_all_endpoints, scan_all_cves, pull_all_cloudflare_data, etc.\n"
"Log: docker logs cyphron-celery-worker-1"
    ))

    # ── Celery Beat ──
    story += section("Celery Beat — O Agendador de Tarefas")
    story.append(P("<b>O que e:</b> O Celery Beat e o scheduler que dispara tarefas automaticamente no "
                   "horario programado. Ele coloca mensagens na fila do Redis nos momentos certos.", BODY_L))
    story.append(P("<b>Analogia:</b> E exatamente o cron do Linux. Enquanto o cron executa scripts de shell, "
                   "o Celery Beat dispara tarefas Python. A diferenca e que ele e dinamico e integrado "
                   "com o Celery.", BODY_L))
    story.append(P("<b>Se parar:</b> Os monitores programados param de ser disparados automaticamente. "
                   "Mas se voce triggar um scan manualmente pelo dashboard, o Worker ainda executa.", BODY_L))
    story.append(mk_table(
        ["Analogia cron", "Tarefa Cyphron", "Frequencia"],
        [
            ["*/3 * * * *",     "Uptime check",         "A cada 3 minutos"],
            ["0 * * * *",       "Blacklist check",       "A cada 1 hora"],
            ["*/5 * * * *",     "Rate spike + Brute force", "A cada 5 minutos"],
            ["0 1 * * *",       "Pull Cloudflare",       "A cada 1 hora"],
            ["0 3 * * *",       "SSL + Domain + Purge logs", "Diario 03:00 UTC"],
            ["0 6 * * *",       "AI Summary diario",     "Diario 06:00 UTC"],
            ["30 6 * * *",      "Score calculation",     "Diario 06:30 UTC"],
            ["0 4 * * 1",       "CVE scan",              "Semanal (segunda 04:00 UTC)"],
        ],
        widths=[3.8*cm, 7.2*cm, 5.6*cm],
    ))

    # ── Docker ──
    story += section("Docker — Os Containers (VMs Leves)")
    story.append(P("<b>O que e:</b> Docker empacota cada componente (FastAPI, PostgreSQL, Redis, etc.) "
                   "em um container isolado com tudo que precisa para rodar.", BODY_L))
    story.append(P("<b>Analogia:</b> Pense em containers como VMs muito mais leves. Uma VM virtualiza o "
                   "hardware inteiro (CPU, RAM, disco). Um container compartilha o kernel do host mas isola "
                   "o resto. E como um namespace de rede — mesma analogia dos namespaces Linux que criam "
                   "interfaces veth isoladas.", BODY_L))
    story.append(P("<b>Vantagem pratica:</b> O PostgreSQL 16 roda identico na sua maquina Windows, no Mac "
                   "do [ex-partner], e no VPS Ubuntu em producao. Sem problema de 'funciona na minha maquina'.", BODY_L))

    # ── Docker Compose ──
    story += section("Docker Compose — O Orquestrador Local")
    story.append(P("<b>O que e:</b> Docker Compose le o arquivo <b>docker-compose.yml</b> e sobe todos os "
                   "containers na ordem certa, com as variaveis de ambiente corretas e as redes configuradas.", BODY_L))
    story.append(P("<b>Analogia:</b> E como um script de provisionamento Ansible ou um template CloudFormation "
                   "simplificado. Em vez de subir manualmente cada container com 20 flags de configuracao, "
                   "voce define tudo em um arquivo YAML e roda <b>docker compose up -d</b>.", BODY_L))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 3 — FLUXO DE DADOS
# ══════════════════════════════════════════════════════════════════
def build_cap3(story):
    story += ch_header("3", "Como os Dados Fluem — Fluxo de Dados")
    story.append(P("Vamos seguir 3 cenarios reais: um check de uptime, a criacao de um alerta critico, "
                   "e a geracao de um sumario de IA. Cada passo mostra quem faz o que e para onde vai.", BODY))

    story += section("Cenario 1: Um Check de Uptime (a cada 3 minutos)")
    story.append(P("E como tracear um pacote TCP da origem ao destino — cada hop tem uma funcao.", BODY))
    story.append(code(
"""
  [Celery Beat]                                         TEMPO: T+0
      |
      | Dispara tarefa 'check_all_endpoints'
      v
  [Redis / Fila]                                        TEMPO: T+0
      |
      | Celery Worker pega da fila
      v
  [Celery Worker]                                       TEMPO: T+1
      |
      | Para cada cliente: le endpoints do PostgreSQL
      | Faz HTTP GET para cada URL (timeout 10s)
      | Mede response_time_ms
      v
  [Internet / Servidor do Cliente]                      TEMPO: T+2
      |
      | Resposta HTTP: status_code + response_time
      v
  [Celery Worker]                                       TEMPO: T+3
      |
      +-- Se OK e rapido (< 500ms)  --> salva monitor_results (status=up)
      |
      +-- Se DOWN ou lento > 2000ms --> chama create_or_escalate_alert()
      |       |
      |       v
      |   [PostgreSQL: tabela alerts]  --> cria alerta HIGH
      |       |
      |       v
      |   [Telegram Bot]  --> envia mensagem para operadores
      |
      +-- salva monitor_results (status=down, response_time_ms)
      v
  [PostgreSQL: tabela monitor_results]                  TEMPO: T+4
      |
      | FastAPI le ao carregar o dashboard
      v
  [React Dashboard]  --> mostra indicador vermelho para o cliente
"""
    ))
    story.append(note_box(
        "Anti-flapping: se o site voltar na proxima verificacao (T+3 min), o alerta e "
        "automaticamente resolvido (status=resolved). Sem intervencao manual necessaria."
    ))

    story += section("Cenario 2: Alerta Critico e Notificacao")
    story.append(P("Este fluxo acontece quando um monitor detecta problema grave — por exemplo, "
                   "brute force detectado nos logs do cliente.", BODY))
    story.append(code(
"""
  [Log do cliente]
      |
      | POST /api/logs/ingest com X-API-Key do cliente
      v
  [FastAPI: log_ingest.py]
      |
      | Valida API Key -> identifica cliente
      | Parseia ate 10.000 linhas (nginx/apache/cloudflare)
      | Salva em access_logs no PostgreSQL
      | Dispara tarefa Celery: process_client_logs(client_id)
      v
  [Celery Worker: log_analyzer.py]
      |
      | Analisa logs dos ultimos 5 minutos
      | Detecta 15 falhas 401/403 do IP 45.33.32.156 em 2 min
      | --> brute_force detectado (threshold: 10 tentativas / 5 min)
      v
  [PostgreSQL: tabela log_detections]
      |   severity=CRITICAL, detection_type=brute_force
      |
      v
  [monitor_service.create_or_escalate_alert()]
      |
      | Verifica: ja existe alerta aberto para este IP?
      | NAO -> cria novo alerta CRITICAL em tabela alerts
      | SIM e tem 10+ min -> escala HIGH para CRITICAL
      v
  [telegram_service.send_alert_to_operators()]
      |
      | Le operator_settings: quem tem telegram_enabled=true
      | Formata mensagem: " CRITICO | Cliente X | Brute Force"
      | POST https://api.telegram.org/bot{TOKEN}/sendMessage
      v
  [Celery: generate_on_demand_summary(alert_id)]
      |
      | Monta prompt com contexto do alerta
      | POST https://api.anthropic.com/v1/messages (Haiku, 500 tokens)
      | Recebe analise em portugues
      v
  [PostgreSQL: tabela ai_summaries]
      |   type=on_demand, model=claude-3-5-haiku-latest
      |
      v
  [React: AlertDetailPage]  --> exibe analise da IA junto ao alerta
"""
    ))

    story += section("Cenario 3: Relatorio PDF e AI Summary Diario")
    story.append(code(
"""
  [Celery Beat] 06:00 UTC
      |
      | Dispara generate_daily_summaries()
      v
  [Celery Worker: ai_summary.py]
      |
      | Para cada cliente:
      | - busca alertas das ultimas 24h no PostgreSQL
      | - busca log_detections das ultimas 24h
      | - busca cloudflare_snapshots das ultimas 24h
      | - monta prompt completo em portugues
      | POST api.anthropic.com (Sonnet, 1500 tokens max)
      v
  [API Anthropic]
      |
      | Retorna paragrafo: "Ontem o cliente X teve 3 alertas..."
      v
  [PostgreSQL: tabela ai_summaries]
      |   type=daily, content=texto, model=claude-3-5-sonnet-latest
      |
  [Celery Beat] 06:30 UTC
      |
      | Dispara calculate_all_scores()
      v
  [score_calculator.py]
      |
      | Para cada cliente: coleta dados dos ultimos 30 dias
      | Calcula 5 categorias de score (CVE, Logs, Uptime, SSL, Blacklist)
      | Aplica pesos e penalidades
      | Salva SecurityScore no PostgreSQL
      v
  [React Dashboard]
      |
      | GET /api/dashboard/{client_id}
      | Retorna: score, ai_summary, alertas, sparklines, status
      | Exibe tudo consolidado no painel
"""
    ))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 4 — BANCO DE DADOS
# ══════════════════════════════════════════════════════════════════
def build_cap4(story):
    story += ch_header("4", "Onde os Dados Ficam — Banco de Dados")

    story.append(P("O PostgreSQL tem 5 grupos de tabelas. Voce nao precisa decorar o schema — apenas "
                   "entender qual grupo armazena o que.", BODY))

    story += section("Grupo 1 — Autenticacao e Seguranca de Acesso")
    story.append(mk_table(
        ["Tabela", "O que guarda", "Quando e escrito", "Quando e lido"],
        [
            ["users", "Email, nome, senha (hash bcrypt)", "Cadastro de operador", "Login"],
            ["sessions", "Token de sessao, expiracao (7 dias)", "Cada login", "Cada requisicao autenticada"],
            ["operator_settings", "Telegram chat_id, notif. habilitada", "Config no painel Settings", "Envio de alertas"],
        ],
        widths=[3*cm, 5.5*cm, 4*cm, 4*cm],
    ))

    story += section("Grupo 2 — Dados dos Clientes")
    story.append(mk_table(
        ["Tabela", "O que guarda", "Quando e escrito", "Quando e lido"],
        [
            ["clients", "Nome, email, API key, token Cloudflare, paises esperados", "CRUD no painel Clients", "Quase tudo"],
            ["domains", "Dominios vinculados ao cliente", "Cadastro/edicao do cliente", "Monitores SSL, Domain, CVE"],
            ["endpoints", "URLs para checar uptime (ex: https://site.com)", "Cadastro/edicao do cliente", "Monitor de Uptime"],
            ["monitor_configs", "Intervalos customizados, features on/off por cliente", "Config no painel", "Workers ao iniciar checks"],
        ],
        widths=[3*cm, 5.5*cm, 3.5*cm, 4.5*cm],
    ))

    story += section("Grupo 3 — Resultados de Monitoramento")
    story.append(mk_table(
        ["Tabela", "O que guarda", "Gravado por", "Retencao"],
        [
            ["monitor_results", "Cada verificacao: tipo, target, status, response_time, detalhes JSON", "Todos os monitores", "Indefinida"],
            ["access_logs", "Logs HTTP dos clientes: IP, metodo, path, status, user_agent, pais", "API de ingestao de logs", "90 dias (purge automatico)"],
            ["log_detections", "Ataques detectados: tipo, IP, path, pattern, severidade", "log_analyzer Worker", "Indefinida"],
            ["technologies", "Tecnologias detectadas: nome, versao, categoria, fonte de deteccao", "CVE Scanner Worker", "Indefinida"],
            ["cve_findings", "CVEs encontradas: ID, descricao, CVSS, link NVD", "CVE Scanner Worker", "Indefinida"],
            ["cloudflare_snapshots", "Dados WAF/DDoS/bots/bandwidth do Cloudflare por periodo", "Cloudflare Worker", "Indefinida"],
        ],
        widths=[3.2*cm, 6.5*cm, 3.5*cm, 3.4*cm],
    ))

    story += section("Grupo 4 — Alertas e IA")
    story.append(mk_table(
        ["Tabela", "O que guarda", "Criado por", "Lido por"],
        [
            ["alerts", "Alertas: severidade, status, tipo, titulo, descricao, notas do operador", "Todos os monitores", "Dashboard, AlertsPage"],
            ["ai_summaries", "Sumarios de IA: texto, modelo usado, tipo (daily/on_demand)", "ai_summary Worker", "Dashboard, AlertDetail"],
            ["security_scores", "Score 0-100, nivel, categorias, penalidades", "score_calculator Worker", "Dashboard, ScorePage"],
        ],
        widths=[3.5*cm, 6*cm, 4*cm, 3.1*cm],
    ))

    story += section("Grupo 5 — Relatorios")
    story.append(mk_table(
        ["Tabela", "O que guarda"],
        [
            ["reports", "Relatorios por periodo: status, score, secoes JSON, PDF exportavel"],
        ],
        widths=[4*cm, 12.6*cm],
    ))

    story += section("O Que Sao Migrations (Alembic)")
    story.append(P("Imagine que voce tem uma configuracao de firewall que evolui ao longo do tempo. "
                   "Na versao 1 voce tem 10 regras. Na versao 2 voce adiciona uma nova ACL. Na versao 3 "
                   "voce renomeia uma interface. Para rastrear essas mudancas, voce usa um sistema de "
                   "versionamento de config — como o Git para configs.", BODY))
    story.append(P("<b>Migrations sao exatamente isso para o banco de dados.</b> Cada migration e um arquivo "
                   "Python que descreve uma mudanca no schema: adicionar tabela, adicionar coluna, "
                   "criar indice. O Alembic (ferramenta de migrations) aplica essas mudancas em ordem, "
                   "mantendo um historico.", BODY))
    story.append(mk_table(
        ["Migration", "O que fez"],
        [
            ["001_initial_schema.py",             "Criou: users, sessions, clients, domains, endpoints, alerts"],
            ["002_add_unique_constraints.py",      "Adicionou indices de performance"],
            ["003_monitor_models.py",              "Criou: monitor_configs, monitor_results"],
            ["004_deep_monitoring_models.py",      "Criou: access_logs, log_detections, technologies, cve_findings, cloudflare_snapshots, ai_summaries, operator_settings"],
            ["005_reports_and_scores.py",          "Criou: security_scores, reports"],
        ],
        widths=[5.5*cm, 11.1*cm],
    ))

    story += section("O Que e ORM (SQLAlchemy)")
    story.append(P("ORM (Object-Relational Mapper) e uma camada que traduz codigo Python para SQL automaticamente. "
                   "Em vez de escrever <b>SELECT * FROM clients WHERE id = 5</b>, voce escreve "
                   "<b>session.get(Client, 5)</b>. O ORM gera o SQL correto por baixo. "
                   "O Cyphron usa SQLAlchemy — o ORM mais popular do Python.", BODY))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 5 — OS 7 MONITORES
# ══════════════════════════════════════════════════════════════════
def build_cap5(story):
    story += ch_header("5", "Os 7 Monitores em Detalhe")

    # Monitor 1: Uptime
    story += section("Monitor 1 — Uptime HTTP")
    story.append(mk_table(
        ["Parametro", "Valor"],
        [
            ["O que verifica",  "Se o endpoint HTTP do cliente responde dentro do tempo esperado"],
            ["Como verifica",   "HTTP GET com timeout de 10 segundos, mede response_time_ms"],
            ["Frequencia",      "A cada 3 minutos (configuravel por cliente)"],
            ["Bibliotecas",     "httpx (cliente HTTP async Python)"],
            ["Thresholds",      "Verde: < 500ms | Ambar: 500-2000ms | Vermelho: > 2000ms ou DOWN"],
        ],
        widths=[4.5*cm, 12.1*cm],
    ))
    story.append(sp(2))
    story.append(P("<b>Exemplo pratico:</b> O site do cliente X (https://empresa.com.br) nao responde. "
                   "O Worker registra status=down, cria alerta HIGH. Se na proxima verificacao (3 min) "
                   "o site voltar, o alerta e resolvido automaticamente. Se continuar down por mais de "
                   "10 minutos, o alerta e escalado para CRITICAL.", BODY))
    story.append(P("<b>Tipo de alerta:</b> ENDPOINT_DOWN | Severidade: HIGH -> CRITICAL se persistir", BODY_S))

    # Monitor 2: SSL
    story += section("Monitor 2 — Certificado SSL/TLS")
    story.append(mk_table(
        ["Parametro", "Valor"],
        [
            ["O que verifica",  "Data de expiracao do certificado SSL/TLS dos dominios do cliente"],
            ["Como verifica",   "Abre conexao TLS real (SSLContext Python) e le o campo notAfter do certificado"],
            ["Frequencia",      "1x por dia, 03:00 UTC"],
            ["Thresholds",      "7 dias: CRITICAL | 14 dias: HIGH | 30 dias: HIGH"],
        ],
        widths=[4.5*cm, 12.1*cm],
    ))
    story.append(sp(2))
    story.append(P("<b>Exemplo pratico:</b> O certificado do dominio cliente.com.br expira em 15 dias. "
                   "O Monitor SSL detecta 15 dias restantes, cria alerta HIGH com titulo 'SSL expira em "
                   "15 dias'. Se o cliente renovar o certificado, na proxima verificacao diaria o alerta "
                   "e auto-resolvido (threshold de auto-resolve: > 30 dias).", BODY))
    story.append(P("<b>Tipo de alerta:</b> SSL_EXPIRING | Severidade: HIGH ou CRITICAL", BODY_S))

    # Monitor 3: Domain
    story += section("Monitor 3 — Expiracao de Dominio")
    story.append(mk_table(
        ["Parametro", "Valor"],
        [
            ["O que verifica",  "Data de expiracao do registro de dominio (WHOIS)"],
            ["Como verifica",   "Consulta WHOIS via biblioteca python-whois + parser especial para .com.br (Registro.br)"],
            ["Frequencia",      "1x por dia, 03:30 UTC"],
            ["Thresholds",      "14 dias: CRITICAL | 30 dias: HIGH | 60 dias: HIGH"],
            ["Auto-resolve",    "Quando expiracao > 60 dias"],
        ],
        widths=[4.5*cm, 12.1*cm],
    ))
    story.append(sp(2))
    story.append(note_box(
        "Dominios .com.br tem formato WHOIS diferente (Registro.br). O codigo tem parser especifico "
        "com regex para lidar com isso. Dominios internacionais (.com, .net, etc.) usam o parser padrao."
    ))
    story.append(P("<b>Tipo de alerta:</b> DOMAIN_EXPIRING | Severidade: HIGH ou CRITICAL", BODY_S))

    # Monitor 4: Blacklist
    story += section("Monitor 4 — Blacklist de IPs")
    story.append(mk_table(
        ["Parametro", "Valor"],
        [
            ["O que verifica",  "Se os IPs dos dominios do cliente aparecem em listas DNSBL de spam/malware"],
            ["Como verifica",   "Resolve dominio para IP, faz lookup DNS reverso em 15 provedores DNSBL"],
            ["Provedores",      "Spamhaus, Barracuda, SpamCop, SORBS, UCEProtect e outros 10"],
            ["Frequencia",      "A cada 1 hora"],
            ["Auto-resolve",    "Quando IP nao aparece mais em nenhuma lista (status=clean)"],
        ],
        widths=[4.5*cm, 12.1*cm],
    ))
    story.append(sp(2))
    story.append(P("<b>Exemplo pratico:</b> O servidor do cliente X foi comprometido e comecou a enviar "
                   "spam. O IP aparece no Spamhaus. Monitor Blacklist detecta, cria alerta HIGH. "
                   "Quando o cliente limpa o servidor e pede remocao da lista, o alerta se auto-resolve.", BODY))
    story.append(P("<b>Tipo de alerta:</b> IP_BLACKLISTED | Severidade: HIGH", BODY_S))

    # Monitor 5: Log Analyzer
    story += section("Monitor 5 — Analisador de Logs")
    story.append(P("Este e o monitor mais complexo. Ele analisa os logs HTTP que o cliente envia via "
                   "API de ingestao e detecta 8 tipos de ameaca.", BODY))
    story.append(mk_table(
        ["Tipo de Ataque", "O que detecta", "Threshold", "Severidade"],
        [
            ["SQL Injection (sqli)",    "Patterns como SELECT, UNION, '--  no path/query", "Qualquer ocorrencia", "HIGH"],
            ["XSS",                      "Tags script, javascript:, on* events no path", "Qualquer ocorrencia", "HIGH"],
            ["Path Traversal",           "../ e variantes no path da requisicao", "Qualquer ocorrencia", "HIGH"],
            ["SSRF",                     "Requisicoes para IPs internos ou metadados cloud", "Qualquer ocorrencia", "HIGH"],
            ["Brute Force",              "IP com > 10 falhas 401/403 em 5 minutos", "10 tentativas / 5 min", "CRITICAL"],
            ["Rate Spike",               "Volume 3x acima da media dos ultimos 7 dias", "Baseline de 7 dias", "HIGH"],
            ["Geo Anomalia",             "Requisicoes de paises fora da lista esperada do cliente", "Por configuracao", "INFO"],
            ["Malicious UA",             "User-agents conhecidos de scanners (sqlmap, nikto, etc.)", "Qualquer ocorrencia", "HIGH"],
        ],
        widths=[3.5*cm, 5.5*cm, 3.5*cm, 4.1*cm],
    ))
    story.append(sp(2))
    story.append(P("<b>Formatos de log suportados:</b> nginx, Apache, Cloudflare. "
                   "A API de ingestao aceita ate 10.000 linhas por batch via POST /api/logs/ingest "
                   "usando o header X-API-Key do cliente.", BODY))
    story.append(P("<b>Retencao:</b> 90 dias. Um job diario (purge_old_logs, 03:00 UTC) exclui logs antigos.", BODY_S))

    # Monitor 6: CVE Scanner
    story += section("Monitor 6 — Scanner de CVEs")
    story.append(mk_table(
        ["Parametro", "Valor"],
        [
            ["O que verifica",  "Vulnerabilidades conhecidas (CVEs) nas tecnologias usadas pelo cliente"],
            ["Fase 1: Fingerprint", "Detecta tecnologias via headers HTTP (Server, X-Powered-By), HTML meta tags, arquivos JS, path probes"],
            ["Fase 2: CVE lookup", "Para cada tecnologia encontrada, consulta a API do NVD (NIST) por CVEs"],
            ["Frequencia",      "1x por semana (segunda-feira 04:00 UTC)"],
            ["API usada",       "NVD NIST (nvd.nist.gov/developers) — requer chave API (NVD_API_KEY)"],
            ["Alerta",          "Novas CVEs HIGH/CRITICAL que nao existiam antes"],
        ],
        widths=[4.5*cm, 12.1*cm],
    ))
    story.append(sp(2))
    story.append(P("<b>Exemplo pratico:</b> O site do cliente roda WordPress 5.9. O scanner detecta "
                   "WordPress via meta tag generator. Consulta NVD e encontra CVE-2024-XXXX com CVSS 9.8 "
                   "(CRITICAL). Cria alerta com link para o NVD e recomendacao de atualizacao.", BODY))
    story.append(P("<b>Scan manual:</b> Voce pode triggar um scan agora via POST /api/monitors/cve/scan/{client_id}", BODY_S))

    # Monitor 7: Cloudflare
    story += section("Monitor 7 — Dados do Cloudflare")
    story.append(mk_table(
        ["Parametro", "Valor"],
        [
            ["O que verifica",  "Eventos de WAF, mitigacoes DDoS, scores de bots, consumo de bandwidth"],
            ["Como funciona",   "Chama API GraphQL do Cloudflare usando o token configurado por cliente"],
            ["Frequencia",      "A cada 1 hora — busca a ultima hora de dados"],
            ["Dados salvos",    "4 snapshots por hora por cliente: waf, ddos, bots, bandwidth (JSON no banco)"],
            ["Prerequisito",    "Cliente deve ter cloudflare_token e cloudflare_zone_id configurados"],
        ],
        widths=[4.5*cm, 12.1*cm],
    ))

    story += section("Extra 1 — AI Summary (Sumario de IA)")
    story.append(P("Depois que todos os monitores rodaram, o Cyphron consulta o Claude AI para gerar "
                   "um resumo em portugues do estado de seguranca do cliente.", BODY))
    story.append(mk_table(
        ["Tipo", "Quando", "Modelo Claude", "Input", "Output"],
        [
            ["Daily Summary", "Diario 06:00 UTC", "claude-3-5-sonnet-latest (1500 tokens)", "Alertas + deteccoes + Cloudflare 24h", "Paragrafo executivo em PT-BR"],
            ["On-demand", "Alerta HIGH/CRITICAL detectado", "claude-3-5-haiku-latest (500 tokens)", "Contexto do alerta especifico", "Analise breve do incidente"],
        ],
        widths=[2.8*cm, 3.5*cm, 4.2*cm, 3*cm, 3.1*cm],
    ))

    story += section("Extra 2 — Security Score (Nota de Seguranca)")
    story.append(P("O Security Score e calculado diariamente as 06:30 UTC com base nos ultimos 30 dias.", BODY))
    story.append(mk_table(
        ["Categoria", "Peso", "Como calcula", "100 quando...", "0 quando..."],
        [
            ["CVE",      "25%", "Base 100, -25/CRITICAL, -15/HIGH, -5/MEDIUM, -2/LOW", "Sem CVEs encontradas", "Score negativo (clamped)"],
            ["Logs",     "25%", "100=limpo, 70=HIGH, 30=CRITICAL, 95=INFO", "Zero deteccoes", "Deteccao CRITICAL ativa"],
            ["Uptime",   "20%", "99.9%=100, 99.5%=95, 99%=85, 95%=60, 90%=30", "Uptime > 99.9%", "Uptime < 90%"],
            ["SSL/Dom.", "15%", "Media dos dias restantes SSL + dominio (normalizado)", "Ambos > 60 dias", "Expirado ou < 7 dias"],
            ["Blacklist","15%", "100=limpo, 0=listado", "Nenhuma lista DNSBL", "IP em qualquer lista"],
        ],
        widths=[2.5*cm, 1.5*cm, 5.5*cm, 3.5*cm, 3.6*cm],
    ))
    story.append(sp(2))
    story.append(mk_table(
        ["Nivel", "Faixa", "Cor"],
        [
            ["Excelente", "90-100", "#22C55E (Verde)"],
            ["Bom",       "70-89",  "#0066FF (Azul)"],
            ["Atencao",   "50-69",  "#F59E0B (Ambar)"],
            ["Critico",   "0-49",   "#EF4444 (Vermelho)"],
        ],
        widths=[4*cm, 4*cm, 8.6*cm],
    ))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 6 — SISTEMA DE ALERTAS
# ══════════════════════════════════════════════════════════════════
def build_cap6(story):
    story += ch_header("6", "Sistema de Alertas e Notificacoes")

    story += section("Fluxo: Deteccao ate Resolucao")
    story.append(code(
"""
  DETECCAO                   CRIACAO                    NOTIFICACAO
  ---------                  -------                    -----------
  Monitor executa            alerta criado no            Telegram enviado
  verificacao          -->   PostgreSQL          -->     para operadores
  Condicao ruim detectada    severity: HIGH/CRITICAL     com 30s de delay
       |                          |
       v                          v
  ESCALACAO                  ACOMPANHAMENTO
  ---------                  --------------
  Alerta HIGH + 10 min  -->  Operador ve no dashboard
  ainda sem resolver    -->  Pode adicionar notas
  Escala para CRITICAL       Muda status: unread -> read

       |
       v
  AUTO-RESOLVE
  ------------
  Condicao corrigida
  Proxima verificacao OK
  status = resolved
  resolved_at = timestamp
"""
    ))

    story += section("Anti-Flapping: Evitando Tempestade de Alertas")
    story.append(P("Anti-flapping e a tecnica de evitar que um alerta seja criado e fechado repetidamente "
                   "quando um servico esta instavel (oscilando).", BODY))
    story.append(P("<b>Analogia de rede:</b> E identico a supressao de SNMP traps. No SNMP, voce configura "
                   "um threshold de ocorrencias antes de notificar. No Cyphron, antes de criar um alerta, "
                   "o sistema verifica <b>count_recent_failures()</b> — se houve mais de N falhas no "
                   "periodo recente para confirmar que nao e ruido.", BODY))
    story.append(P("<b>Auto-resolve</b> funciona como auto-recovery de link BGP: quando a condicao que "
                   "gerou o alerta desaparece (site volta, certificado renovado, IP saiu da blacklist), "
                   "o alerta e fechado automaticamente na proxima verificacao.", BODY))

    story += section("Escalacao: HIGH para CRITICAL")
    story.append(P("Se um alerta HIGH nao e resolvido em 10 minutos, ele e automaticamente escalado "
                   "para CRITICAL. Isso garante que problemas que persistem nao passem desapercebidos.", BODY))

    story += section("Notificacoes Telegram")
    story.append(P("<b>Como funciona:</b> O Bot do Telegram e configurado com um token na variavel "
                   "TELEGRAM_BOT_TOKEN. Cada operador configura seu chat_id no painel Settings. "
                   "Quando um alerta HIGH/CRITICAL e criado, o sistema faz POST para "
                   "https://api.telegram.org/bot{TOKEN}/sendMessage para cada operador com "
                   "telegram_enabled=true.", BODY))
    story.append(note_box(
        "Somente alertas HIGH e CRITICAL geram notificacao Telegram. Alertas INFO nao notificam. "
        "Voce pode silenciar as notificacoes por cliente individualmente via monitor_configs.telegram_muted."
    ))

    story += section("Tabela Completa de Tipos de Alerta")
    story.append(mk_table(
        ["Tipo de Alerta",      "Gatilho",                          "Severidade"],
        [
            ["ENDPOINT_DOWN",   "HTTP GET timeout ou erro de conexao", "HIGH -> CRITICAL"],
            ["ENDPOINT_SLOW",   "response_time > 2000ms",              "HIGH"],
            ["SSL_EXPIRING",    "Certificado SSL expira em <= 30 dias", "HIGH ou CRITICAL"],
            ["DOMAIN_EXPIRING", "Dominio expira em <= 60 dias",        "HIGH ou CRITICAL"],
            ["IP_BLACKLISTED",  "IP em qualquer lista DNSBL",           "HIGH"],
            ["CVE_FOUND",       "Nova CVE HIGH/CRITICAL detectada",     "HIGH ou CRITICAL"],
            ["SQLI_DETECTED",   "SQL injection nos logs",               "HIGH"],
            ["XSS_DETECTED",    "Cross-Site Scripting nos logs",        "HIGH"],
            ["TRAVERSAL",       "Path traversal nos logs",              "HIGH"],
            ["SSRF_DETECTED",   "SSRF nos logs",                       "HIGH"],
            ["BRUTE_FORCE",     "> 10 falhas auth em 5 min",            "CRITICAL"],
            ["RATE_SPIKE",      "Volume 3x acima do baseline 7 dias",   "HIGH"],
            ["GEO_ANOMALY",     "Requisicao de pais inesperado",        "INFO"],
            ["MALICIOUS_UA",    "User-agent de scanner (sqlmap, etc.)", "HIGH"],
        ],
        widths=[4.5*cm, 7*cm, 5.1*cm],
    ))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 7 — AMBIENTE LOCAL
# ══════════════════════════════════════════════════════════════════
def build_cap7(story):
    story += ch_header("7", "Como Tudo Roda Hoje — Ambiente Local")

    story += section("O Que Acontece ao Rodar 'docker compose up -d'")
    story.append(P("Quando voce executa este comando, o Docker Compose le o arquivo docker-compose.yml "
                   "e sobe 4 containers na ordem correta. O sufixo -d significa 'detached' — roda em background "
                   "sem travar o terminal.", BODY))
    story.append(mk_table(
        ["Ordem", "Container", "Servico", "Porta TCP", "Depende de"],
        [
            ["1", "cyphron-postgres-1", "PostgreSQL 16", "5432", "Ninguem"],
            ["2", "cyphron-redis-1",    "Redis 7",        "6379", "Ninguem"],
            ["3", "cyphron-celery-worker-1", "Celery Worker", "Nenhuma", "postgres + redis"],
            ["4", "cyphron-celery-beat-1",   "Celery Beat",  "Nenhuma", "postgres + redis"],
        ],
        widths=[1.5*cm, 4.5*cm, 3.5*cm, 2.5*cm, 4.6*cm],
    ))
    story.append(sp(2))
    story.append(info_box(
        "<b>O FastAPI e o React NAO rodam em containers no modo local.</b> Voce sobe manualmente: "
        "<br/>Backend: <font name='Courier' size='9'>cd backend &amp;&amp; uvicorn app.main:app --reload --port 8000</font>"
        "<br/>Frontend: <font name='Courier' size='9'>cd frontend &amp;&amp; npm run dev</font>"
    ))

    story += section("Portas e Servicos — Mapa de Rede Local")
    story.append(mk_table(
        ["Porta TCP", "Protocolo", "Servico", "Quem acessa", "De onde"],
        [
            ["5432", "TCP/PostgreSQL", "PostgreSQL 16",   "FastAPI + Workers Celery", "localhost"],
            ["6379", "TCP/Redis",      "Redis 7",         "FastAPI + Workers Celery", "localhost"],
            ["8000", "TCP/HTTP",       "FastAPI",         "Browser / Frontend React", "localhost"],
            ["5173", "TCP/HTTP",       "Vite Dev Server", "Browser (voce)",           "localhost"],
        ],
        widths=[2.2*cm, 3.3*cm, 3.5*cm, 4.5*cm, 3.1*cm],
    ))
    story.append(sp(2))
    story.append(note_box(
        "Em modo local, tudo fica em localhost. Nenhuma porta fica exposta para a internet. "
        "PostgreSQL e Redis escutam na interface 127.0.0.1, nao 0.0.0.0."
    ))

    story += section("Como Verificar se Tudo Esta Funcionando")
    story.append(code(
"""# Verificar containers rodando
docker compose ps

# Verificar logs em tempo real
docker compose logs -f

# Logs de um container especifico
docker logs cyphron-celery-worker-1 --tail 50 -f

# Testar API do backend
curl http://localhost:8000/api/auth/me

# Testar conexao PostgreSQL
docker exec cyphron-postgres-1 psql -U cyphron -c "SELECT count(*) FROM clients;"

# Testar Redis
docker exec cyphron-redis-1 redis-cli ping
# Resposta esperada: PONG

# Verificar health do backend
curl http://localhost:8000/health
"""
    ))
    story.append(sp(2))

    story += section("Volumes de Dados (Persistencia)")
    story.append(P("Os dados do PostgreSQL ficam num volume Docker chamado <b>pgdata</b>. "
                   "Este volume persiste mesmo quando os containers sao parados ou recriados. "
                   "Localizado em: <b>\\\\wsl$\\docker-desktop-data\\data\\docker\\volumes\\cyphron_pgdata</b> "
                   "no Windows.", BODY))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 8 — DEPLOY / PRODUCAO
# ══════════════════════════════════════════════════════════════════
def build_cap8(story):
    story += ch_header("8", "Como Colocar em Producao — Deploy")
    story.append(P("Este e o capitulo mais importante se voce quer servir clientes reais. "
                   "Siga como um runbook — cada secao e um passo a executar.", BODY))

    story += section("8.1 — Escolhendo Onde Hospedar")
    story.append(mk_table(
        ["Criterio", "VPS (Hetzner / DigitalOcean)", "Cloud Gerenciada (AWS / GCP)"],
        [
            ["Custo mensal",     "EUR 5-15 / USD 6-20",   "USD 50-200+"],
            ["Configuracao",     "Voce controla tudo",     "Gerenciada (RDS, ElastiCache)"],
            ["Escalabilidade",   "Manual (upgrade VPS)",  "Automatica, mas complexa"],
            ["Curva de aprendizado", "Baixa",             "Alta (IAM, VPC, SG, etc.)"],
            ["Para 1-5 clientes","Mais que suficiente",   "Overkill"],
            ["Backup",           "Voce configura",        "Automatico (custo extra)"],
            ["Recomendacao",     "RECOMENDADO para voces","Nao necessario agora"],
        ],
        widths=[5*cm, 5.8*cm, 5.8*cm],
    ))
    story.append(sp(3))
    story.append(info_box(
        "<b>Recomendacao:</b> Hetzner CX22 — 2 vCPU, 4GB RAM, 40GB SSD, 20TB trafego, Frankfurt. "
        "Custo: EUR 3.79/mes (~R$ 23/mes). Suporta tranquilamente 1-5 clientes com todos os servicos "
        "Docker rodando. Caso cresça, upgrade para CX32 (EUR 6.19/mes)."
    ))

    story += section("8.2 — Passo a Passo do Deploy (Runbook)")

    story.append(P("<b>PASSO 1: Criar e Configurar o VPS</b>", H4))
    story.append(code(
"""# Criar VPS no Hetzner (via painel web)
# SO: Ubuntu 22.04 LTS
# Adicionar sua chave SSH publica

# Primeiro acesso
ssh root@SEU_IP_DO_VPS

# Criar usuario nao-root
adduser cyphron
usermod -aG sudo cyphron
mkdir -p /home/cyphron/.ssh
cp ~/.ssh/authorized_keys /home/cyphron/.ssh/
chown -R cyphron:cyphron /home/cyphron/.ssh

# Instalar Docker
curl -fsSL https://get.docker.com | sh
usermod -aG docker cyphron

# Verificar
docker --version
docker compose version
"""
    ))

    story.append(P("<b>PASSO 2: Clonar o Repositorio e Configurar Variaveis</b>", H4))
    story.append(code(
"""# Mudar para usuario cyphron
su - cyphron

# Clonar o repo (ou usar git pull se ja existir)
git clone https://github.com/SEU_USUARIO/cyphron.git /home/cyphron/cyphron
cd /home/cyphron/cyphron/backend

# Criar .env de producao a partir do exemplo
cp ../.env.example .env

# Editar o .env de producao
nano .env
"""
    ))

    story.append(P("<b>Variaveis obrigatorias no .env de producao:</b>", H4))
    story.append(mk_table(
        ["Variavel", "Valor em Producao", "Onde Obter"],
        [
            ["SECRET_KEY",           "String aleatoria de 64 chars", "python3 -c \"import secrets; print(secrets.token_hex(32))\""],
            ["DATABASE_URL",         "postgresql+asyncpg://cyphron:SENHA@postgres:5432/cyphron", "Voce define a SENHA"],
            ["REDIS_URL",            "redis://redis:6379/0", "Igual — nome do container"],
            ["ANTHROPIC_API_KEY",    "sk-ant-...", "console.anthropic.com"],
            ["NVD_API_KEY",          "...", "nvd.nist.gov/developers"],
            ["TELEGRAM_BOT_TOKEN",   "...", "BotFather no Telegram"],
            ["FRONTEND_URL",         "https://seudominio.com", "Seu dominio"],
            ["BACKEND_URL",          "https://api.seudominio.com", "Seu dominio"],
        ],
        widths=[4.2*cm, 4.8*cm, 7.6*cm],
    ))

    story.append(P("<b>PASSO 3: Configurar docker-compose.prod.yml</b>", H4))
    story.append(code(
"""# Criar arquivo de producao
# A diferenca: adiciona Nginx como reverse proxy e usa .env do servidor
cat > /home/cyphron/cyphron/docker-compose.prod.yml << 'EOF'
version: '3.9'
services:
  postgres:
    image: postgres:16-alpine
    restart: always
    environment:
      POSTGRES_DB: cyphron
      POSTGRES_USER: cyphron
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    restart: always

  backend:
    build: ./backend
    restart: always
    env_file: ./backend/.env
    depends_on: [postgres, redis]
    ports: ["127.0.0.1:8000:8000"]
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000

  celery-worker:
    build: ./backend
    restart: always
    env_file: ./backend/.env
    depends_on: [postgres, redis]
    command: celery -A app.celery_app worker --loglevel=info

  celery-beat:
    build: ./backend
    restart: always
    env_file: ./backend/.env
    depends_on: [postgres, redis]
    command: celery -A app.celery_app beat --loglevel=info

  frontend:
    build: ./frontend
    restart: always
    ports: ["127.0.0.1:3000:80"]

volumes:
  pgdata:
EOF

# Subir os containers
docker compose -f docker-compose.prod.yml up -d --build
"""
    ))

    story.append(P("<b>PASSO 4: Configurar Dominio e HTTPS (Nginx + Certbot)</b>", H4))
    story.append(code(
"""# Instalar Nginx e Certbot no VPS
sudo apt install -y nginx certbot python3-certbot-nginx

# Configurar Nginx como reverse proxy
sudo nano /etc/nginx/sites-available/cyphron

# Conteudo do arquivo:
# server {
#     server_name seudominio.com www.seudominio.com;
#     location / { proxy_pass http://127.0.0.1:3000; }
#     location /api/ { proxy_pass http://127.0.0.1:8000; }
# }

# Ativar config
sudo ln -s /etc/nginx/sites-available/cyphron /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# Obter certificado SSL gratuito (Let's Encrypt)
sudo certbot --nginx -d seudominio.com -d www.seudominio.com

# Certbot configura HTTPS automaticamente e agenda renovacao
# Verificar renovacao automatica:
sudo certbot renew --dry-run
"""
    ))

    story.append(P("<b>PASSO 5: Executar Migrations do Banco</b>", H4))
    story.append(code(
"""# Executar dentro do container backend
docker exec cyphron-backend-1 alembic upgrade head

# Verificar que todas as 5 migrations foram aplicadas
docker exec cyphron-postgres-1 \\
  psql -U cyphron -c "SELECT * FROM alembic_version;"
"""
    ))

    story += section("8.3 — Seguranca do Servidor de Producao")
    story.append(mk_table(
        ["Item", "Comando / Configuracao"],
        [
            ["Firewall ufw — regras minimas",
             "ufw allow 22/tcp && ufw allow 80/tcp && ufw allow 443/tcp && ufw enable"],
            ["Bloquear acesso externo a PostgreSQL",
             "PostgreSQL escuta em 127.0.0.1 apenas (nao exposto pelo Docker externamente)"],
            ["Bloquear acesso externo a Redis",
             "Redis escuta em 127.0.0.1 apenas"],
            ["SSH hardening",
             "PermitRootLogin no | PasswordAuthentication no | Port 22 (ou porta customizada)"],
            ["Fail2ban SSH",
             "apt install fail2ban && systemctl enable fail2ban"],
            ["Senhas no .env",
             ".env com chmod 600 — nunca commitar no Git"],
            ["Backup PostgreSQL",
             "pg_dump diario via cron, armazenar em objeto Storage (Hetzner Object Storage)"],
        ],
        widths=[5.5*cm, 11.1*cm],
    ))

    story.append(sp(3))
    story.append(P("<b>Backup automatico do PostgreSQL:</b>", H4))
    story.append(code(
"""# Adicionar ao crontab do usuario cyphron
crontab -e

# Backup diario as 02:00
0 2 * * * docker exec cyphron-postgres-1 \\
  pg_dump -U cyphron cyphron | gzip > \\
  /home/cyphron/backups/cyphron_$(date +%Y%m%d).sql.gz

# Manter apenas os ultimos 30 backups
0 3 * * * find /home/cyphron/backups/ -name "*.sql.gz" -mtime +30 -delete
"""
    ))

    story += section("8.4 — Local vs Producao: O Que Muda")
    story.append(mk_table(
        ["Aspecto", "Local (hoje)", "Producao"],
        [
            ["FastAPI",        "uvicorn --reload (dev)",    "uvicorn sem --reload, em container"],
            ["Frontend",       "Vite dev server (5173)",    "Nginx servindo arquivos estaticos"],
            ["HTTPS",          "Nao (HTTP puro)",           "Obrigatorio (Let's Encrypt ou CF)"],
            ["Banco exposto",  "localhost:5432",            "Somente interno (127.0.0.1)"],
            ["SECRET_KEY",     "Chave simples dev",         "64 chars aleatorios"],
            [".env",           "Com dados reais locais",    "No servidor, chmod 600, nao no Git"],
            ["Logs",           "docker compose logs",       "Centralizado (Loki, Datadog, ou arquivo)"],
            ["Restart",        "Manual",                    "restart: always nos containers"],
            ["GeoIP DB",       "Arquivo local",             "Arquivo no volume Docker"],
        ],
        widths=[4*cm, 5*cm, 7.6*cm],
    ))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 9 — CUSTOS
# ══════════════════════════════════════════════════════════════════
def build_cap9(story):
    story += ch_header("9", "Custos Detalhados")

    story += section("Custos Fixos Mensais")
    story.append(mk_table(
        ["Servico", "Plano", "USD/mes", "BRL/mes (aprox)"],
        [
            ["VPS Hetzner CX22",      "2vCPU 4GB RAM 40GB",         "~4.00",  "~R$ 24"],
            ["Dominio (.com.br)",     "Anual / 12",                  "~0.50",  "~R$ 3"],
            ["Dominio (.com)",        "Anual / 12",                  "~1.00",  "~R$ 6"],
            ["Cloudflare Free",       "WAF basico",                  "0.00",   "R$ 0"],
            ["Let's Encrypt HTTPS",   "Gratis",                      "0.00",   "R$ 0"],
            ["MaxMind GeoIP Free",    "GeoLite2 (gratuito)",         "0.00",   "R$ 0"],
            ["NVD API Key",           "Gratis (NIST)",               "0.00",   "R$ 0"],
            ["<b>Total Fixo</b>",     "",                            "<b>~5.50</b>", "<b>~R$ 33</b>"],
        ],
        widths=[5*cm, 4*cm, 2.5*cm, 5.1*cm],
    ))

    story += section("Custos Variaveis — API da Anthropic (IA)")
    story.append(P("A IA e cobrada por tokens. 1 token ~= 0.75 palavras em portugues. "
                   "Cada chamada tem tokens de input (o que voce manda) + tokens de output (o que a IA responde).", BODY))
    story.append(mk_table(
        ["Tarefa", "Modelo", "Input tokens", "Output tokens", "Custo por chamada"],
        [
            ["Sumario diario",    "Sonnet-3.5",  "~800",   "~400",  "~$0.008"],
            ["Alerta on-demand",  "Haiku-3.5",   "~300",   "~200",  "~$0.0003"],
        ],
        widths=[3.5*cm, 3.5*cm, 3*cm, 3*cm, 3.6*cm],
    ))
    story.append(sp(3))

    story += section("Estimativa por Numero de Clientes")
    story.append(mk_table(
        ["Cenario", "Clientes", "Sumarios/mes", "Alertas/mes (estimado)", "IA/mes", "Total/mes (USD)", "Total/mes (BRL)"],
        [
            ["Inicial",  "1",  "30",  "~20",  "~$0.25",  "~$5.75",   "~R$ 35"],
            ["Crescendo","3",  "90",  "~60",  "~$0.75",  "~$6.25",   "~R$ 38"],
            ["Maduro",   "5",  "150", "~100", "~$1.25",  "~$6.75",   "~R$ 41"],
        ],
        widths=[2.5*cm, 2.5*cm, 3*cm, 4*cm, 2.5*cm, 4*cm, 4.1*cm],
    ))

    story += section("Dicas para Economizar")
    story += bullet([
        "Use Haiku para alertas on-demand e Sonnet apenas para sumarios diarios (ja implementado)",
        "Configure ANTHROPIC_MODEL_ON_DEMAND=claude-3-5-haiku-latest (mais barato)",
        "Limite tokens de output: ANTHROPIC_MODEL_ON_DEMAND usa max 500 tokens",
        "NVD API Key gratuita mas necessaria — sem chave, rate limit de 5 req/30s",
        "MaxMind GeoLite2 e gratuito para uso pessoal/comercial com registro",
        "Cloudflare Free tier suficiente para monitoramento basico",
    ])

    story += section("Sugestao de Preco por Cliente")
    story.append(mk_table(
        ["Tier", "O que inclui", "Preco sugerido/mes", "Margem estimada"],
        [
            ["Basico",      "Uptime + SSL + Domain + Blacklist",         "R$ 150-300", "~95%"],
            ["Profissional","Tudo + Log Analysis + CVE + Cloudflare",    "R$ 400-700", "~90%"],
            ["Enterprise",  "Tudo + Reports PDF + Suporte dedicado",     "R$ 800+",    "~85%"],
        ],
        widths=[3*cm, 5.5*cm, 3.5*cm, 4.6*cm],
    ))
    story.append(info_box(
        "<b>Custo de operacao e extraordinariamente baixo.</b> Com 3 clientes pagando R$ 300/mes cada "
        "(R$ 900/mes), seu custo de infraestrutura e ~R$ 38/mes. Margem bruta de ~95%."
    ))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 10 — AGENTES DE IA
# ══════════════════════════════════════════════════════════════════
def build_cap10(story):
    story += ch_header("10", "Os Agentes de IA — De Onde Vem e Como Funcionam")

    story += section("10.1 — O Que Sao os 'Agentes' de IA no Cyphron")
    story.append(info_box(
        "<b>IMPORTANTE:</b> NAO existe nenhuma IA rodando localmente no seu servidor. "
        "Voce NAO precisa de GPU. O 'cerebro' da IA fica nos servidores da Anthropic, nao nos seus."
    ))
    story.append(sp(3))
    story.append(P("<b>Analogia que voce entende:</b> E identico a consultar uma API de geolocalizacao. "
                   "Quando voce quer saber de qual pais e um IP, voce nao baixa o banco MaxMind inteiro "
                   "na memoria RAM — voce manda o IP para uma API externa e ela te devolve o pais. "
                   "Com a IA e exatamente igual: o Cyphron manda os dados do monitoramento para a API "
                   "da Anthropic, ela processa com o modelo Claude, e te devolve a analise em texto.", BODY))
    story.append(sp(3))
    story.append(P("<b>Modelo request/response:</b>", H3))
    story.append(code(
"""  Celery Worker (no seu servidor)
       |
       | Monta prompt em Python:
       | "Analise os seguintes alertas do cliente X nas ultimas 24h: ..."
       |
       | POST https://api.anthropic.com/v1/messages
       | Headers: x-api-key: sk-ant-...
       | Body: {model: "claude-3-5-sonnet-...", messages: [...]}
       |
       v
  Servidores da Anthropic (AWS us-east-1)
       |
       | Claude processa os tokens
       | Gera resposta em portugues
       |
       v
  Celery Worker recebe JSON com a resposta
       |
       | Extrai o texto da resposta
       | Salva em PostgreSQL (tabela ai_summaries)
       v
  FastAPI le do banco e retorna para o React
"""
    ))

    story += section("10.2 — Quais Tarefas Usam IA no Cyphron")
    story.append(mk_table(
        ["Tarefa", "Quando dispara", "O que manda para IA", "O que recebe", "Salvo em"],
        [
            ["Sumario diario",
             "Diario 06:00 UTC",
             "Alertas 24h + deteccoes de log + snapshots Cloudflare",
             "Paragrafo executivo do estado de seguranca",
             "ai_summaries (type=daily)"],
            ["Sumario on-demand",
             "Alerta HIGH/CRITICAL criado",
             "Contexto do alerta: tipo, severidade, IP, path, pattern",
             "Analise breve e recomendacao de acao",
             "ai_summaries (type=on_demand, alert_id=X)"],
        ],
        widths=[3*cm, 3*cm, 4.5*cm, 3*cm, 3.1*cm],
    ))

    story += section("10.3 — Como Funciona Tecnicamente")
    story.append(P("<b>Modelos configurados no config.py:</b>", H4))
    story.append(mk_table(
        ["Variavel de Config", "Valor Padrao", "Uso", "Max Tokens"],
        [
            ["ANTHROPIC_MODEL_ON_DEMAND", "claude-3-5-haiku-latest", "Alertas on-demand (rapido/barato)", "500"],
            ["ANTHROPIC_MODEL_DAILY",     "claude-3-5-sonnet-latest", "Sumarios diarios (qualidade)", "1500"],
        ],
        widths=[5*cm, 4*cm, 4.5*cm, 3.1*cm],
    ))
    story.append(sp(3))
    story.append(P("<b>O que acontece se a API da Anthropic estiver fora do ar:</b>", H4))
    story.append(P("O codigo tem tratamento gracioso: se ANTHROPIC_API_KEY estiver vazia ou a API "
                   "retornar erro, a tarefa falha silenciosamente sem derrubar outros monitores. "
                   "O campo ai_summaries simplesmente fica vazio para aquele periodo. "
                   "O resto do Cyphron continua funcionando normalmente.", BODY))

    story += section("10.4 — O Que Sao Tokens e Quanto Custa")
    story.append(P("Token e a unidade de medida de texto para modelos de IA. "
                   "Regra pratica: <b>1 token ~= 0.75 palavras em portugues</b>. "
                   "Uma frase de 10 palavras = ~13 tokens.", BODY))
    story.append(mk_table(
        ["Modelo", "Preco Input", "Preco Output", "Custo sumario diario (1 cliente)", "Custo on-demand"],
        [
            ["claude-3-5-haiku-latest",  "$0.80/1M tokens",  "$4.00/1M tokens",  "N/A (nao usado)", "~$0.0003 por alerta"],
            ["claude-3-5-sonnet-latest", "$3.00/1M tokens",  "$15.00/1M tokens", "~$0.008 por dia", "N/A"],
        ],
        widths=[4*cm, 3*cm, 3*cm, 4*cm, 2.6*cm],
    ))

    story += section("10.5 — Posso Trocar a IA no Futuro?")
    story.append(P("Sim. Como a IA e consumida via API REST, trocar de provedor requer apenas "
                   "mudar 3 coisas no codigo:", BODY))
    story += bullet([
        "Substituir a biblioteca anthropic pelo SDK do novo provedor (openai, google-generativeai, etc.)",
        "Adaptar o formato da chamada API (cada provedor tem seu schema de request/response)",
        "Atualizar as variaveis de ambiente com a nova chave API",
    ])
    story.append(P("A logica de quando chamar a IA (nos workers Celery), o que fazer com a resposta, "
                   "e onde salvar — tudo isso permanece identico.", BODY))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 11 — APIs EXTERNAS
# ══════════════════════════════════════════════════════════════════
def build_cap11(story):
    story += ch_header("11", "Como as APIs Externas se Conectam")

    story += section("NVD / NIST — Banco de CVEs")
    story.append(mk_table(
        ["Item", "Detalhe"],
        [
            ["URL base",        "https://services.nvd.nist.gov/rest/json/cves/2.0"],
            ["Autenticacao",    "Header apiKey: {NVD_API_KEY} — obtido em nvd.nist.gov/developers"],
            ["O que consulta",  "Busca CVEs pelo nome da tecnologia (ex: 'WordPress 5.9')"],
            ["Rate limit sem chave", "5 requisicoes a cada 30 segundos"],
            ["Rate limit com chave", "50 requisicoes a cada 30 segundos"],
            ["Frequencia no Cyphron","Semanal (segunda 04:00 UTC) + scan manual"],
        ],
        widths=[5*cm, 11.6*cm],
    ))

    story += section("Cloudflare — Dados de Seguranca por Cliente")
    story.append(mk_table(
        ["Item", "Detalhe"],
        [
            ["API usada",       "Cloudflare GraphQL Analytics API"],
            ["Autenticacao",    "Header Authorization: Bearer {cloudflare_token} por cliente"],
            ["Zone ID",         "cloudflare_zone_id configurado por cliente no Cyphron"],
            ["Dados puxados",   "WAF events, DDoS stats, bot scores, bandwidth — ultima 1 hora"],
            ["Frequencia",      "A cada 1 hora"],
            ["Validacao do token", "POST /api/clients/{id}/cloudflare/validate no dashboard"],
        ],
        widths=[5*cm, 11.6*cm],
    ))

    story += section("Claude AI (Anthropic) — Analise Inteligente")
    story.append(mk_table(
        ["Item", "Detalhe"],
        [
            ["URL base",        "https://api.anthropic.com/v1/messages"],
            ["Autenticacao",    "Header x-api-key: {ANTHROPIC_API_KEY}"],
            ["Biblioteca",      "anthropic (SDK oficial Python)"],
            ["Modelos usados",  "claude-3-5-haiku-latest (rapido) e claude-3-5-sonnet-latest (qualidade)"],
            ["Formato",         "JSON: {model, max_tokens, messages: [{role: user, content: texto}]}"],
            ["Output em",       "Portugues brasileiro — especificado no prompt"],
        ],
        widths=[5*cm, 11.6*cm],
    ))

    story += section("Telegram Bot — Notificacoes em Tempo Real")
    story.append(mk_table(
        ["Item", "Detalhe"],
        [
            ["Como criar o bot", "Falar com @BotFather no Telegram: /newbot -> recebe TELEGRAM_BOT_TOKEN"],
            ["Como obter chat_id", "Mandar mensagem para o bot, acessar https://api.telegram.org/bot{TOKEN}/getUpdates"],
            ["Autenticacao",    "Token no URL: https://api.telegram.org/bot{TOKEN}/sendMessage"],
            ["Onde configurar chat_id", "Painel Settings do Cyphron — cada operador configura o seu"],
            ["Quem recebe",     "Todos os operadores com telegram_enabled=true no operator_settings"],
            ["Alertas enviados", "Apenas HIGH e CRITICAL"],
        ],
        widths=[5*cm, 11.6*cm],
    ))

    story += section("MaxMind GeoLite2 — Geolocalizacao de IPs")
    story.append(mk_table(
        ["Item", "Detalhe"],
        [
            ["O que e",         "Banco de dados local (arquivo .mmdb) que mapeia IP para pais"],
            ["Gratis?",         "Sim — GeoLite2-Country e gratuito com registro em maxmind.com"],
            ["Como funciona",   "Sem chamada de API — consulta local no arquivo .mmdb via biblioteca maxminddb"],
            ["Configuracao",    "GEOIP_DB_PATH=data/GeoLite2-Country.mmdb no .env"],
            ["Uso no Cyphron",  "Detectar geo-anomalia: IP de pais inesperado nos logs"],
            ["Atualizacao",     "Recomendado: baixar arquivo atualizado mensalmente"],
        ],
        widths=[5*cm, 11.6*cm],
    ))

    story += section("SMTP — Notificacoes por Email")
    story.append(mk_table(
        ["Item", "Detalhe"],
        [
            ["Status atual",    "Configurado no .env mas nao ativo (campos vazios por padrao)"],
            ["Variaveis",       "SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD"],
            ["Exemplo Gmail",   "SMTP_HOST=smtp.gmail.com | SMTP_PORT=587 | usar App Password"],
            ["Recomendado prod","SendGrid ou Amazon SES para melhor entrega"],
        ],
        widths=[5*cm, 11.6*cm],
    ))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 12 — GLOSSARIO
# ══════════════════════════════════════════════════════════════════
def build_cap12(story):
    story += ch_header("12", "Glossario")
    story.append(P("Termos de engenharia de software que aparecem neste documento, explicados com "
                   "analogias de infraestrutura/redes.", BODY))

    GL = S("gt", fontName="Helvetica-Bold", fontSize=10, textColor=BLUE, leading=14,
           spaceBefore=7, spaceAfter=1)
    GD = S("gd", fontName="Helvetica", fontSize=9, textColor=WHITE_TXT, leading=13,
           spaceBefore=0, spaceAfter=3, leftIndent=15)

    terms = [
        ("API (Application Programming Interface)",
         "Interface padronizada para sistemas se comunicarem via HTTP/JSON. Analogia: o protocolo SNMP "
         "define como sistemas de gerenciamento se comunicam com dispositivos — a API define como o "
         "frontend se comunica com o backend."),
        ("Async / Assincrono",
         "Modo de executar operacoes sem bloquear o processo aguardando resposta. Analogia: enviar "
         "um pacote UDP sem esperar ACK — voce continua processando enquanto a resposta chega."),
        ("Broker (de mensagens)",
         "Intermediario que recebe mensagens de um produtor e entrega a um consumidor. No Cyphron, "
         "o Redis e o broker entre o FastAPI (produtor) e o Celery Worker (consumidor). Analogia: "
         "um switch com buffer de pacotes."),
        ("Cache",
         "Armazenamento temporario e rapido de dados frequentemente acessados. O Redis funciona como "
         "cache. Analogia identica ao cache de DNS do seu resolver ou tabela ARP de um switch."),
        ("Container (Docker)",
         "Ambiente isolado que empacota uma aplicacao com todas as dependencias. Analogia: namespace "
         "de rede Linux — isolado do resto do sistema mas compartilha o kernel do host."),
        ("CRUD",
         "Create, Read, Update, Delete — as 4 operacoes basicas de qualquer banco de dados. "
         "Equivalente a SNMP Set/Get/Table."),
        ("Deploy",
         "Processo de colocar uma aplicacao em funcionamento em um servidor. Equivalente a fazer "
         "push de uma configuracao para um dispositivo de rede."),
        ("Driver",
         "Biblioteca de baixo nivel que conecta o codigo ao banco de dados. asyncpg e o driver "
         "Python para PostgreSQL async. Analogia: driver de interface de rede no kernel Linux."),
        ("Endpoint",
         "URL especifica de uma API que aceita requisicoes. Ex: /api/alerts/ e um endpoint. "
         "Analogia: porta de destino em uma regra de firewall."),
        ("FastAPI",
         "Framework Python para criar APIs REST de forma rapida. E o servidor web do backend "
         "do Cyphron."),
        ("FK (Foreign Key)",
         "Chave estrangeira — campo que referencia o ID de outra tabela. Ex: alerts.client_id "
         "referencia clients.id. Garante integridade referencial. Analogia: VLAN membership "
         "de uma porta referenciando a tabela de VLANs."),
        ("Framework",
         "Conjunto de ferramentas e convencoes para construir um tipo especifico de software. "
         "FastAPI e um framework para APIs. React e um framework para UI. Analogia: o Cisco IOS "
         "e um framework para gerenciar roteadores."),
        ("Hot Reload",
         "Recarregar o servidor automaticamente ao salvar um arquivo de codigo. Usado em "
         "desenvolvimento local (uvicorn --reload). NAO ativo em producao."),
        ("JSON (JavaScript Object Notation)",
         "Formato de dados texto-baseado amplamente usado em APIs. Equivalente ao XML mas mais "
         "simples. Ex: {\"status\": \"ok\", \"uptime\": 99.9}"),
        ("JWT (JSON Web Token)",
         "Token de autenticacao assinado digitalmente. O Cyphron usa sessoes em banco (nao JWT puro)."),
        ("Migration (Alembic)",
         "Script Python que evolui o schema do banco de dados de forma versionada. Analogia: "
         "versionamento de configuracao de firewall — voce aplica 'diff de configuracao' em ordem."),
        ("ORM (Object-Relational Mapper)",
         "Camada que mapeia tabelas SQL para objetos Python. SQLAlchemy e o ORM do Cyphron. "
         "Voce escreve Python, ele gera SQL. Analogia: abstrai o protocolo de banco assim como "
         "o OpenSSL abstrai TLS."),
        ("Payload",
         "Dados uteis de uma requisicao ou resposta HTTP. O corpo do POST/PUT. Analogia: "
         "o payload de um pacote IP (excluindo headers)."),
        ("Port (porta de servico)",
         "Numero TCP/UDP que identifica o servico. Identico ao conceito de portas de rede: "
         "5432=PostgreSQL, 6379=Redis, 8000=FastAPI, 5173=Vite."),
        ("Query",
         "Consulta ao banco de dados. SELECT * FROM alerts WHERE severity = 'critical'. "
         "Analogia: filtro de pacotes por campo especifico."),
        ("Rate Limiting",
         "Limitar o numero de requisicoes por periodo. Protege a API de abuso. Analogia: "
         "politica de QoS ou policing de trafego em interface de rede."),
        ("REST (Representational State Transfer)",
         "Arquitetura de API que usa metodos HTTP (GET, POST, PUT, DELETE) sobre URLs. "
         "O Cyphron usa REST para toda comunicacao frontend-backend."),
        ("Router",
         "Componente do FastAPI que agrupa endpoints relacionados. Ex: o router de alerts "
         "contem todos os endpoints /api/alerts/*. Analogia: uma tabela de roteamento "
         "que agrupa rotas por destino."),
        ("Schema",
         "Estrutura de dados esperada (quais campos, tipos). No banco: o schema define as "
         "colunas. Na API: o schema define o JSON esperado. Analogia: template de configuracao "
         "de dispositivo."),
        ("Service (servico Python)",
         "Modulo Python com funcoes de logica de negocio reutilizaveis (ex: telegram_service.py, "
         "score_service.py). Nao confundir com servicos Docker."),
        ("Session (sessao de autenticacao)",
         "Token persistido no banco que autentica o operador. Expira em 7 dias. Analogia: "
         "cookie de sessao HTTPS ou token RADIUS."),
        ("Slug",
         "Versao URL-amigavel de um texto (ex: 'meu-cliente' de 'Meu Cliente'). Nao usado "
         "extensivamente no Cyphron mas conceito comum."),
        ("SQLAlchemy",
         "ORM Python mais popular. Permite definir tabelas como classes Python e fazer "
         "queries sem escrever SQL puro."),
        ("Stack",
         "Conjunto de tecnologias de um projeto. Stack do Cyphron: FastAPI + React + "
         "PostgreSQL + Redis + Celery + Docker."),
        ("Task (tarefa Celery)",
         "Funcao Python decorada com @celery.task que pode ser executada em background "
         "pelo Celery Worker. Ex: check_all_endpoints() e uma task."),
        ("Token (API)",
         "Credencial de autenticacao para APIs externas. Diferente de token de sessao de usuario. "
         "Ex: ANTHROPIC_API_KEY, NVD_API_KEY, cloudflare_token por cliente."),
        ("Volume (Docker)",
         "Armazenamento persistente montado dentro de um container. O volume pgdata "
         "persiste os dados do PostgreSQL entre reinicializacoes dos containers."),
        ("Webhook",
         "URL que recebe notificacoes HTTP quando um evento ocorre. Diferente de polling "
         "(consultar periodicamente). O Telegram usa POST direto, nao webhook."),
        ("Worker (Celery)",
         "Processo que executa tarefas em background. Analogia: agente do Zabbix que "
         "executa checks em segundo plano, sem bloquear o servidor principal."),
    ]

    cols = [[],[]]
    for i, (term, defn) in enumerate(terms):
        cols[i % 2].append((term, defn))

    for term, defn in terms:
        story.append(P(term, GL))
        story.append(P(defn, GD))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  CAP 13 — FAQ
# ══════════════════════════════════════════════════════════════════
def build_cap13(story):
    story += ch_header("13", "Perguntas Frequentes")

    QS = S("qs", fontName="Helvetica-Bold", fontSize=11, textColor=YELLOW, leading=15,
           spaceBefore=10, spaceAfter=3)
    AS = S("as", fontName="Helvetica", fontSize=10, textColor=WHITE_TXT, leading=14,
           spaceBefore=0, spaceAfter=6, leftIndent=15, alignment=TA_JUSTIFY)

    faq = [
        ("1. Se meu computador desligar, perco todos os dados?",
         "NAO. Os dados do PostgreSQL ficam no volume Docker 'pgdata', que persiste no disco. "
         "Quando voce ligar de volta e rodar 'docker compose up -d', tudo volta exatamente "
         "como estava. Redis perde as tarefas em fila (se houver), mas os dados permanentes "
         "ficam no PostgreSQL."),
        ("2. Como faco backup dos dados?",
         "Execute: docker exec cyphron-postgres-1 pg_dump -U cyphron cyphron > backup.sql\n"
         "Em producao, configure o crontab com pg_dump diario conforme mostrado no Cap. 8. "
         "O arquivo .sql pode restaurar o banco completo em qualquer PostgreSQL."),
        ("3. Se um monitor travar, os outros continuam rodando?",
         "SIM. Cada monitor e uma task independente no Celery. Se o check de SSL falhar com "
         "excecao, isso nao afeta o check de uptime ou o scan CVE. O Celery isola cada task. "
         "Para verificar erros: docker logs cyphron-celery-worker-1 --tail 100"),
        ("4. Como adiciono um novo cliente?",
         "No painel Clients: clique em 'Novo Cliente', preencha nome, email, adicione dominios "
         "e URLs de endpoints. O Cyphron comeca a monitorar automaticamente no proximo ciclo. "
         "Via API: POST /api/clients/ com o JSON do cliente."),
        ("5. Como atualizo o sistema quando tiver novas features?",
         "Local: git pull; docker compose up -d --build\n"
         "Producao: git pull no servidor, docker compose -f docker-compose.prod.yml up -d --build, "
         "depois docker exec backend-container alembic upgrade head (se houver novas migrations)."),
        ("6. O Redis guarda dados permanentes ou so temporarios?",
         "So temporarios. Redis armazena a FILA de tarefas Celery e os resultados das tarefas "
         "recentes. Todos os dados permanentes (alertas, resultados de monitores, scores) ficam "
         "no PostgreSQL. Se o Redis reiniciar, perde apenas tarefas que estavam na fila aguardando."),
        ("7. Se o Redis cair, o que acontece?",
         "Os Celery Workers param de receber novos trabalhos. Monitores programados pelo Beat param. "
         "O FastAPI continua funcionando — voce ve o dashboard normalmente, mas dados novos nao sao "
         "coletados. Para resolver: docker compose restart redis"),
        ("8. Consigo ver os logs do que esta acontecendo em tempo real?",
         "Sim. Use: docker compose logs -f  (todos os containers)\n"
         "Ou especifico: docker logs cyphron-celery-worker-1 -f\n"
         "Para ver o que o Celery Beat esta agendando: docker logs cyphron-celery-beat-1 -f"),
        ("9. Como sei se a IA (Claude) esta funcionando corretamente?",
         "Verifique a tabela ai_summaries: se a coluna 'content' esta preenchida apos 06:00 UTC, "
         "a IA esta funcionando. No dashboard, o card 'AI Summary' exibe o texto gerado. "
         "Se aparecer vazio ou erro, verifique ANTHROPIC_API_KEY no .env e os logs do worker."),
        ("10. Quanto de espaco em disco o banco vai usar com 5 clientes?",
         "Estimativa conservadora para 90 dias de dados:\n"
         "- access_logs: ~500MB por cliente ativo com muitos logs\n"
         "- monitor_results: ~50MB total\n"
         "- alerts, summaries, scores: ~10MB\n"
         "Total estimado: 2-3GB para 5 clientes. O Hetzner CX22 tem 40GB SSD — mais que suficiente."),
        ("11. Os agentes de IA rodam no meu servidor? Preciso de GPU?",
         "NAO e NAO. O processamento de IA acontece nos servidores da Anthropic (AWS), nao nos seus. "
         "Voce so faz chamadas HTTP para a API deles. Nao precisa de GPU, nao precisa de Ollama, "
         "nao precisa de nada especial. Um VPS com 2GB RAM e mais que suficiente."),
        ("12. Se a API da Anthropic cair, o resto do Cyphron continua funcionando?",
         "SIM. A IA e um servico adicional, nao critico. Se a API cair, os sumarios de IA ficam "
         "vazios para aquele periodo, mas todos os monitores continuam rodando, alertas continuam "
         "sendo criados, Telegram continua enviando notificacoes, e o dashboard continua funcionando "
         "normalmente. O codigo trata a falha da API graciosamente."),
    ]

    for q, a in faq:
        story.append(P(q, QS))
        for line in a.split('\n'):
            if line.strip():
                story.append(P(line, AS))
    story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════
def main():
    output = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "cyphron_guia_arquitetura.pdf")

    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=2.8*cm, bottomMargin=2.5*cm,
        title="Cyphron — Guia de Arquitetura para Operadores",
        author="Cyphron Team",
        subject="Arquitetura do sistema Cyphron — uso interno",
    )

    story = []

    build_cover(story)
    build_toc(story)
    build_cap1(story)
    build_cap2(story)
    build_cap3(story)
    build_cap4(story)
    build_cap5(story)
    build_cap6(story)
    build_cap7(story)
    build_cap8(story)
    build_cap9(story)
    build_cap10(story)
    build_cap11(story)
    build_cap12(story)
    build_cap13(story)

    doc.build(story,
              onFirstPage=draw_cover,
              onLaterPages=draw_page)

    print(f"\nPDF gerado com sucesso: {output}\n")


if __name__ == "__main__":
    main()
