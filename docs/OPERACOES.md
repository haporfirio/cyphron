# Cyphron — Runbook Operacional

> Documento interno destinado ao operador (Henrique).
> Versão: 1.0 — 2026-04-21

---

## 1. O que é o Cyphron

Cyphron é uma plataforma SaaS de monitoramento contínuo e notificação de eventos de cibersegurança para pequenas e médias empresas brasileiras. Cobre uptime, validade de certificados SSL/TLS, expiração de domínio e mudanças de DNS, presença de IPs em listas de bloqueio públicas (DNSBL), vulnerabilidades conhecidas (CVE), análise básica de logs e integração com Cloudflare para visibilidade de tráfego e ataques.

O valor entregue ao cliente tem três camadas:

1. **Monitoramento automatizado 24/7** — scanners executam em intervalos fixos e criam alertas quando detectam problema.
2. **Resumos gerados por IA** (resumo diário e advisor mensal) que traduzem eventos técnicos em linguagem de negócio para gestores sem time de TI.
3. **Configuração inicial do Cloudflare** no domínio principal do cliente, fornecendo proteção WAF, bot fight mode e rate limiting já no momento da ativação.

O Cyphron **não é** uma ferramenta de resposta a incidentes nem de proteção ativa. É serviço de **observação e alerta**. Essa fronteira está formalizada no contrato de prestação de serviços (Cláusula 1.2 e 10).

---

## 2. Stack e endereços importantes

### URLs de produção

| Ambiente | URL |
|----------|-----|
| Frontend (landing + admin + dashboard) | `https://cyphronsec.com` |
| Admin login | `https://cyphronsec.com/admin/login` |
| Cliente login | `https://cyphronsec.com/login` |
| Backend API | `https://api.cyphronsec.com` |
| Healthcheck | `https://api.cyphronsec.com/health` |

### Plataformas externas

| Serviço | Função | Onde acessar |
|---------|--------|--------------|
| **Fly.io** | Hospedagem do backend + Celery workers | `https://fly.io/apps/cyphron-backend` |
| **Supabase** | Banco de dados PostgreSQL + Auth | `https://supabase.com/dashboard` |
| **Upstash** | Redis (fila Celery) | `https://console.upstash.com` |
| **Cloudflare** | CDN + Access (protege admin) + domínio | `https://dash.cloudflare.com` |
| **Stripe** | Processamento de pagamentos | `https://dashboard.stripe.com` |
| **Vercel** | Hospedagem do frontend | `https://vercel.com/dashboard` |
| **Better Stack** | Uptime + logs do Cyphron | `https://betterstack.com` |
| **Sentry** | Erros em produção | `https://sentry.io` |
| **Contabilizei** | Contabilidade (pós-CNPJ) | `https://app.contabilizei.com.br` |

### Custos mensais fixos (aproximados)

Stack infraestrutura: ~R$72/mês (Fly.io + domínio). Contabilizei Padrão a partir do 1º mês após abertura do CNPJ: R$195/mês + Escritório Virtual R$60/mês a partir do 2º mês.

---

## 3. Modelo comercial

### Estrutura de preço

| Item | Valor | Frequência |
|------|-------|------------|
| Taxa de setup (implantação + configuração CF) | **R$ 4.500** | Único, no fechamento |
| Mensalidade (manutenção e monitoramento) | **R$ 600** | Mensal, começa 30 dias após o setup |

### Como funciona o fluxo de cobrança no Stripe

Quando o checkout é enviado ao cliente:

- **Dia 0:** cliente paga **R$ 4.500** (setup one-time).
- **Dias 1 a 29:** assinatura em trial, sem cobrança.
- **Dia 30:** primeira cobrança recorrente de **R$ 600**.
- **Dia 60, 90, 120...:** R$ 600 a cada ciclo mensal.

### Como funciona o fluxo Pix manual (enquanto CNPJ não sai / até integrar Pix no Stripe)

1. Cliente manda Pix de R$ 4.500 pra tua chave.
2. Tu vê a entrada no app do banco.
3. Abre `/admin/clientes` → **Ativar sem Stripe** na linha do cliente.
4. Sistema: cria assinatura como `active`, gera invitation email, manda pro cliente.
5. Após 30 dias, cliente manda novo Pix de R$ 600. Tu clica **Renovar +30d** e o período estende.

