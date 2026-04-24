# Manual do Operador — Cyphron AIOps

**Versao:** 1.0
**Data:** Marco 2026

---

## Sumario

1. [Primeiro Acesso](#1-primeiro-acesso)
2. [Gerenciamento de Clientes](#2-gerenciamento-de-clientes)
3. [Dashboard](#3-dashboard)
4. [Central de Alertas](#4-central-de-alertas)
5. [Monitors Ativos e Frequencias](#5-monitors-ativos-e-frequencias)
6. [Configuracoes por Cliente](#6-configuracoes-por-cliente)
7. [Relatorios e Security Score](#7-relatorios-e-security-score)
8. [Configuracoes do Operador](#8-configuracoes-do-operador)
9. [Troubleshooting](#9-troubleshooting)

---

## 1. Primeiro Acesso

### 1.1 Criando a conta de operador

Na primeira vez que o sistema e instalado, as contas de operador precisam ser criadas via terminal:

```bash
cd backend
python -m seeds.seed_operators
```

Esse comando cria dois operadores pre-configurados:

| Operador | Email | Senha |
|----------|-------|-------|
| Henrique | admin@example.com | ChangeMe1! |
| [ex-partner] | [ex-partner]@example.com | ChangeMe2! |

> **Importante:** Troque as senhas padrao na primeira oportunidade.

### 1.2 Fazendo login

1. Abra o navegador e acesse `http://localhost:5173`
2. Digite seu **email** e **senha**
3. Clique em **Entrar**

A sessao dura **7 dias** e se renova automaticamente a cada acesso. Ou seja, se voce usar o sistema pelo menos uma vez por semana, nunca vai precisar fazer login de novo.

**Limite de tentativas:** 5 tentativas a cada 15 minutos. Se errar a senha 5 vezes, aguarde 15 minutos.

### 1.3 Fazendo logout

Clique no icone de saida no canto superior direito de qualquer pagina. A sessao e encerrada imediatamente.

---

## 2. Gerenciamento de Clientes

### 2.1 Adicionando um cliente

1. Acesse a pagina **Clientes** no menu lateral
2. Clique em **Novo Cliente**
3. Preencha os campos:

| Campo | Obrigatorio | Exemplo |
|-------|-------------|---------|
| Nome da empresa | Sim | Loja Virtual ABC |
| Email de contato | Sim | contato@lojaabc.com.br |
| Dominios | Sim (minimo 1) | lojaabc.com.br |
| Endpoints | Sim (minimo 1) | https://lojaabc.com.br |

- **Dominio** = o nome do site (ex: `lojaabc.com.br`). Usado para verificar SSL e expiracao de dominio.
- **Endpoint** = a URL completa que sera monitorada para uptime (ex: `https://lojaabc.com.br` ou `https://lojaabc.com.br/api/health`).

4. Use os botoes **+ Adicionar Dominio** e **+ Adicionar Endpoint** para incluir mais de um
5. Clique em **Salvar**

> O nome do cliente deve ser unico. Se ja existir um cliente com o mesmo nome, o sistema mostrara um erro.

### 2.2 Editando um cliente

1. Na lista de clientes, clique no cliente que deseja editar
2. Modifique os campos desejados
3. Clique em **Salvar**

Na edicao, voce tambem tem acesso a configuracoes avancadas (ver [secao 6](#6-configuracoes-por-cliente)).

### 2.3 Removendo um cliente

1. Na pagina de edicao do cliente, clique em **Excluir Cliente**
2. O sistema pede confirmacao: **digite o nome exato do cliente**
3. Confirme a exclusao

> **Atencao:** Essa acao e irreversivel. Todos os dados associados serao removidos: dominios, endpoints, alertas, relatorios e historico de monitoramento.

---

## 3. Dashboard

O dashboard e a tela principal do Cyphron. Ele mostra todos os seus clientes em uma lista de cards.

### 3.1 Card colapsado (visao resumida)

Cada cliente aparece como uma linha compacta mostrando:

```
[v] Loja Virtual ABC    [85]    99.5%    45d    128d    Limpo    0 CVEs
                         ^        ^       ^      ^       ^        ^
                       Score   Uptime   SSL   Dominio  DNSBL    CVEs
```

- **Score:** Nota geral de seguranca (0-100)
- **Uptime:** Porcentagem de disponibilidade
- **SSL:** Dias restantes ate o certificado expirar
- **Dominio:** Dias restantes ate o registro expirar
- **DNSBL:** Se o IP esta em alguma blacklist
- **CVEs:** Quantidade de vulnerabilidades encontradas

Clique no card para expandir e ver os detalhes.

### 3.2 Card expandido (visao detalhada)

Ao expandir um cliente, voce ve:

#### Security Score Card
- Nota geral (0-100) com nivel descritivo
- Barras de progresso por categoria (CVE, Logs, Uptime, SSL/Dominio, Blacklist)
- Penalidades ativas (se houver)

#### Grid de Monitors (4 cards)

**Uptime**
- Porcentagem de disponibilidade
- Tempo medio de resposta em milissegundos
- **Sparkline**: grafico de linha mostrando o response time nas ultimas 24 horas
  - Passe o mouse para ver o valor exato em cada ponto

**Certificado SSL**
- Dias restantes ate expirar
- Data exata de expiracao
- Nome da autoridade emissora (emissor)

**Dominio**
- Dias restantes ate o registro expirar
- Data exata de expiracao
- Nome do registrador

**Blacklist (DNSBL)**
- Status: "Limpo" ou "Listado"
- Quantidade de listas verificadas
- Se listado: quais listas detectaram o IP

#### Bloco de Vulnerabilidades (CVE)
- Quantidade de CVEs por severidade (critico, alto, medio, baixo)
- Tecnologias detectadas no site (CMS, frameworks, bibliotecas)
- Lista de CVEs com link para detalhes no NVD
- Botao **Forcar Scan** para rodar uma varredura manual

#### Bloco de Analise de Logs (se configurado)
- Sparkline de volume de requisicoes (ultimas 24h)
- Linha de baseline (media de 7 dias)
- Deteccoes recentes (ataques, anomalias)
- Aviso "Aprendendo baseline" nos primeiros 7 dias

#### Bloco Cloudflare (se configurado)
- Eventos WAF
- Ataques DDoS mitigados
- Distribuicao de bots (automatizado / humano)
- Banda total e taxa de cache

#### Resumo AI
- Resumo diario gerado automaticamente em linguagem natural
- Cobre: alertas, deteccoes, eventos Cloudflare das ultimas 24h
- Botao para gerar resumo manualmente

#### Alertas Recentes
- Ultimos 3 alertas do cliente com severidade e horario

### 3.3 Cores dos indicadores

O sistema usa um codigo de cores consistente em todos os indicadores:

| Cor | Significado | Quando aparece |
|-----|-------------|----------------|
| Verde | Tudo normal | Metricas dentro dos limites saudaveis |
| Amarelo | Atencao | Valores se aproximando dos limites |
| Vermelho | Critico | Valores fora dos limites aceitaveis |
| Cinza | Pendente | Ainda sem dados coletados |

#### Thresholds especificos:

**Uptime (tempo de resposta)**
| Cor | Condicao |
|-----|----------|
| Verde | < 500ms |
| Amarelo | 500ms - 2000ms |
| Vermelho | > 2000ms ou site fora do ar |

**Certificado SSL**
| Cor | Condicao |
|-----|----------|
| Verde | Mais de 30 dias para expirar |
| Amarelo | Entre 14 e 30 dias |
| Vermelho | Menos de 14 dias ou expirado |

**Dominio**
| Cor | Condicao |
|-----|----------|
| Verde | Mais de 60 dias para expirar |
| Amarelo | Entre 14 e 60 dias |
| Vermelho | Menos de 14 dias ou expirado |

**Blacklist**
| Cor | Condicao |
|-----|----------|
| Verde | IP limpo em todas as listas |
| Vermelho | IP detectado em qualquer lista |

**Security Score**
| Cor | Nivel | Faixa |
|-----|-------|-------|
| Vermelho | Critico | 0-49 |
| Amarelo | Atencao | 50-69 |
| Azul | Bom | 70-89 |
| Verde | Excelente | 90-100 |

### 3.4 Atualizacao dos dados

O dashboard atualiza automaticamente a cada **60 segundos**. Nao e necessario recarregar a pagina manualmente.

---

## 4. Central de Alertas

A pagina de Alertas e onde voce gerencia todas as notificacoes do sistema.

### 4.1 Niveis de severidade

| Nivel | Quando | Telegram |
|-------|--------|----------|
| **CRITICAL** | Situacoes urgentes (site fora do ar ha mais de 10min, SSL expirando em menos de 7 dias, brute force detectado) | Sim |
| **HIGH** | Problemas que precisam de atencao (site lento, SSL expirando em menos de 30 dias, IP em blacklist, ataques detectados) | Sim |
| **INFO** | Informativo (pico de trafego, geolocalizacao incomum) | Nao |

### 4.2 Escalacao automatica

Se um endpoint cai e **nao volta em 10 minutos**, o alerta sobe automaticamente de HIGH para CRITICAL.

Se o mesmo endpoint apresenta **3 ou mais quedas em 10 minutos** (flapping), o sistema agrupa tudo em um unico alerta marcado como "instavel" — em vez de criar dezenas de alertas repetidos.

### 4.3 Auto-resolucao

Quando um problema e corrigido (ex: site volta ao ar, IP sai da blacklist), o sistema marca o alerta como **resolvido automaticamente**.

### 4.4 Filtros disponiveis

Na pagina de alertas voce pode filtrar por:

- **Cliente:** Aba por cliente no topo
- **Severidade:** Todas, Critico, Alto, Info
- **Tipo:** Uptime, SSL, Dominio, Blacklist, CVE, Log (SQLi, XSS, brute force, etc.)
- **Status:** Todos ou Nao lidos

### 4.5 Acoes do operador

Para cada alerta voce pode:

- **Marcar como lido** — clique no alerta para abri-lo (marcado automaticamente)
- **Resolver manualmente** — mude o status para "Resolvido"
- **Adicionar notas** — campo de texto livre para registrar acoes tomadas

### 4.6 Badge de alertas

O menu lateral mostra um **badge vermelho** com a quantidade de alertas nao lidos. Esse numero atualiza automaticamente.

---

## 5. Monitors Ativos e Frequencias

O Cyphron executa 11 tarefas automaticas em segundo plano:

| Monitor | Frequencia | O que faz |
|---------|------------|-----------|
| **Uptime** | A cada 3 minutos* | Verifica se os endpoints estao respondendo e mede o tempo de resposta |
| **Blacklist (DNSBL)** | A cada 1 hora* | Consulta ~15 listas de bloqueio (Spamhaus, Barracuda, SpamCop, etc.) |
| **SSL** | Diario as 03:00 UTC | Verifica quantos dias faltam para o certificado expirar |
| **Dominio** | Diario as 03:30 UTC | Verifica quantos dias faltam para o registro do dominio expirar |
| **Pico de trafego** | A cada 5 minutos | Compara volume de requisicoes atual com a media dos ultimos 7 dias |
| **Brute force** | A cada 5 minutos | Detecta IPs com muitas tentativas de login falhadas |
| **CVE Scan** | Semanal (segunda 04:00 UTC) | Identifica tecnologias do site e busca vulnerabilidades conhecidas no NVD |
| **Cloudflare** | A cada 1 hora | Puxa eventos WAF, DDoS, bots e cache da API Cloudflare |
| **Resumo AI** | Diario as 06:00 UTC | Gera resumo em linguagem natural dos eventos das ultimas 24h |
| **Score** | Diario as 06:30 UTC | Calcula a nota de seguranca (0-100) de cada cliente |
| **Limpeza de logs** | Diario as 03:00 UTC | Remove logs de acesso com mais de 90 dias |

\* Frequencia configuravel por cliente (ver [secao 6](#6-configuracoes-por-cliente)).

### 5.1 Deteccoes de ataques nos logs

Quando o cliente envia logs de acesso (via API key), o sistema analisa cada entrada e detecta:

| Tipo de ataque | Severidade |
|----------------|------------|
| SQL Injection (SQLi) | HIGH |
| Cross-Site Scripting (XSS) | HIGH |
| Path Traversal / Fuzzing | HIGH |
| SSRF (Server-Side Request Forgery) | HIGH |
| Brute Force | CRITICAL |
| Pico de trafego | INFO |
| Geolocalizacao suspeita | INFO |
| User-agent malicioso | INFO |

### 5.2 Triggers manuais

Alem dos scans automaticos, voce pode forcar execucoes manualmente:

- **CVE Scan:** Botao "Forcar Scan" no card expandido do cliente
- **Resumo AI:** Botao "Gerar Resumo" no card expandido do cliente

---

## 6. Configuracoes por Cliente

Ao **editar** um cliente, voce tem acesso a configuracoes avancadas organizadas em secoes:

### 6.1 Frequencia de monitoramento

| Configuracao | Opcoes | Padrao |
|-------------|--------|--------|
| Intervalo de uptime | 1, 2, 3 ou 5 minutos | 3 minutos |
| Intervalo de blacklist | 30, 60, 120 ou 240 minutos | 60 minutos |
| SSL e Dominio | Fixo: diario as 03:00 UTC | — |

### 6.2 Telegram

- **Silenciar Telegram**: Desativa notificacoes Telegram para este cliente especifico. Os alertas continuam aparecendo no dashboard normalmente.
- Util quando o cliente esta em manutencao programada.

### 6.3 API Key (ingestao de logs)

Para que o sistema analise logs de acesso do cliente:

1. Na edicao do cliente, va ate **API Key**
2. Clique em **Gerar API Key**
3. Copie a chave gerada (64 caracteres)
4. Configure o servidor do cliente para enviar logs via POST:

```
POST /api/logs/ingest
Header: X-Api-Key: {chave_gerada}
Body: logs no formato nginx/Apache combined ou Cloudflare JSON
```

- **Regenerar chave:** Invalida a chave anterior imediatamente
- **Sem chave:** A secao de analise de logs nao aparece no dashboard

### 6.4 Paises esperados

Define de quais paises os acessos sao considerados normais:

- Selecione os paises na lista (ex: BR, PT, US)
- Acessos de paises fora da lista geram alertas de **geolocalizacao suspeita**
- Se nenhum pais for selecionado, a deteccao geografica fica desativada

### 6.5 Cloudflare

Para integrar com o Cloudflare do cliente:

1. Gere um token na conta Cloudflare do cliente com permissoes:
   - Zone:Read
   - Zone.Analytics:Read
   - Zone.Firewall Services:Read
2. Cole o token no campo **Cloudflare Token**
3. O sistema valida automaticamente
4. Se valido: mostra badge "Conectado" e puxa dados a cada hora

---

## 7. Relatorios e Security Score

### 7.1 Security Score (0-100)

O score e calculado diariamente com base em 5 categorias:

| Categoria | Peso | O que mede |
|-----------|------|------------|
| Vulnerabilidades (CVE) | 25% | Quantidade e severidade de CVEs encontrados |
| Analise de Logs | 25% | Deteccoes de ataques e anomalias |
| Uptime | 20% | Porcentagem de disponibilidade (30 dias) |
| SSL e Dominio | 15% | Dias restantes para expiracao |
| Blacklist | 15% | Se o IP esta em alguma lista de bloqueio |

**Penalidades adicionais** que reduzem a nota:
- CVE critico aberto: **-15 pontos**
- Site com uptime abaixo de 90%: **-10 pontos**
- SSL expirando em menos de 7 dias: **-10 pontos**

### 7.2 Gerando um relatorio

1. Acesse a pagina de **Relatorios** no menu
2. Clique em **Novo Relatorio**
3. Selecione o **cliente**
4. Marque **Prefill com IA** se quiser que o sistema gere textos automaticamente
5. Clique em **Criar Rascunho**

O sistema gera um rascunho com os dados dos ultimos 30 dias.

### 7.3 Editando o relatorio

O rascunho vem com 11 secoes:

1. **Resumo Executivo** — Visao geral (pode ser gerado por IA)
2. **Security Score** — Nota e detalhamento por categoria
3. **Uptime e Performance** — Disponibilidade e graficos
4. **Certificados SSL** — Status dos certificados
5. **Expiracao de Dominios** — Status dos registros
6. **Blacklist e Reputacao IP** — Status nas DNSBLs
7. **Analise de Logs e Ataques** — Deteccoes e anomalias
8. **Vulnerabilidades (CVEs)** — Tabela de CVEs com CVSS
9. **Cloudflare Security** — Dados WAF/DDoS/Bots (se configurado)
10. **Resumo AI** — Resumo automatico dos eventos
11. **Recomendacoes** — Acoes sugeridas (editavel ou gerado por IA)

Para cada secao voce pode:
- **Editar o texto** livremente
- **Desabilitar a secao** (nao aparece no PDF)
- **Alterar o titulo**

### 7.4 Exportando em PDF

1. Clique em **Preview** para ver como ficara o PDF
2. Revise e faca ajustes se necessario
3. Clique em **Exportar PDF**
4. O arquivo e baixado com o nome: `relatorio-{nome-do-cliente}-{AAAA-MM}.pdf`

O PDF inclui capa profissional, graficos (score gauge, sparklines) e todas as secoes habilitadas.

---

## 8. Configuracoes do Operador

Acesse a pagina **Configuracoes** no menu lateral.

### 8.1 Configurando notificacoes Telegram

Para receber alertas HIGH e CRITICAL diretamente no seu Telegram:

1. Abra o Telegram e procure o bot **@CyphronBot**
2. Envie `/start` para o bot
3. O bot responde com seu **Chat ID** (numero)
4. No Cyphron, va em **Configuracoes** > **Telegram**
5. Cole o **Chat ID** no campo
6. Ative o toggle **Notificacoes ativas**
7. Clique em **Enviar Mensagem de Teste** para confirmar
8. Se receber a mensagem de teste, esta configurado!

**Formato da notificacao Telegram:**

```
⚠️ *SSL expirando em 7 dias*

O certificado SSL de lojaabc.com.br expira em 23/03/2026.

*Acao:* Renovar certificado SSL imediatamente.

Ver no Dashboard
```

- Alertas HIGH: icone ⚠️
- Alertas CRITICAL: icone 🔴
- Cada mensagem tem um link direto para o alerta no dashboard

---

## 9. Troubleshooting

### 9.1 Como subir todos os servicos

O Cyphron precisa de 4 servicos rodando simultaneamente. Abra terminais separados:

**Terminal 1 — Banco de dados e cache**
```bash
docker-compose up -d postgres redis
```

**Terminal 2 — Backend (API)**
```bash
cd backend
PYTHONPATH=. uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 3 — Frontend**
```bash
cd frontend
npm run dev
```

**Terminal 4 — Workers de monitoramento**
```bash
cd backend
PYTHONPATH=. celery -A app.celery_app worker --loglevel=info
```

**Terminal 5 — Agendador de tarefas**
```bash
cd backend
PYTHONPATH=. celery -A app.celery_app beat --loglevel=info
```

### 9.2 Verificando se os servicos estao rodando

| Servico | Como verificar |
|---------|---------------|
| PostgreSQL | `docker ps` — deve mostrar `cyphron-postgres-1` |
| Redis | `docker ps` — deve mostrar `cyphron-redis-1` |
| Backend | Acesse `http://localhost:8000` — deve retornar `{"status":"ok"}` |
| Frontend | Acesse `http://localhost:5173` — deve carregar a tela de login |
| Celery Worker | No terminal do worker, deve mostrar `celery@<nome> ready` |
| Celery Beat | No terminal do beat, deve mostrar `beat: Starting...` |

### 9.3 Problemas comuns

**Frontend abre mas nao carrega dados**
- O backend nao esta rodando. Suba o backend (Terminal 2)
- Verifique se `http://localhost:8000` responde

**Erro "ModuleNotFoundError: No module named 'app'"**
- Voce esqueceu o `PYTHONPATH=.` antes do comando
- Use: `PYTHONPATH=. uvicorn app.main:app ...`

**Monitors nao estao executando (dados nao atualizam)**
- O Celery worker e/ou beat nao estao rodando
- Suba os terminais 4 e 5

**"Too many requests" ao fazer login**
- Voce excedeu o limite de 5 tentativas em 15 minutos
- Aguarde 15 minutos e tente novamente

**Dashboard mostra indicadores cinza ("Pendente")**
- Os monitors ainda nao coletaram dados
- Uptime: aguarde ate 3 minutos
- SSL/Dominio: aguarde ate as 03:00 UTC ou reinicie o beat
- CVE: aguarde ate segunda-feira ou force um scan manualmente

**Telegram nao envia mensagens**
- Verifique se o `TELEGRAM_BOT_TOKEN` esta configurado no `.env` do backend
- Confirme que o Chat ID esta correto em Configuracoes
- Clique em "Enviar Mensagem de Teste" para diagnosticar
- Verifique se o Telegram do cliente nao esta silenciado

**Logs do cliente nao aparecem**
- O cliente precisa ter uma **API Key** gerada (secao 6.3)
- O servidor do cliente deve enviar logs via POST para `/api/logs/ingest`
- Nos primeiros 7 dias, o sistema mostra "Aprendendo baseline"

### 9.4 Reiniciando servicos

**Reiniciar o backend:**
- No terminal do backend, pressione `Ctrl+C` e rode o comando novamente

**Reiniciar os workers:**
- No terminal do worker, pressione `Ctrl+C` e rode novamente
- Mesmo procedimento para o beat

**Reiniciar banco e cache:**
```bash
docker-compose restart postgres redis
```

**Reiniciar tudo do zero:**
```bash
docker-compose down
docker-compose up -d postgres redis
# Em seguida, suba backend, frontend, worker e beat normalmente
```

### 9.5 Portas utilizadas

| Servico | Porta |
|---------|-------|
| PostgreSQL | 5432 |
| Redis | 6379 |
| Backend API | 8000 |
| Frontend | 5173 |

Se alguma porta estiver ocupada, verifique com:
```bash
# Linux/Mac
lsof -i :8000

# Windows
netstat -ano | findstr :8000
```

---

*Manual do Operador — Cyphron AIOps v1.0*
*Ultima atualizacao: Marco 2026*
