# CYPHRON → Open Source Vitrine Profissional (B+)

**Data:** 2026-04-22
**Autor:** Henrique Almeida Porfirio
**Status:** Design aprovado em brainstorm; spec revisado e refinado com as 4 recomendações do spec reviewer (ordem de hardening, decisão history rewrite, método de scrub de `.planning/`, pipeline de review do README)

## Contexto

Em 2026-04-21 o projeto CYPHRON sofreu um pivot estratégico: deixou de ser tentativa de negócio e passou a ser **ativo de portfólio e carreira**. O novo norte é carreira internacional em cybersecurity (EUA / Europa / Canadá), começando por vagas Jr / Estágio 100% remoto.

Este documento define **o que o projeto vira como open source**, **o que é cortado** e **como a transição é feita**, de forma que o resultado sirva como vitrine profissional em LinkedIn e processos seletivos, sem custo operacional contínuo relevante.

## Objetivo

Reposicionar o repositório `cyphron` como **vitrine profissional open source** pública, preservando o máximo de valor técnico construído sem incorrer em custos contínuos.

Público-alvo da vitrine (em ordem de prioridade):

1. Recrutadores de vagas Jr / Estágio em cybersecurity (EUA / Europa / Canadá / remoto).
2. Hiring managers técnicos que avaliam código, arquitetura e decisões.
3. Pares e rede profissional em LinkedIn.

O objetivo **não** é atrair usuários, contribuidores ou adoção. É mostrar capacidade técnica ponta-a-ponta (full-stack + AppSec + DevOps + planejamento).

## Decisão de arquitetura — B+

Três alternativas foram discutidas no brainstorm:

| Opção | Live demo interativo? | Custo mensal | Trabalho extra | Ajuste ao objetivo |
|-------|-----------------------|--------------|----------------|--------------------|
| A — Manter produção atual | Sim, real | ~R$72 | Zero | Custo desalinhado com o pivot |
| B — Showcase 100% estático | Não | R$0 | Baixo | Subaproveita a landing |
| **B+ — Landing viva, app off** | Parcial (só landing) | ~R$5 (domínio) | Baixo | **Escolhido** |
| C — Híbrido demo público | Sim, modo read-only fake | ~R$0 | 2–3 dias | Overkill pra Jr |

**Escolha: B+.** Entrega quase todo o valor visual de C sem o custo nem o esforço de implementar um "demo mode". Para vagas Jr, README + GitHub + Loom + landing clicável já coloca o candidato no topo da distribuição.

## O que entra no ar

### Produção live (Vercel, grátis)
- Landing page (`/`) — conta a história do produto visualmente.
- Páginas estáticas adjacentes que já existem (pricing, FAQ, etc.) ficam como são, mas apenas em modo leitura.
- Domínio `cyphronsec.com` permanece apontando para o Vercel.

### Público no GitHub (repo passa a ser público)
- Todo o código: frontend, backend, workers, migrations, testes.
- Pasta `.planning/` com todas as fases (1 a 19) e artefatos de planejamento. É diferencial raríssimo em Jr, mostra SDLC real.
- Workflows de CI/CD.
- README novo, forte, em inglês (veja seção abaixo).
- Licença MIT (padrão portfolio, permissiva).

## O que sai do ar

### Infra paga, desligada
- **Fly.io** — backend API + worker Celery: desligar app e cancelar billing.
- **Supabase** — se em tier pago, degradar pra free. Caso contrário, pausar.
- **Upstash Redis** — pausar / free tier.
- **Cloudflare** — plano free mantém. CF Access mantido até a app `/admin` sair do ar; em seguida, revogar aplicação Access.
- **Better Stack / Sentry** — pausar integrações pagas, manter free tiers se fizer sentido pra portfolio.
- **Domínio** — mantido. É o artefato mais barato e visível da vitrine.