Ambos os fluxos (Stripe e Pix manual) deixam o cliente com acesso igual ao dashboard.

### Fidelidade e multa

- **Vigência mínima:** 6 meses.
- **Multa por rescisão antecipada:** 50% do valor das mensalidades remanescentes.

Exemplo: cliente cancela no mês 3 → restam 3 mensalidades × R$ 600 = R$ 1.800 → multa = R$ 900.

### SLA

| Severidade | Notificação automática | Ação humana |
|-----------|------------------------|-------------|
| Crítico | Imediata (email) | Até 4h úteis |
| Alto | Imediata | Até 1 dia útil |
| Médio | Imediata | Até 3 dias úteis |
| Baixo | Imediata | Sem SLA formal |

Horário útil = seg-sex, 09h-18h, excluindo feriados SP.

---

## 4. Onboarding de cliente novo — passo a passo

Esta é a rotina completa, do momento que o cliente aceita fechar até ele estar logado no painel com monitoramento ativo.

### 4.1 — Qualificação inicial

Antes de fechar, confirmar com o cliente:

- **Qual o domínio principal** que será monitorado (ex: `cliente.com.br`).
- **Quais URLs** (endpoints) específicas devem ser verificadas além do domínio-raiz (ex: `https://app.cliente.com.br`, `https://api.cliente.com.br`).
- **Email do decisor** que vai receber alertas.
- **Acesso ao registrador do domínio** (Registro.br, GoDaddy, etc) — ele terá que trocar nameservers pra Cloudflare. Se ele não tem acesso ou não pode mexer, o setup Cloudflare **não funciona** e precisa ser comunicado antes do fechamento.
- **Se ele já tem conta Cloudflare.** Se sim, ele vai te adicionar como Member. Se não, tu cria usando o email dele.

### 4.2 — Fechamento da venda

1. **Enviar o contrato de prestação de serviços** (docs/legal/contrato-prestacao-servicos.docx).
2. **Aguardar assinatura** (preferencialmente digital, ICP-Brasil ou plataforma tipo ZapSign / D4Sign).
3. **Informar dados de pagamento:**
   - Se Pix: passar tua chave Pix empresarial (CNPJ) junto com o valor de R$ 4.500.
   - Se Stripe: abrir `/admin/clientes`, criar o cliente no wizard, enviar o Checkout Link por email pelo botão **Enviar Checkout**.

### 4.3 — Configuração do Cloudflare (ver seção 5 detalhada)

**Antes de criar o cliente no Cyphron**, configurar o Cloudflare. Isso porque o token gerado aqui entra no passo 4.4.

### 4.4 — Criar cliente no admin do Cyphron

1. Acessar `https://cyphronsec.com/admin/clientes`.
2. Clicar em **Novo cliente**.
3. Passo 1: nome (razão social) + email (do decisor).
4. Passo 2: domínios + endpoints (ex: `cliente.com.br` + `https://cliente.com.br`, `https://app.cliente.com.br`).
5. Passo 3: colar o **token Cloudflare** gerado na seção 5; marcar o toggle de **notificações por email**.
6. Clicar **Finalizar**. O cliente fica em `setup_status: active`, os 6 scans iniciais disparam, e o resumo AI inicial é agendado pra 15 minutos depois.

### 4.5 — Ativar e enviar convite

**Se o pagamento foi via Stripe:**
- O webhook do Stripe ativa a assinatura automaticamente quando o pagamento cai. O email de ativação é disparado pelo sistema.

**Se foi via Pix manual:**
- Após confirmar o Pix na conta, clicar **Ativar sem Stripe** na linha do cliente na tabela `/admin/clientes`.
- Isso cria a assinatura `active` por 30 dias e dispara o email de ativação.

O cliente recebe o email, clica no link, cria senha, acessa `/login` e entra no dashboard dele.

### 4.6 — Verificação de funcionamento

Depois de ativado, validar em ~30 minutos:

- **Login do cliente funciona** — entrar com o email e senha criada, cair no `/dashboard`.
- **Visão Geral mostra score** — após ~15 min os scanners iniciais geram dados e o score sai de "calculando" pra um número.
- **Scans iniciais rodaram** — admin: em `/admin/clientes/{id}` conferir se uptime, SSL, domínio, blacklist e CVE têm resultados.
- **Resumo AI inicial apareceu** — na aba **Resumos AI** do cliente deve ter um texto (mesmo que baseline "monitoramento iniciado").
- **CF puxou métricas** — se configurou CF, após 1 hora a aba de Cloudflare deve ter dados.

