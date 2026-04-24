# Fase 13 — Estabilizacao e Auditoria Final

## Objetivo
Garantir que TODO o sistema Cyphron funciona de ponta a ponta, sem erros, sem inconsistencias, sem features quebradas. Preparar a plataforma para apresentacao na [accelerator program] e futuro deploy em producao.

## Contexto
- Assessoria [accelerator program] iniciada (R$4500, 2 meses)
- Nenhum deploy em producao ainda — foco e deixar tudo 100% local primeiro
- Fase 12 (admin panel + billing) concluida com varios bugs corrigidos na verificacao
- AI migrada de OpenRouter para Google Gemini
- Template PDF redesenhado (dark theme, sem graficos)
- Landing page com mudancas unstaged pendentes

## Escopo

### 13-01: QA Funcional — Fluxo Operador
- Login operador (/admin/login)
- Todas as abas do admin: Metricas, Clientes, Planos, Sistema, Configuracoes
- CRUD de planos (criar, editar, desativar)
- Envio de convite para cliente
- Envio de checkout link
- Troca de senha do operador
- Logout

### 13-02: QA Funcional — Fluxo Cliente
- Recebimento de convite + ativacao de conta
- Login cliente (/login)
- Dashboard: Visao Geral (score, alertas, resumo IA, indicadores)
- Alertas: listagem com filtros
- Resumos AI: diarios + advisor mensal
- LGPD: cards por artigo
- Relatorios: listagem + download PDF
- Configuracoes: perfil, notificacoes, "Meu Plano"
- Logout

### 13-03: QA Funcional — Celery/Monitores
- Verificar que todas as 15 tasks agendadas do Beat rodam sem erro
- Uptime monitor: check a cada 3 min
- SSL/Domain/Blacklist monitors
- Score calculator
- AI summary generation (Gemini)
- Report generation mensal
- Alert email grouping
- Purge tasks (logs, audit, sessions, monitor results)

### 13-04: Auditoria de Seguranca (OWASP/DAST)
- Revisar TODOS os endpoints para:
  - Autenticacao obrigatoria (nenhum endpoint aberto sem querer)
  - IDOR prevention (client_id sempre do JWT, nunca da URL)
  - Rate limiting configurado
  - SQL injection (parametros sanitizados)
  - XSS (output encoding)
  - CSRF (cookies SameSite=Strict)
  - Headers de seguranca (CSP, X-Frame-Options, etc.)
- RLS policies no Supabase
- Secrets nao expostos no frontend
- .env nao commitado

### 13-05: Consistencia de Dados e Migracao
- Verificar que todas as migrations estao aplicadas e em ordem
- Verificar que o schema do banco bate com os models Python
- Verificar que nao existem colunas orfas ou tabelas fantasma
- Testar seed de operadores
- Verificar integridade referencial (FKs)

### 13-06: Landing Page
- Finalizar componentes unstaged (BeforeAfter, GradientMesh, ProblemStats, ProductPreview, Testimonials)
- Verificar responsividade
- Verificar links e CTAs
- Performance (bundle size, lazy loading)

### 13-07: Limpeza de Codigo
- Remover arquivos mortos (AppShell, Navbar antigo, paginas legadas)
- Remover imports nao usados
- Verificar console.log/console.warn esquecidos
- Verificar TODOs/FIXMEs no codigo
- Garantir que nao existem dois sistemas fazendo a mesma coisa

### 13-08: Documentacao Minima
- README atualizado com instrucoes de setup
- Credenciais de teste documentadas
- Fluxo de onboarding documentado
- Endpoints da API listados

## Criterios de Sucesso
- Zero erros 500 em qualquer fluxo normal
- Operador consegue gerenciar clientes, planos e sistema sem erros
- Cliente consegue ver dashboard, alertas, relatorios, LGPD e configuracoes
- PDF gera corretamente com dados reais
- Monitores Celery rodam sem excecao
- Nenhuma vulnerabilidade OWASP Top 10 nos endpoints
- Codigo limpo, sem arquivos mortos ou duplicacoes

## Dependencias
- Docker Compose rodando (Redis, Celery, PostgreSQL via Supabase)
- Gemini API key configurada
- Supabase project ativo

## Notas
- NAO adicionar features novas nesta fase
- NAO fazer deploy nesta fase
- Foco exclusivo em qualidade, estabilidade e seguranca
- Landing page e a unica excecao (finalizar o que ja existe)