### Frontend deployado
- Rotas `/admin/*` e `/dashboard/*` — **removidas do build de produção**. Tentativas de acessar retornam 404 ou redirect pro GitHub.
- Botão "Login" da landing — substituído por "View on GitHub" apontando pro repo.
- Qualquer CTA de "Start free trial", "Sign up", etc. — reescrito pra "See the code" / "Watch demo".

### Integrações externas
- Stripe — credenciais revogadas. Produtos/preços podem permanecer no Stripe dashboard, mas não são mais usados.
- Gmail SMTP — App password revogada.
- Webhook Busca — desativado.
- Qualquer API key de serviço externo (NVD, etc.) — revogada e removida de secrets.

## Segurança antes de tornar o repo público

Item mais crítico da transição. Nada aqui é negociável.

### Ordem de operações (não-interleavável)

A sequência abaixo é **estritamente ordenada**. Cada passo precisa estar 100% concluído antes do próximo. Pular ou paralelizar aumenta risco de exposição.

1. **Freeze de commits tocando secrets.** A partir deste ponto, nenhum commit novo introduz credenciais, mesmo "temporárias".
2. **Rotacionar TODAS as credenciais na origem**, com checklist rastreável. Lista mínima:
   - Stripe — revogar secret + publishable keys + webhook signing secrets
   - Supabase — reset service role key, anon key, database password
   - Gmail SMTP — revogar App Password; gerar nova se ainda necessária localmente
   - Upstash Redis — rotate REST tokens
   - Cloudflare — API tokens, CF Access client secrets, Turnstile secret
   - Fly.io — auth tokens, app secrets
   - Sentry — DSN + auth tokens
   - Better Stack — source tokens
   - NVD API key (e qualquer outra feed externa usada)
   - JWT secret do backend (reset local, novo valor em `.env.example` é placeholder óbvio)
3. **Scan de secrets na history completa** com `gitleaks detect --log-opts="--all"` e `trufflehog git file://. --only-verified`.
4. **Decisão de history rewrite** (ver subseção abaixo).
5. **Scrub de `.planning/`** (ver subseção abaixo).
6. **Confirmar zero dados reais** em seeds, fixtures e testes (emails de clientes, CNPJs, nomes).
7. **Remover rotas `/admin/*` e `/dashboard/*`** do build de produção; reescrever CTA "Login" → "View on GitHub".
8. **Tear down de infra paga** (Fly backend/worker, Supabase pago → free, Upstash pago → free). CF Access aplicação da app privada é revogada **depois** que o deploy já não serve mais aquelas rotas.
9. **Smoke test local final**: clone limpo em diretório novo → `docker compose up` sobe a stack usando apenas `.env.example`.
10. **Flip de visibilidade do repo pra público** no GitHub.
11. **QA pós-publicação (primeiras 72h)**: monitorar cyphronsec.com (landing), tentativas de acesso a `/admin`/`/dashboard` devem retornar 404 limpo.

### History rewrite — decisão travada

Abordagem escolhida: **`git filter-repo` com fallback pra squash se necessário**.

- **Default path — `git filter-repo`**: preserva a narrativa dos 19 phases no commit history, que é valor de portfólio irreplacável (hiring manager vê SDLC real acontecendo em commits, não um dump). Aceitável contanto que o scan do passo 3 saia limpo após o filter.
- **Escape hatch — repo novo com squash inicial**: só se `filter-repo` deixar resíduo ambíguo OU quebrar history de forma que nem `git log` funcione direito. Perde-se narrativa; ganha-se garantia absoluta.
- **Regra de decisão**: rodar `filter-repo` → rescan com gitleaks + trufflehog → se ambos limpos e `git log` íntegro, segue esse caminho. Caso contrário, fresh squash.
- **Procedimento**: fazer TUDO num clone `--mirror` separado; só `push --force` pro origin depois de validado.

### Scrub de `.planning/` — método concreto

A pasta tem conteúdo denso com possíveis referências pessoais. Método:

1. **Montar lista de termos a substituir** em `scrub-terms.txt` local — arquivo mantido fora do repo público (adicionar ao `.gitignore`), nunca commitado:
   - Nomes próprios: [ex-partner], tio EUA (se citado por nome), mentor FIAP ([FIAP mentor] — decidir se mantém com consentimento ou substitui), contatos [accelerator program], nomes de clientes de teste.
   - Emails pessoais de terceiros.
   - CNPJs, telefones, endereços.
   - URLs internas de staging/dev com tokens embutidos.
2. **Sweep automatizado** com `grep -rni -f scrub-terms.txt .planning/` pra mapear ocorrências.
3. **Substituição programática** com placeholders neutros: `[partner]`, `[mentor]`, `[test-client]`, `[ex-stakeholder]`.
4. **Review manual dos arquivos de alto sinal**: phase READMEs, audits, decision logs, retros. São o que o recruiter mais tende a abrir.
5. **Spot-check final**: 10% dos arquivos da pasta amostrados aleatoriamente e lidos integralmente.
6. **Henrique é o único nome próprio preservado** (autor/maintainer do projeto).

### Governance docs

`CODEOWNERS`, `SECURITY.md`, `CONTRIBUTING.md` — criar com política realista ("este repositório é um portfólio; issues/PRs podem não ser respondidos; sem SLA; sem commitment de manutenção"). `SECURITY.md` deixa claro canal de report mas sem promessa de bounty ou response time.

## Narrativa (README + LinkedIn)

### README (inglês, raiz do repo)

Estrutura alvo:

1. **One-liner** — "Automated CVE surveillance & alerting platform for small IT service providers. Built solo, end-to-end, as a commercial attempt; now open-sourced as a portfolio artifact."
2. **Why it exists / Why it's open source now** — narrativa honesta do pivot: o que eu aprendi construindo isso, por que desliguei a tentativa comercial, por que abro agora.
3. **What it does** — bullet list + 1 imagem da landing + vídeo Loom embedado (~3 min) passeando por admin e dashboard do cliente.
4. **Architecture** — diagrama (texto ASCII ou imagem) + stack breakdown: React/TS, FastAPI/Python, Postgres/Supabase, Redis/Upstash, Celery, Cloudflare (Access + CDN), Fly.io, Sentry, Better Stack.
5. **Security posture** — seção dedicada: auth (JWT + CF Access dual-layer), threat modeling por fase, secrets management, dependency scanning, SAST, audit log. **Esta é a seção que um hiring manager AppSec vai ler com atenção.**
6. **How to run locally** — `docker compose up` + `.env.example` + seed script. Deve realmente funcionar num clone limpo.
7. **Project planning artifacts** — breve introdução à pasta `.planning/` e por que ela está no repo (SDLC visível).
8. **License** — MIT.
9. **Status** — "No longer maintained commercially. Portfolio artifact."

### Revisão do README — pipeline travado

Ambiguidade removida: o README passa por **dois gates obrigatórios, nessa ordem**, antes de marcar done.

1. **Self-check estruturado do Henrique** com checklist objetivo: one-liner clareza, pivot narrativa honesta, Architecture diagram legível sem contexto prévio, Security posture cobre os 5 eixos (auth, threat modeling, secrets, dep scanning, audit log), "How to run locally" reproduzível, Status seção não deixa dúvida sobre manutenção.
2. **Review automatizado pelo agente `code-reviewer`** (via Claude Code / superpowers) com prompt focado em: clareza técnica, gaps que um hiring manager AppSec notaria, overclaim/underclaim, coesão entre seções, typos e inglês idiomático.

Revisão por peer cyber humano (colega ex-HealthTech, mentor FIAP) fica como **ganho social opcional**, não gating. Se acontecer, é bônus pra visibilidade; se não acontecer, não segura a publicação.

### LinkedIn

Posts separados, não parte deste spec. Mas o spec reserva: o conteúdo da landing + do README é **matéria-prima** pra 2–3 posts de LinkedIn após a publicação.

### Loom