---

## 5. Configuração detalhada do Cloudflare por cliente

Esta é a seção mais importante e sensível do onboarding. O token que vai pro Cyphron sai da **conta Cloudflare do cliente**, nunca da tua.

### 5.1 — Contexto: por que cliente tem conta própria

O princípio é **cliente é dono do próprio CF**. Alinhado com o contrato: o cliente é controlador dos dados, o Cyphron é operador. Se o cliente sai do Cyphron, a proteção CF dele fica. Se o Cyphron sai do ar, o cliente ainda tem a proteção.

**Nunca use tua própria conta CF pra hospedar zonas de clientes.** Isso gera conflito LGPD e concentra risco desnecessário.

### 5.2 — Cenário A: cliente não tem Cloudflare ainda

1. **Criar conta CF:**
   - Acessar `https://dash.cloudflare.com/sign-up`.
   - Usar o **email do cliente** (o decisor).
   - Definir uma senha forte e informar ao cliente via canal seguro (ex: WhatsApp, não deixar em email).
   - O cliente precisa **confirmar o email** clicando no link que cai na inbox dele — combinar com ele pra fazer isso na hora.

2. **Adicionar o domínio:**
   - Na conta nova, clicar **+ Add site**.
   - Digitar `cliente.com.br` (sem `www.`, sem `https://`).
   - Escolher plano **Free** (gratuito, cobre 99% dos casos PME).
   - CF escaneia os registros DNS atuais e importa automaticamente.
   - Revisar se todos os registros existentes foram capturados. Se o site tem MX (email), SPF, DKIM, subdomínios — conferir.

3. **Migrar nameservers:**
   - CF mostra 2 nameservers específicos pra essa zona (ex: `amy.ns.cloudflare.com` e `bob.ns.cloudflare.com`).
   - **Esse é o passo que o cliente tem que fazer** (ou tu, se ele te deu acesso ao registrador).
   - No Registro.br (ou GoDaddy, ou outro): editar o domínio → alterar nameservers pros 2 do CF.
   - Propagação: até 24 horas. Normalmente 1-4 horas.
   - CF mostra status **"Waiting for nameservers"** até propagar, depois vira **"Active"**.

4. **Configurar proteções básicas** (fazer assim que status for "Active"):
   - **SSL/TLS → Overview:** selecionar **Full (strict)** se o cliente tem certificado válido no servidor, ou **Full** se é só autoassinado. **Evitar "Flexible"** — rebaixa segurança.
   - **SSL/TLS → Edge Certificates:** ligar **"Always Use HTTPS"** e **"Automatic HTTPS Rewrites"**.
   - **Security → WAF:** ligar os **Managed Rules** — OWASP Core Ruleset e Cloudflare Managed Ruleset.
   - **Security → Bots:** ligar **Bot Fight Mode** (grátis, bloqueia bots notórios).
   - **Security → Settings:** definir **Security Level = Medium** (Low é permissivo demais, High pode bloquear usuários legítimos).
   - **Speed → Optimization:** ligar **Brotli compression** e **Auto Minify** (HTML, CSS, JS).

5. **Rate limiting (opcional mas recomendado pra rotas de login):**
   - **Security → WAF → Rate limiting rules:** criar regra pra proteger `/login` e `/admin` — ex: 10 requisições por IP por minuto, bloqueio de 10 minutos após exceder.
   - Se o cliente tem outros endpoints sensíveis (API pública, formulário de contato), criar regras análogas.

### 5.3 — Cenário B: cliente já tem Cloudflare

1. **Ser convidado como Member:**
   - Cliente vai em `dash.cloudflare.com` → **Manage Account → Members → Invite**.
   - Ele convida teu email como **Administrator** (permissão total) ou **Custom** (mínimo: edit WAF + criar tokens).
   - Tu aceita o convite que chega no teu email.

2. Seguir os passos 4 e 5 da seção 5.2 pra garantir que as proteções estão ligadas.

### 5.4 — Gerar o API token que vai pro Cyphron

Este é o token que o cliente cola no passo 4.4 do onboarding.

