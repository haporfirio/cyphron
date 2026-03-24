"""
Gera o PDF profissional do Manual do Operador — Cyphron AIOps
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable,
)
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

# ── Colors ──────────────────────────────────────────────────
NAVY = HexColor("#0A1024")
BLUE = HexColor("#0066FF")
DARK_BG = HexColor("#0F1629")
CARD_BG = HexColor("#1A2238")
LIGHT_TEXT = HexColor("#E2E8F0")
MUTED_TEXT = HexColor("#94A3B8")
GREEN = HexColor("#22C55E")
AMBER = HexColor("#F59E0B")
RED = HexColor("#EF4444")
GRAY = HexColor("#64748B")
TABLE_HEADER_BG = HexColor("#1E293B")
TABLE_ROW_BG = HexColor("#0F172A")
TABLE_ALT_BG = HexColor("#1A2238")
TABLE_BORDER = HexColor("#334155")
WHITE = white

# ── Page Setup ──────────────────────────────────────────────
PAGE_W, PAGE_H = A4
MARGIN = 2 * cm


def draw_background(c, doc):
    """Dark background on every page."""
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=True, stroke=False)
    # Footer
    c.setFillColor(MUTED_TEXT)
    c.setFont("Helvetica", 8)
    c.drawString(MARGIN, 12 * mm, "Manual do Operador — Cyphron AIOps v1.0")
    c.drawRightString(PAGE_W - MARGIN, 12 * mm, f"Pagina {doc.page}")
    # Top accent line
    c.setStrokeColor(BLUE)
    c.setLineWidth(2)
    c.line(MARGIN, PAGE_H - MARGIN + 5 * mm, PAGE_W - MARGIN, PAGE_H - MARGIN + 5 * mm)
    c.restoreState()


def draw_cover(c, doc):
    """Cover page."""
    c.saveState()
    # Full dark background
    c.setFillColor(NAVY)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=True, stroke=False)

    # Accent stripe
    c.setFillColor(BLUE)
    c.rect(0, PAGE_H * 0.42, PAGE_W, 4 * mm, fill=True, stroke=False)

    # Logo / brand area
    c.setFillColor(BLUE)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(MARGIN, PAGE_H - 3 * cm, "CYPHRON")

    # Title
    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 38)
    c.drawString(MARGIN, PAGE_H * 0.55, "Manual do")
    c.drawString(MARGIN, PAGE_H * 0.55 - 46, "Operador")

    # Subtitle
    c.setFillColor(BLUE)
    c.setFont("Helvetica", 16)
    c.drawString(MARGIN, PAGE_H * 0.42 - 2 * cm, "AIOps — Monitoramento Continuo com IA")

    # Version info
    c.setFillColor(MUTED_TEXT)
    c.setFont("Helvetica", 11)
    c.drawString(MARGIN, 4 * cm, "Versao 1.0  |  Marco 2026")
    c.drawString(MARGIN, 4 * cm - 16, "Documento interno — uso exclusivo dos operadores")

    c.restoreState()


# ── Styles ──────────────────────────────────────────────────
def make_styles():
    s = {}
    s["h1"] = ParagraphStyle(
        "H1", fontName="Helvetica-Bold", fontSize=22, leading=28,
        textColor=WHITE, spaceBefore=24, spaceAfter=12,
    )
    s["h2"] = ParagraphStyle(
        "H2", fontName="Helvetica-Bold", fontSize=16, leading=22,
        textColor=BLUE, spaceBefore=20, spaceAfter=8,
    )
    s["h3"] = ParagraphStyle(
        "H3", fontName="Helvetica-Bold", fontSize=12, leading=16,
        textColor=LIGHT_TEXT, spaceBefore=14, spaceAfter=6,
    )
    s["body"] = ParagraphStyle(
        "Body", fontName="Helvetica", fontSize=10, leading=15,
        textColor=LIGHT_TEXT, spaceBefore=4, spaceAfter=4,
        alignment=TA_JUSTIFY,
    )
    s["bullet"] = ParagraphStyle(
        "Bullet", fontName="Helvetica", fontSize=10, leading=15,
        textColor=LIGHT_TEXT, spaceBefore=2, spaceAfter=2,
        leftIndent=12, bulletIndent=0,
    )
    s["code"] = ParagraphStyle(
        "Code", fontName="Courier", fontSize=9, leading=13,
        textColor=GREEN, spaceBefore=6, spaceAfter=6,
        leftIndent=12, backColor=DARK_BG,
    )
    s["note"] = ParagraphStyle(
        "Note", fontName="Helvetica-Oblique", fontSize=9.5, leading=14,
        textColor=AMBER, spaceBefore=6, spaceAfter=6,
        leftIndent=12,
    )
    s["toc"] = ParagraphStyle(
        "TOC", fontName="Helvetica", fontSize=12, leading=22,
        textColor=LIGHT_TEXT, spaceBefore=2, spaceAfter=2,
        leftIndent=8,
    )
    s["toc_num"] = ParagraphStyle(
        "TOCNum", fontName="Helvetica-Bold", fontSize=12, leading=22,
        textColor=BLUE, spaceBefore=2, spaceAfter=2,
    )
    return s


def make_table(headers, rows, col_widths=None):
    """Create a styled dark-theme table."""
    data = [headers] + rows
    if col_widths is None:
        avail = PAGE_W - 2 * MARGIN
        col_widths = [avail / len(headers)] * len(headers)

    # Wrap cell text in Paragraphs
    header_style = ParagraphStyle("TH", fontName="Helvetica-Bold", fontSize=9,
                                  leading=12, textColor=WHITE)
    cell_style = ParagraphStyle("TD", fontName="Helvetica", fontSize=9,
                                leading=12, textColor=LIGHT_TEXT)

    formatted = []
    for i, row in enumerate(data):
        fmt_row = []
        for cell in row:
            st = header_style if i == 0 else cell_style
            fmt_row.append(Paragraph(str(cell), st))
        formatted.append(fmt_row)

    t = Table(formatted, colWidths=col_widths, repeatRows=1)

    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, TABLE_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]
    # Alternating row colors
    for i in range(1, len(data)):
        bg = TABLE_ROW_BG if i % 2 == 1 else TABLE_ALT_BG
        style_cmds.append(("BACKGROUND", (0, i), (-1, i), bg))

    t.setStyle(TableStyle(style_cmds))
    return t


def hr():
    return HRFlowable(width="100%", thickness=0.5, color=TABLE_BORDER,
                      spaceBefore=8, spaceAfter=8)


def build_pdf():
    output_path = os.path.join(os.path.dirname(__file__), "manual-operador.pdf")

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN + 5 * mm, bottomMargin=MARGIN,
    )

    S = make_styles()
    story = []
    avail = PAGE_W - 2 * MARGIN

    # ── COVER (handled by onFirstPage callback) ──
    story.append(Spacer(1, 1))
    story.append(PageBreak())

    # ── TABLE OF CONTENTS ──
    story.append(Paragraph("Sumario", S["h1"]))
    story.append(Spacer(1, 6))
    toc_items = [
        ("1", "Primeiro Acesso"),
        ("2", "Gerenciamento de Clientes"),
        ("3", "Dashboard"),
        ("4", "Central de Alertas"),
        ("5", "Monitors Ativos e Frequencias"),
        ("6", "Configuracoes por Cliente"),
        ("7", "Relatorios e Security Score"),
        ("8", "Configuracoes do Operador"),
        ("9", "Troubleshooting"),
    ]
    for num, title in toc_items:
        story.append(Paragraph(
            f'<font color="#0066FF"><b>{num}.</b></font>  {title}', S["toc"]
        ))
    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 1: Primeiro Acesso
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("1. Primeiro Acesso", S["h1"]))
    story.append(hr())

    story.append(Paragraph("1.1 Criando a conta de operador", S["h2"]))
    story.append(Paragraph(
        "Na primeira vez que o sistema e instalado, as contas de operador "
        "precisam ser criadas via terminal:", S["body"]
    ))
    story.append(Paragraph("cd backend<br/>python -m seeds.seed_operators", S["code"]))
    story.append(Paragraph("Esse comando cria dois operadores pre-configurados:", S["body"]))

    story.append(make_table(
        ["Operador", "Email", "Senha"],
        [
            ["Henrique", "henrique@cyphron.com", "CyphronAdmin1!"],
            ["Igor", "igor@cyphron.com", "CyphronAdmin2!"],
        ],
        [avail * 0.2, avail * 0.4, avail * 0.4],
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph("Importante: Troque as senhas padrao na primeira oportunidade.", S["note"]))

    story.append(Paragraph("1.2 Fazendo login", S["h2"]))
    story.append(Paragraph("1. Abra o navegador e acesse <b>http://localhost:5173</b>", S["bullet"]))
    story.append(Paragraph("2. Digite seu <b>email</b> e <b>senha</b>", S["bullet"]))
    story.append(Paragraph("3. Clique em <b>Entrar</b>", S["bullet"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "A sessao dura <b>7 dias</b> e se renova automaticamente a cada acesso. "
        "Se voce usar o sistema pelo menos uma vez por semana, nunca vai precisar "
        "fazer login de novo.", S["body"]
    ))
    story.append(Paragraph(
        "<b>Limite de tentativas:</b> 5 tentativas a cada 15 minutos. "
        "Se errar a senha 5 vezes, aguarde 15 minutos.", S["body"]
    ))

    story.append(Paragraph("1.3 Fazendo logout", S["h2"]))
    story.append(Paragraph(
        "Clique no icone de saida no canto superior direito de qualquer pagina. "
        "A sessao e encerrada imediatamente.", S["body"]
    ))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 2: Gerenciamento de Clientes
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("2. Gerenciamento de Clientes", S["h1"]))
    story.append(hr())

    story.append(Paragraph("2.1 Adicionando um cliente", S["h2"]))
    story.append(Paragraph("1. Acesse a pagina <b>Clientes</b> no menu lateral", S["bullet"]))
    story.append(Paragraph("2. Clique em <b>Novo Cliente</b>", S["bullet"]))
    story.append(Paragraph("3. Preencha os campos:", S["bullet"]))

    story.append(make_table(
        ["Campo", "Obrigatorio", "Exemplo"],
        [
            ["Nome da empresa", "Sim", "Loja Virtual ABC"],
            ["Email de contato", "Sim", "contato@lojaabc.com.br"],
            ["Dominios", "Sim (minimo 1)", "lojaabc.com.br"],
            ["Endpoints", "Sim (minimo 1)", "https://lojaabc.com.br"],
        ],
        [avail * 0.3, avail * 0.25, avail * 0.45],
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<b>Dominio</b> = o nome do site (ex: lojaabc.com.br). "
        "Usado para verificar SSL e expiracao de dominio.", S["body"]
    ))
    story.append(Paragraph(
        "<b>Endpoint</b> = a URL completa monitorada para uptime "
        "(ex: https://lojaabc.com.br ou https://lojaabc.com.br/api/health).", S["body"]
    ))
    story.append(Paragraph(
        '4. Use os botoes <b>"+ Adicionar Dominio"</b> e <b>"+ Adicionar Endpoint"</b> '
        "para incluir mais de um", S["bullet"]
    ))
    story.append(Paragraph("5. Clique em <b>Salvar</b>", S["bullet"]))
    story.append(Paragraph(
        "O nome do cliente deve ser unico. Se ja existir um cliente com o mesmo nome, "
        "o sistema mostrara um erro.", S["note"]
    ))

    story.append(Paragraph("2.2 Editando um cliente", S["h2"]))
    story.append(Paragraph("1. Na lista de clientes, clique no cliente que deseja editar", S["bullet"]))
    story.append(Paragraph("2. Modifique os campos desejados", S["bullet"]))
    story.append(Paragraph("3. Clique em <b>Salvar</b>", S["bullet"]))
    story.append(Paragraph(
        "Na edicao, voce tambem tem acesso a configuracoes avancadas (ver secao 6).", S["body"]
    ))

    story.append(Paragraph("2.3 Removendo um cliente", S["h2"]))
    story.append(Paragraph("1. Na pagina de edicao do cliente, clique em <b>Excluir Cliente</b>", S["bullet"]))
    story.append(Paragraph("2. O sistema pede confirmacao: <b>digite o nome exato do cliente</b>", S["bullet"]))
    story.append(Paragraph("3. Confirme a exclusao", S["bullet"]))
    story.append(Paragraph(
        "Atencao: Essa acao e irreversivel. Todos os dados associados serao removidos: "
        "dominios, endpoints, alertas, relatorios e historico de monitoramento.", S["note"]
    ))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 3: Dashboard
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("3. Dashboard", S["h1"]))
    story.append(hr())
    story.append(Paragraph(
        "O dashboard e a tela principal do Cyphron. Ele mostra todos os seus clientes "
        "em uma lista de cards.", S["body"]
    ))

    story.append(Paragraph("3.1 Card colapsado (visao resumida)", S["h2"]))
    story.append(Paragraph(
        "Cada cliente aparece como uma linha compacta com os seguintes indicadores:", S["body"]
    ))
    story.append(make_table(
        ["Indicador", "O que mostra", "Exemplo"],
        [
            ["Score", "Nota geral de seguranca (0-100)", "85"],
            ["Uptime", "Porcentagem de disponibilidade", "99.5%"],
            ["SSL", "Dias restantes ate o certificado expirar", "45d"],
            ["Dominio", "Dias restantes ate o registro expirar", "128d"],
            ["DNSBL", "Se o IP esta em alguma blacklist", "Limpo"],
            ["CVEs", "Quantidade de vulnerabilidades encontradas", "0 CVEs"],
        ],
        [avail * 0.15, avail * 0.5, avail * 0.35],
    ))
    story.append(Paragraph("Clique no card para expandir e ver os detalhes.", S["body"]))

    story.append(Paragraph("3.2 Card expandido (visao detalhada)", S["h2"]))

    story.append(Paragraph("Security Score Card", S["h3"]))
    story.append(Paragraph(
        "Nota geral (0-100) com nivel descritivo, barras de progresso por categoria "
        "(CVE, Logs, Uptime, SSL/Dominio, Blacklist) e penalidades ativas.", S["body"]
    ))

    story.append(Paragraph("Grid de Monitors (4 cards)", S["h3"]))
    story.append(make_table(
        ["Monitor", "Mostra"],
        [
            ["Uptime", "Porcentagem + tempo medio de resposta (ms) + sparkline 24h"],
            ["Certificado SSL", "Dias restantes + data de expiracao + emissor"],
            ["Dominio", "Dias restantes + data de expiracao + registrador"],
            ["Blacklist (DNSBL)", '"Limpo" ou "Listado" + quantidade de listas verificadas'],
        ],
        [avail * 0.25, avail * 0.75],
    ))
    story.append(Paragraph(
        "<b>Sparkline:</b> grafico de linha mostrando o response time nas ultimas 24 horas. "
        "Passe o mouse para ver o valor exato em cada ponto.", S["body"]
    ))

    story.append(Paragraph("Blocos adicionais", S["h3"]))
    story.append(Paragraph(
        "<b>Vulnerabilidades (CVE):</b> Quantidade de CVEs por severidade, tecnologias detectadas, "
        "lista com links para o NVD e botao para forcar scan manual.", S["body"]
    ))
    story.append(Paragraph(
        "<b>Analise de Logs (se configurado):</b> Sparkline de volume de requisicoes, "
        "baseline de 7 dias, deteccoes recentes de ataques/anomalias.", S["body"]
    ))
    story.append(Paragraph(
        "<b>Cloudflare (se configurado):</b> Eventos WAF, ataques DDoS mitigados, "
        "distribuicao de bots e taxa de cache.", S["body"]
    ))
    story.append(Paragraph(
        "<b>Resumo AI:</b> Resumo diario gerado automaticamente cobrindo alertas, "
        "deteccoes e eventos Cloudflare das ultimas 24h.", S["body"]
    ))
    story.append(Paragraph(
        "<b>Alertas Recentes:</b> Ultimos 3 alertas do cliente com severidade e horario.", S["body"]
    ))

    story.append(Paragraph("3.3 Cores dos indicadores", S["h2"]))
    story.append(Paragraph(
        "O sistema usa um codigo de cores consistente em todos os indicadores:", S["body"]
    ))
    story.append(make_table(
        ["Cor", "Significado", "Quando aparece"],
        [
            ["Verde", "Tudo normal", "Metricas dentro dos limites saudaveis"],
            ["Amarelo", "Atencao", "Valores se aproximando dos limites"],
            ["Vermelho", "Critico", "Valores fora dos limites aceitaveis"],
            ["Cinza", "Pendente", "Ainda sem dados coletados"],
        ],
        [avail * 0.15, avail * 0.2, avail * 0.65],
    ))

    story.append(Paragraph("Thresholds por indicador", S["h3"]))

    story.append(Paragraph("<b>Uptime (tempo de resposta)</b>", S["body"]))
    story.append(make_table(
        ["Cor", "Condicao"],
        [["Verde", "Menos de 500ms"], ["Amarelo", "500ms a 2000ms"], ["Vermelho", "Mais de 2000ms ou site fora do ar"]],
        [avail * 0.2, avail * 0.8],
    ))

    story.append(Paragraph("<b>Certificado SSL</b>", S["body"]))
    story.append(make_table(
        ["Cor", "Condicao"],
        [["Verde", "Mais de 30 dias para expirar"], ["Amarelo", "Entre 14 e 30 dias"], ["Vermelho", "Menos de 14 dias ou expirado"]],
        [avail * 0.2, avail * 0.8],
    ))

    story.append(Paragraph("<b>Dominio</b>", S["body"]))
    story.append(make_table(
        ["Cor", "Condicao"],
        [["Verde", "Mais de 60 dias para expirar"], ["Amarelo", "Entre 14 e 60 dias"], ["Vermelho", "Menos de 14 dias ou expirado"]],
        [avail * 0.2, avail * 0.8],
    ))

    story.append(Paragraph("<b>Blacklist</b>", S["body"]))
    story.append(make_table(
        ["Cor", "Condicao"],
        [["Verde", "IP limpo em todas as listas"], ["Vermelho", "IP detectado em qualquer lista"]],
        [avail * 0.2, avail * 0.8],
    ))

    story.append(Paragraph("<b>Security Score</b>", S["body"]))
    story.append(make_table(
        ["Cor", "Nivel", "Faixa"],
        [["Vermelho", "Critico", "0-49"], ["Amarelo", "Atencao", "50-69"], ["Azul", "Bom", "70-89"], ["Verde", "Excelente", "90-100"]],
        [avail * 0.2, avail * 0.3, avail * 0.5],
    ))

    story.append(Paragraph("3.4 Atualizacao dos dados", S["h2"]))
    story.append(Paragraph(
        "O dashboard atualiza automaticamente a cada <b>60 segundos</b>. "
        "Nao e necessario recarregar a pagina manualmente.", S["body"]
    ))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 4: Central de Alertas
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("4. Central de Alertas", S["h1"]))
    story.append(hr())

    story.append(Paragraph("4.1 Niveis de severidade", S["h2"]))
    story.append(make_table(
        ["Nivel", "Quando", "Telegram"],
        [
            ["CRITICAL", "Site fora do ar ha mais de 10min, SSL expirando em menos de 7 dias, brute force", "Sim"],
            ["HIGH", "Site lento, SSL expirando em menos de 30 dias, IP em blacklist, ataques detectados", "Sim"],
            ["INFO", "Pico de trafego, geolocalizacao incomum", "Nao"],
        ],
        [avail * 0.15, avail * 0.65, avail * 0.2],
    ))

    story.append(Paragraph("4.2 Escalacao automatica", S["h2"]))
    story.append(Paragraph(
        "Se um endpoint cai e <b>nao volta em 10 minutos</b>, o alerta sobe "
        "automaticamente de HIGH para CRITICAL.", S["body"]
    ))
    story.append(Paragraph(
        "Se o mesmo endpoint apresenta <b>3 ou mais quedas em 10 minutos</b> (flapping), "
        'o sistema agrupa tudo em um unico alerta marcado como "instavel" — em vez de '
        "criar dezenas de alertas repetidos.", S["body"]
    ))

    story.append(Paragraph("4.3 Auto-resolucao", S["h2"]))
    story.append(Paragraph(
        "Quando um problema e corrigido (ex: site volta ao ar, IP sai da blacklist), "
        "o sistema marca o alerta como <b>resolvido automaticamente</b>.", S["body"]
    ))

    story.append(Paragraph("4.4 Filtros disponiveis", S["h2"]))
    story.append(Paragraph("<b>Cliente:</b> Aba por cliente no topo", S["bullet"]))
    story.append(Paragraph("<b>Severidade:</b> Todas, Critico, Alto, Info", S["bullet"]))
    story.append(Paragraph("<b>Tipo:</b> Uptime, SSL, Dominio, Blacklist, CVE, Log (SQLi, XSS, brute force, etc.)", S["bullet"]))
    story.append(Paragraph("<b>Status:</b> Todos ou Nao lidos", S["bullet"]))

    story.append(Paragraph("4.5 Acoes do operador", S["h2"]))
    story.append(Paragraph("<b>Marcar como lido</b> — clique no alerta para abri-lo (marcado automaticamente)", S["bullet"]))
    story.append(Paragraph("<b>Resolver manualmente</b> — mude o status para \"Resolvido\"", S["bullet"]))
    story.append(Paragraph("<b>Adicionar notas</b> — campo de texto livre para registrar acoes tomadas", S["bullet"]))

    story.append(Paragraph("4.6 Badge de alertas", S["h2"]))
    story.append(Paragraph(
        "O menu lateral mostra um <b>badge vermelho</b> com a quantidade de alertas nao lidos. "
        "Esse numero atualiza automaticamente.", S["body"]
    ))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 5: Monitors
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("5. Monitors Ativos e Frequencias", S["h1"]))
    story.append(hr())
    story.append(Paragraph(
        "O Cyphron executa 11 tarefas automaticas em segundo plano:", S["body"]
    ))

    story.append(make_table(
        ["Monitor", "Frequencia", "O que faz"],
        [
            ["Uptime", "A cada 3 min*", "Verifica endpoints e mede response time"],
            ["Blacklist", "A cada 1 hora*", "Consulta ~15 DNSBLs (Spamhaus, Barracuda, etc.)"],
            ["SSL", "Diario 03:00 UTC", "Verifica dias restantes do certificado"],
            ["Dominio", "Diario 03:30 UTC", "Verifica dias restantes do registro"],
            ["Pico de trafego", "A cada 5 min", "Compara volume atual vs media de 7 dias"],
            ["Brute force", "A cada 5 min", "Detecta IPs com muitas tentativas falhadas"],
            ["CVE Scan", "Semanal (seg 04:00)", "Busca vulnerabilidades conhecidas no NVD"],
            ["Cloudflare", "A cada 1 hora", "Puxa WAF, DDoS, bots e cache"],
            ["Resumo AI", "Diario 06:00 UTC", "Gera resumo em linguagem natural"],
            ["Score", "Diario 06:30 UTC", "Calcula nota de seguranca (0-100)"],
            ["Limpeza", "Diario 03:00 UTC", "Remove logs com mais de 90 dias"],
        ],
        [avail * 0.17, avail * 0.22, avail * 0.61],
    ))
    story.append(Paragraph("* Frequencia configuravel por cliente (ver secao 6).", S["note"]))

    story.append(Paragraph("5.1 Deteccoes de ataques nos logs", S["h2"]))
    story.append(Paragraph(
        "Quando o cliente envia logs de acesso (via API key), o sistema analisa cada "
        "entrada e detecta:", S["body"]
    ))
    story.append(make_table(
        ["Tipo de ataque", "Severidade"],
        [
            ["SQL Injection (SQLi)", "HIGH"],
            ["Cross-Site Scripting (XSS)", "HIGH"],
            ["Path Traversal / Fuzzing", "HIGH"],
            ["SSRF (Server-Side Request Forgery)", "HIGH"],
            ["Brute Force", "CRITICAL"],
            ["Pico de trafego", "INFO"],
            ["Geolocalizacao suspeita", "INFO"],
            ["User-agent malicioso", "INFO"],
        ],
        [avail * 0.55, avail * 0.45],
    ))

    story.append(Paragraph("5.2 Triggers manuais", S["h2"]))
    story.append(Paragraph(
        '<b>CVE Scan:</b> Botao "Forcar Scan" no card expandido do cliente', S["bullet"]
    ))
    story.append(Paragraph(
        '<b>Resumo AI:</b> Botao "Gerar Resumo" no card expandido do cliente', S["bullet"]
    ))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 6: Configuracoes por Cliente
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("6. Configuracoes por Cliente", S["h1"]))
    story.append(hr())
    story.append(Paragraph(
        "Ao <b>editar</b> um cliente, voce tem acesso a configuracoes avancadas:", S["body"]
    ))

    story.append(Paragraph("6.1 Frequencia de monitoramento", S["h2"]))
    story.append(make_table(
        ["Configuracao", "Opcoes", "Padrao"],
        [
            ["Intervalo de uptime", "1, 2, 3 ou 5 minutos", "3 minutos"],
            ["Intervalo de blacklist", "30, 60, 120 ou 240 minutos", "60 minutos"],
            ["SSL e Dominio", "Fixo: diario as 03:00 UTC", "—"],
        ],
        [avail * 0.35, avail * 0.4, avail * 0.25],
    ))

    story.append(Paragraph("6.2 Telegram", S["h2"]))
    story.append(Paragraph(
        "<b>Silenciar Telegram:</b> Desativa notificacoes Telegram para este cliente "
        "especifico. Os alertas continuam aparecendo no dashboard normalmente. "
        "Util quando o cliente esta em manutencao programada.", S["body"]
    ))

    story.append(Paragraph("6.3 API Key (ingestao de logs)", S["h2"]))
    story.append(Paragraph("Para que o sistema analise logs de acesso do cliente:", S["body"]))
    story.append(Paragraph("1. Na edicao do cliente, va ate <b>API Key</b>", S["bullet"]))
    story.append(Paragraph("2. Clique em <b>Gerar API Key</b>", S["bullet"]))
    story.append(Paragraph("3. Copie a chave gerada (64 caracteres)", S["bullet"]))
    story.append(Paragraph("4. Configure o servidor do cliente para enviar logs via POST:", S["bullet"]))
    story.append(Paragraph(
        "POST /api/logs/ingest<br/>"
        "Header: X-Api-Key: {chave_gerada}<br/>"
        "Body: logs formato nginx/Apache combined ou Cloudflare JSON", S["code"]
    ))
    story.append(Paragraph(
        "<b>Regenerar chave:</b> Invalida a chave anterior imediatamente. "
        "<b>Sem chave:</b> A secao de analise de logs nao aparece no dashboard.", S["body"]
    ))

    story.append(Paragraph("6.4 Paises esperados", S["h2"]))
    story.append(Paragraph(
        "Define de quais paises os acessos sao considerados normais. Selecione os paises "
        "na lista (ex: BR, PT, US). Acessos de paises fora da lista geram alertas de "
        "<b>geolocalizacao suspeita</b>. Se nenhum pais for selecionado, a deteccao "
        "geografica fica desativada.", S["body"]
    ))

    story.append(Paragraph("6.5 Cloudflare", S["h2"]))
    story.append(Paragraph("1. Gere um token na conta Cloudflare do cliente com permissoes:", S["bullet"]))
    story.append(Paragraph("   Zone:Read, Zone.Analytics:Read, Zone.Firewall Services:Read", S["code"]))
    story.append(Paragraph("2. Cole o token no campo <b>Cloudflare Token</b>", S["bullet"]))
    story.append(Paragraph("3. O sistema valida automaticamente", S["bullet"]))
    story.append(Paragraph('4. Se valido: mostra badge "Conectado" e puxa dados a cada hora', S["bullet"]))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 7: Relatorios e Security Score
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("7. Relatorios e Security Score", S["h1"]))
    story.append(hr())

    story.append(Paragraph("7.1 Security Score (0-100)", S["h2"]))
    story.append(Paragraph(
        "O score e calculado diariamente com base em 5 categorias:", S["body"]
    ))
    story.append(make_table(
        ["Categoria", "Peso", "O que mede"],
        [
            ["Vulnerabilidades (CVE)", "25%", "Quantidade e severidade de CVEs"],
            ["Analise de Logs", "25%", "Deteccoes de ataques e anomalias"],
            ["Uptime", "20%", "Porcentagem de disponibilidade (30 dias)"],
            ["SSL e Dominio", "15%", "Dias restantes para expiracao"],
            ["Blacklist", "15%", "Se o IP esta em lista de bloqueio"],
        ],
        [avail * 0.3, avail * 0.1, avail * 0.6],
    ))

    story.append(Paragraph("<b>Penalidades adicionais</b> que reduzem a nota:", S["body"]))
    story.append(Paragraph("CVE critico aberto: <b>-15 pontos</b>", S["bullet"]))
    story.append(Paragraph("Site com uptime abaixo de 90%: <b>-10 pontos</b>", S["bullet"]))
    story.append(Paragraph("SSL expirando em menos de 7 dias: <b>-10 pontos</b>", S["bullet"]))

    story.append(Paragraph("7.2 Gerando um relatorio", S["h2"]))
    story.append(Paragraph("1. Acesse a pagina de <b>Relatorios</b> no menu", S["bullet"]))
    story.append(Paragraph("2. Clique em <b>Novo Relatorio</b>", S["bullet"]))
    story.append(Paragraph("3. Selecione o <b>cliente</b>", S["bullet"]))
    story.append(Paragraph("4. Marque <b>Prefill com IA</b> se quiser textos automaticos", S["bullet"]))
    story.append(Paragraph("5. Clique em <b>Criar Rascunho</b>", S["bullet"]))
    story.append(Paragraph("O sistema gera um rascunho com os dados dos ultimos 30 dias.", S["body"]))

    story.append(Paragraph("7.3 Secoes do relatorio", S["h2"]))
    sections = [
        ("1", "Resumo Executivo", "Visao geral (pode ser gerado por IA)"),
        ("2", "Security Score", "Nota e detalhamento por categoria"),
        ("3", "Uptime e Performance", "Disponibilidade e graficos"),
        ("4", "Certificados SSL", "Status dos certificados"),
        ("5", "Expiracao de Dominios", "Status dos registros"),
        ("6", "Blacklist e Reputacao IP", "Status nas DNSBLs"),
        ("7", "Analise de Logs e Ataques", "Deteccoes e anomalias"),
        ("8", "Vulnerabilidades (CVEs)", "Tabela de CVEs com CVSS"),
        ("9", "Cloudflare Security", "WAF/DDoS/Bots (se configurado)"),
        ("10", "Resumo AI", "Resumo automatico dos eventos"),
        ("11", "Recomendacoes", "Acoes sugeridas"),
    ]
    story.append(make_table(
        ["#", "Secao", "Conteudo"],
        [[n, s, c] for n, s, c in sections],
        [avail * 0.06, avail * 0.35, avail * 0.59],
    ))
    story.append(Paragraph(
        "Para cada secao voce pode: <b>editar o texto</b> livremente, "
        "<b>desabilitar a secao</b> (nao aparece no PDF) e <b>alterar o titulo</b>.", S["body"]
    ))

    story.append(Paragraph("7.4 Exportando em PDF", S["h2"]))
    story.append(Paragraph("1. Clique em <b>Preview</b> para ver como ficara o PDF", S["bullet"]))
    story.append(Paragraph("2. Revise e faca ajustes se necessario", S["bullet"]))
    story.append(Paragraph("3. Clique em <b>Exportar PDF</b>", S["bullet"]))
    story.append(Paragraph(
        "O arquivo e baixado com o nome: <b>relatorio-{nome-do-cliente}-{AAAA-MM}.pdf</b>. "
        "Inclui capa profissional, graficos (score gauge, sparklines) e todas as secoes habilitadas.", S["body"]
    ))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 8: Configuracoes do Operador
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("8. Configuracoes do Operador", S["h1"]))
    story.append(hr())

    story.append(Paragraph("8.1 Configurando notificacoes Telegram", S["h2"]))
    story.append(Paragraph(
        "Para receber alertas HIGH e CRITICAL diretamente no seu Telegram:", S["body"]
    ))
    story.append(Paragraph("1. Abra o Telegram e procure o bot <b>@CyphronBot</b>", S["bullet"]))
    story.append(Paragraph("2. Envie <b>/start</b> para o bot", S["bullet"]))
    story.append(Paragraph("3. O bot responde com seu <b>Chat ID</b> (numero)", S["bullet"]))
    story.append(Paragraph('4. No Cyphron, va em <b>Configuracoes</b> > <b>Telegram</b>', S["bullet"]))
    story.append(Paragraph("5. Cole o <b>Chat ID</b> no campo", S["bullet"]))
    story.append(Paragraph("6. Ative o toggle <b>Notificacoes ativas</b>", S["bullet"]))
    story.append(Paragraph("7. Clique em <b>Enviar Mensagem de Teste</b> para confirmar", S["bullet"]))
    story.append(Paragraph("8. Se receber a mensagem de teste, esta configurado!", S["bullet"]))

    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>Formato da notificacao Telegram:</b>", S["body"]))
    story.append(Paragraph(
        "[icone] <b>*Titulo do alerta*</b><br/><br/>"
        "Descricao do problema.<br/><br/>"
        "<b>*Acao:*</b> Recomendacao de acao.<br/><br/>"
        "Ver no Dashboard (link direto)", S["code"]
    ))
    story.append(Paragraph(
        "Alertas HIGH usam icone de aviso. Alertas CRITICAL usam icone vermelho. "
        "Cada mensagem tem um link direto para o alerta no dashboard.", S["body"]
    ))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════
    # SECTION 9: Troubleshooting
    # ════════════════════════════════════════════════════════
    story.append(Paragraph("9. Troubleshooting", S["h1"]))
    story.append(hr())

    story.append(Paragraph("9.1 Como subir todos os servicos", S["h2"]))
    story.append(Paragraph(
        "O Cyphron precisa de 4 servicos rodando simultaneamente:", S["body"]
    ))

    services = [
        ("Terminal 1", "Banco + cache", "docker-compose up -d postgres redis"),
        ("Terminal 2", "Backend API", "cd backend &amp;&amp; PYTHONPATH=. uvicorn app.main:app --reload --port 8000"),
        ("Terminal 3", "Frontend", "cd frontend &amp;&amp; npm run dev"),
        ("Terminal 4", "Workers", "cd backend &amp;&amp; PYTHONPATH=. celery -A app.celery_app worker --loglevel=info"),
        ("Terminal 5", "Agendador", "cd backend &amp;&amp; PYTHONPATH=. celery -A app.celery_app beat --loglevel=info"),
    ]
    story.append(make_table(
        ["Terminal", "Servico", "Comando"],
        [[t, s, c] for t, s, c in services],
        [avail * 0.13, avail * 0.15, avail * 0.72],
    ))

    story.append(Paragraph("9.2 Verificando se os servicos estao rodando", S["h2"]))
    story.append(make_table(
        ["Servico", "Como verificar"],
        [
            ["PostgreSQL", "docker ps — deve mostrar cyphron-postgres-1"],
            ["Redis", "docker ps — deve mostrar cyphron-redis-1"],
            ["Backend", 'Acessar http://localhost:8000 — retorna {"status":"ok"}'],
            ["Frontend", "Acessar http://localhost:5173 — carrega tela de login"],
            ["Celery Worker", "Terminal mostra celery@nome ready"],
            ["Celery Beat", "Terminal mostra beat: Starting..."],
        ],
        [avail * 0.2, avail * 0.8],
    ))

    story.append(Paragraph("9.3 Problemas comuns", S["h2"]))

    problems = [
        ("Frontend abre mas nao carrega dados",
         "O backend nao esta rodando. Suba o backend (Terminal 2). Verifique se http://localhost:8000 responde."),
        ('Erro "No module named app"',
         "Voce esqueceu o PYTHONPATH=. antes do comando. Use: PYTHONPATH=. uvicorn app.main:app ..."),
        ("Monitors nao executam (dados nao atualizam)",
         "O Celery worker e/ou beat nao estao rodando. Suba os terminais 4 e 5."),
        ('"Too many requests" ao fazer login',
         "Limite de 5 tentativas em 15 minutos excedido. Aguarde 15 minutos."),
        ('Dashboard mostra indicadores cinza ("Pendente")',
         "Monitors ainda nao coletaram dados. Uptime: aguarde 3 min. SSL/Dominio: aguarde 03:00 UTC. CVE: aguarde segunda ou force scan."),
        ("Telegram nao envia mensagens",
         "Verifique TELEGRAM_BOT_TOKEN no .env do backend. Confirme Chat ID em Configuracoes. Teste com botao de teste."),
        ("Logs do cliente nao aparecem",
         "Cliente precisa de API Key gerada (secao 6.3). Servidor deve enviar logs via POST. Primeiros 7 dias: baseline em aprendizado."),
    ]
    for title, solution in problems:
        story.append(KeepTogether([
            Paragraph(f"<b>{title}</b>", S["body"]),
            Paragraph(solution, S["bullet"]),
            Spacer(1, 6),
        ]))

    story.append(Paragraph("9.4 Portas utilizadas", S["h2"]))
    story.append(make_table(
        ["Servico", "Porta"],
        [
            ["PostgreSQL", "5432"],
            ["Redis", "6379"],
            ["Backend API", "8000"],
            ["Frontend", "5173"],
        ],
        [avail * 0.5, avail * 0.5],
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Se alguma porta estiver ocupada, verifique com:", S["body"]))
    story.append(Paragraph(
        "Linux/Mac: lsof -i :8000<br/>"
        "Windows: netstat -ano | findstr :8000", S["code"]
    ))

    # ── BUILD ───────────────────────────────────────────────
    doc.build(story, onFirstPage=draw_cover, onLaterPages=draw_background)
    print(f"PDF gerado: {output_path}")


if __name__ == "__main__":
    build_pdf()