Vídeo único, ~3 min, roteiro:
- 0:00–0:30 — landing, contexto ("what this was").
- 0:30–1:30 — admin panel (criar cliente, configurar alerts, ver dashboard do admin).
- 1:30–2:30 — dashboard do cliente (wizard de onboarding, CVE feed, configurações).
- 2:30–3:00 — fecha com "why I open-sourced" + link pro GitHub.

## Escopo explícito do que **não** será feito

YAGNI ruthlessly:

- **Sem demo mode / read-only fake data** (isso era opção C; foi rejeitado).
- **Sem tentativa de atrair contribuidores** (sem roadmap público, sem good-first-issues, sem Discord/Slack).
- **Sem rebranding ou renomeação** do projeto.
- **Sem reescrita de arquitetura** pra "ficar mais bonita no GitHub". O código vai como está, com suas decisões e trade-offs visíveis.
- **Sem tradução do código ou dos planos pra inglês** — só o README raiz é inglês.
- **Sem tirar Stripe / CF Access / integrações "sofisticadas" do código** só porque estão off. Elas são evidência de skill; ficam como referência técnica.
- **Sem suporte a issues / PRs** prometido. Política do SECURITY.md / README deixa claro.

## Critérios de sucesso

A transição é bem-sucedida quando:

1. Repo `cyphron` está público em GitHub com README, Loom e licença MIT.
2. `cyphronsec.com` serve a landing page no Vercel, sem rotas de app quebradas.
3. Infra paga (Fly, Supabase pago, Upstash pago, SMTP Gmail, Stripe) está desligada e zero R$ recorrente além do domínio.
4. `gitleaks` / `trufflehog` rodam limpos na history.
5. Nenhum dado pessoal real de terceiros (emails, CNPJs, nomes de clientes reais) está exposto.
6. `docker compose up` num clone limpo sobe a stack localmente usando `.env.example`.
7. README passou nos dois gates definidos (self-check estruturado + review do agente `code-reviewer`), sem findings HIGH abertos.

## Decisões adiadas (não bloqueantes)

Estas decisões saem do escopo deste spec e podem ser endereçadas depois que a vitrine estiver no ar:

- Se o repo fica no GitHub pessoal do Henrique ou em uma org separada.
- Se a landing deve ganhar um banner tipo "Open source portfolio artifact — not accepting signups".
- Se CNPJ é cancelado ou mantido dormente (contexto do pivot, fora deste escopo técnico).
- Timing exato de cada post de LinkedIn.

## Riscos

| Risco | Probabilidade | Impacto | Mitigação |
|-------|---------------|---------|-----------|
| Secret vazado na history ao publicar | Média | Alto | Rotacionar TUDO antes de publicar + gitleaks/trufflehog + history rewrite se necessário |
| Landing ficar com botões de login quebrados | Média | Médio | Build de produção remove rotas `/admin` e `/dashboard`; QA manual antes de mergear |
| `docker compose up` não subir num clone limpo | Média | Médio | Testar em worktree isolada ou VM limpa antes de marcar done |
| README ficar fraco / genérico | Média | Alto | Pipeline de dois gates: self-check estruturado + review do agente `code-reviewer`; peer humano fica como bônus opcional |
| Cold start / 404 atrapalhar a landing | Baixa | Baixo | Vercel grátis é suficiente; monitorar nas primeiras 72h pós-go-live |

## Próximos passos

Depois do approve deste spec, o fluxo é:

1. Plano de implementação detalhado via skill `superpowers:writing-plans`.
2. Execução em fase dedicada (Fase 20 ou avulsa, a definir no plano).
3. Depois da publicação do repo: ajuste de LinkedIn + posts + começo da aplicação pra vagas Jr remotas.

Em paralelo ao trabalho desta vitrine, mantêm-se ativos:

- Curso Red Hat (deadline ~2026-05-14) — prioridade zero.
- Security+ (SY0-701) — começa logo após Red Hat, ~4–5 semanas com 6–7 h/dia disponíveis.