**SEMPRE gerar o token na conta do cliente** (mesmo se tu foi convidado como Administrator, a boa prática é criar o token com escopo mínimo — nunca tua token master).

1. **Na conta do cliente:** canto superior direito → **My Profile** → aba **API Tokens**.
2. Clicar **Create Token** → **Create Custom Token**.
3. **Nome:** `Cyphron Read-only — {nome do cliente}`.
4. **Permissions** (adicionar 3 linhas):
   - `Zone → Zone → Read`
   - `Zone → Analytics → Read`
   - `Zone → Firewall Services → Read`
5. **Zone Resources:**
   - Include → Specific zone → `cliente.com.br` (a zona do cliente).
6. **TTL:** deixar sem expiração (ou 1 ano se preferir rotacionar).
7. **Continue to Summary → Create Token.**
8. **Copiar o token** (string tipo `Y3nP-...`). CF só mostra UMA vez — se fechar a janela, perdeu, e precisa criar outro.
9. Colar esse token no campo **Token Cloudflare** do passo 4.4 do onboarding.

O Cyphron armazena o token encriptado. Usa pra consultar, de hora em hora, analytics de tráfego e eventos de firewall da zona do cliente — alimentando os gráficos do dashboard.

### 5.5 — Troubleshooting comum

| Sintoma | Causa provável | Ação |
|---------|----------------|------|
| Token aparece como "inválido" no Cyphron | Escopo errado (faltou permission) ou zona errada | Recriar token com as 3 permissions listadas na 5.4 |
| Gráficos CF do cliente ficam vazios após horas | Zona CF ainda não está "Active" (nameservers não propagaram) | Ir no dashboard CF → Overview e conferir status |
| Site do cliente caiu depois de migrar nameservers | Certificado SSL configurado como "Flexible" com serviço real HTTPS no origin | Mudar SSL → Full (strict) ou Full |
| CF bloqueia usuário real | Security Level High ou regra de Rate Limit muito apertada | Reduzir Security Level pra Medium, ajustar threshold da regra |

---

## 6. Reconciliação financeira

### 6.1 — Pix manual (MVP até CNPJ + Stripe live)

**Durante a negociação:** enviar ao cliente a chave Pix (CNPJ) junto com a "descrição" sugerida: nome da empresa dele + "Setup Cyphron" ou "Mensalidade Cyphron MM/AAAA".

**Ao receber o Pix:**

1. Confirmar no app do banco o nome/valor.
2. Lançar na **planilha de controle** (manual, uma linha por transação):

| Data | Cliente | Tipo | Valor | Ação tomada |
|------|---------|------|-------|-------------|
| 2026-04-25 | Empresa X | Setup | R$ 4.500 | Ativado via admin |
| 2026-05-25 | Empresa X | Mensalidade | R$ 600 | Renovação +30d via admin |

Sugestão: planilha no Google Sheets com backup mensal pra Drive. Quando o CNPJ sair, migrar pro Contabilizei.bank que já integra lançamentos automaticamente.

### 6.2 — Stripe (quando migrar de test pra live)

Stripe live emite nota via integração com a Contabilizei. Ações recorrentes pro operador:

- **Dashboard Stripe → Payments:** conferir semanalmente pagamentos recusados, tentar recuperar antes de 10 dias.
- **Dashboard Stripe → Subscriptions:** checar clientes com status `past_due` ou `canceled`.
- **Contabilizei:** validar que as NFS-e estão sendo emitidas automaticamente conforme as faturas pagas no Stripe.

### 6.3 — Inadimplência e régua de cobrança

**Atraso 1-5 dias:** email amigável lembrando ("oi, vi aqui que sua mensalidade de maio não foi recebida ainda — qualquer coisa pra tua equipe financeira, me avisa").

**Atraso 6-10 dias:** email formal mencionando cláusula 5.3 do contrato (multa 2% + juros 1% a.m.).

**Atraso 11+ dias:** suspender acesso do cliente ao painel (clicar **Deletar** na tabela admin temporariamente não faz isso — precisa adicionar feature de "suspender" no futuro; por ora, comunicar formalmente que o acesso será bloqueado se não regularizar).

**Atraso 30 dias:** rescisão contratual por inadimplência, conforme cláusula 11.5 (b).

---

## 7. Rotina mensal do operador

Sugestão de checklist mensal, 1ª semana do mês:

1. **Dia 1 — Advisor mensal:**
   - Automaticamente gerado pelo Celery beat no dia 1 às 07:00 UTC.
   - Conferir em `/admin/clientes/{id}` ou no dashboard do cliente (aba **Resumos AI**) se saiu.
   - Se algum cliente falhou, clicar **Advisor** na linha dele pra reprocessar.

2. **Dia 1 — Relatório PDF mensal:**
   - Gerado automaticamente no dia 1 às 08:00 UTC.
   - Chega por email pro cliente se ele tem `email_notifications_enabled` ligado.
   - Conferir que saiu sem erro.

3. **Revisão de alertas abertos:**
   - `/admin/clientes` → abrir cada cliente → aba de alertas.
   - Fechar alertas que já estão resolvidos na realidade mas não foram auto-resolvidos pelo sistema.
   - Contactar cliente sobre alertas críticos que estão há dias em aberto.

4. **Renovações Pix:**
   - Na tabela `/admin/clientes`, olhar coluna **Vence em**. Clientes com Pix manual que estão a <7 dias do vencimento:
     - Mandar lembrete de Pix por WhatsApp/email.
     - Quando o Pix cair, clicar **Renovar +30d**.

5. **Novo cliente fechado no mês:**
   - Atualizar planilha de faturamento.
   - Conferir se o Contabilizei lançou o recebimento (se já tá integrado) ou lançar manual.

---

## 8. Suporte ao cliente

### 8.1 — Canais

- **Principal:** email (resposta em até 1 dia útil).
- **Urgência/crítico:** WhatsApp (responder em até 4h úteis, conforme SLA).

### 8.2 — Reset de senha do cliente

Cliente pode resetar senha sozinho: `/login` → "Esqueci minha senha". Supabase manda email com link.

Se cliente não receber o email ou tiver problema, no admin Supabase (`supabase.com/dashboard`) → Authentication → Users → achar o email → **Send password reset** manualmente.

### 8.3 — Atualizar email que recebe alertas

Na Configurações do dashboard do próprio cliente (não no admin do Cyphron) ele mesmo pode alterar email de notificações.

### 8.4 — Dúvidas conceituais (o que é uptime, etc)

Redirecionar pra aba **Ajuda** do dashboard dele — tem explicação clara de cada conceito. Evita ficar repetindo a mesma explicação em emails.

---

## 9. Troubleshooting de problemas operacionais

### 9.1 — Cliente não está recebendo email de alerta

Checklist:

1. **Tem alerta crítico aberto?** Só severidade **CRITICAL** dispara email automático. HIGH, MEDIUM, LOW não disparam. Conferir em `/admin/clientes/{id}`.
2. **Cliente tem `email_notifications_enabled = true`?** Conferir com o próprio cliente (dashboard → Configurações) ou no admin Supabase.
3. **O tipo de alerta está em cooldown?** O sistema silencia envios do mesmo `alert_type` pro mesmo cliente por 6 horas após o último envio. Se foi <6h, próximo email só vai depois.
4. **SMTP funcionando?** Conferir Fly.io logs: `fly logs -a cyphron-backend | grep -i "email"`. Procurar mensagens de erro de envio.

### 9.2 — Score do cliente parece errado

Conferir:

- **Scans iniciais rodaram?** Em `/admin/clientes/{id}` verificar se uptime, SSL, domínio, blacklist têm resultados recentes.
- **Dados suficientes?** Score só tem linha de tendência com 2+ pontos. Day 1 mostra 3 pontos (30s, 5min, 15min). A partir do dia 2 é 1 ponto por dia (06:30 UTC).

### 9.3 — Cloudflare não puxa dados

1. **Token válido?** Admin → cliente → CF section → deve mostrar badge "conectado".
2. **Zona CF ativa?** Conferir no dashboard CF do cliente se status da zona é "Active".
3. **Celery beat rodando?** O job `pull-cloudflare-every-hour` é o responsável. Checar no Fly.io: `fly logs -a cyphron-backend | grep cloudflare`.

### 9.4 — Cliente não consegue logar

1. **Email confirmado?** Supabase rejeita login se email não foi confirmado. Conferir em `supabase.com/dashboard` → Auth → Users → status do usuário.
2. **Assinatura ativa?** Mesmo com login correto, o `ClientProtectedRoute` redireciona pra `/dashboard/assinatura-inativa` se subscription está `canceled` ou `unpaid`. Conferir em `/admin/clientes` a coluna **Assinatura**.

### 9.5 — Site do cliente aparece como "fora do ar" mas está no ar

Debug:

- **O endpoint cadastrado está correto?** Protocolo http/https certo, path certo.
- **Firewall bloqueia o Cyphron?** Os scans saem do IP do Fly.io. Se o cliente tem WAF de outro fornecedor (AWS, F5, etc) bloqueando, permitir IPs da região Fly GRU.
- **Rate limiting do próprio CF bloqueando?** Scans rodam a cada 3 min — se há regra CF limitando < 20 req/min do mesmo IP, vai bloquear periodicamente.

---

## 10. Manutenção da plataforma Cyphron

### 10.1 — Monitoramento do próprio serviço

Ironicamente o Cyphron não se monitora. Pra garantir que a plataforma está saudável:

- **Better Stack:** uptime do endpoint `https://api.cyphronsec.com/health` a cada 1 min.
- **Sentry:** todo erro em produção notifica Henrique por email imediato.
- **Fly.io Health Checks:** se o processo cair, Fly reinicia automaticamente.

### 10.2 — Backups

- **Supabase Free tier:** backup diário automático, retenção 7 dias. Pro tier (quando escalar) estende pra 30 dias.
- **Upstash Redis:** não precisa backup — conteúdo é cache temporário (fila Celery).
- **Uploads/arquivos:** por ora nenhum — PDFs de relatório são gerados sob demanda e não persistidos.

### 10.3 — Atualizações de dependência

Rotina trimestral sugerida:

- `pip list --outdated` no backend, atualizar com critério (priorizar SDKs de Stripe, Gemini, supabase-py).
- `npm outdated` no frontend.
- Rodar testes completos antes de subir.
- Deploy progressivo: primeiro backend, observar 24h, depois frontend.

### 10.4 — Rotação de secrets

Planejar rotação anual de:

- `SUPABASE_JWT_SECRET` (requer reconfigurar no Fly.io)
- `STRIPE_SECRET_KEY` (Stripe Dashboard → API Keys)
- `GEMINI_API_KEY` (Google AI Studio)
- Webhook secret do Stripe (Stripe Dashboard → Webhooks → cyphron webhook)

---

## 11. Referências rápidas (atalhos)

### Comandos Fly.io mais usados

```bash
fly logs -a cyphron-backend                    # tail de logs
fly ssh console -a cyphron-backend             # shell na VM
fly status -a cyphron-backend                  # status da app
fly deploy -a cyphron-backend                  # deploy manual
```

### Supabase queries úteis

Dentro do SQL Editor:

```sql
-- Listar clientes e assinaturas
SELECT c.id, c.name, c.email, s.status, s.current_period_end
FROM clients c
LEFT JOIN subscriptions s ON s.client_id = c.id
ORDER BY c.created_at DESC;

-- Ver alertas abertos por cliente
SELECT client_id, severity, alert_type, title, created_at
FROM alerts
WHERE status != 'resolved'
ORDER BY created_at DESC;

-- Conferir cooldowns de email ativos
SELECT * FROM alert_email_cooldowns
WHERE last_sent_at > NOW() - INTERVAL '6 hours';
```

### Stripe Dashboard — onde achar o quê

- **Clientes:** Customers
- **Assinaturas ativas:** Subscriptions
- **Webhooks + seu secret:** Developers → Webhooks
- **Produtos e preços:** Product Catalog
- **Test vs Live mode:** toggle no canto superior direito

---

## 12. Próximos passos conhecidos (backlog)

Itens sabidamente pendentes na plataforma, priorizar conforme necessário:

- Feature de **suspensão temporária** de cliente inadimplente (hoje só tem deletar ou deixar passar).
- Integração com **Contabilizei.bank** pra reconciliação automática de Pix recebidos.
- Feature de **convite de Member** do cliente pra ele adicionar outros usuários da empresa dele no dashboard (hoje só tem 1 usuário por cliente).
- **Self-serve signup** pro cliente criar conta sozinho — hoje tudo é gated via admin (decisão estratégica, pode mudar depois da [accelerator program]).
- Migração completa de **Stripe test pra live** assim que CNPJ sair.

---

Fim do documento. Última atualização: 2026-04-21.
