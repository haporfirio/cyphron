# Phase 11: Signup & Onboarding - Research

**Researched:** 2026-04-08
**Domain:** Invite-only client activation, landing page rewrite, guided tour, domain validation
**Confidence:** HIGH

## Summary

This phase converts the Cyphron client access model from self-service signup to invite-only. The operator pre-configures everything (domain, endpoints, monitors) via the existing admin panel, then sends an email invitation with a unique token. The client clicks the link, sets their password, sees a brief guided tour (3-4 screens), and lands on a dashboard already populated with real data.

The landing page at `/` is rewritten from scratch as an institutional showcase (no signup, no pricing, CTA = "Solicitar demonstracao"). The existing `/signup` route is removed or redirected. A new `/activate/:token` route handles the client password-setting flow.

**Primary recommendation:** Use a hybrid invite approach -- create the Supabase Auth user with `admin.create_user()` (no password, email confirmed), store a custom invitation token in a new `invitations` table, send a branded email with a link to `/activate/:token`. On activation, the frontend calls `supabase.auth.signInWithPassword()` is NOT used -- instead, `supabase.auth.updateUser({ password })` is called after session recovery from the invite link. Use `react-joyride` v3.x for the guided tour. Rewrite the landing page using existing shadcn/ui + framer-motion stack already in package.json.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Operador convida cliente via painel admin: clica "Convidar cliente", preenche email + nome da empresa. Sistema envia email com link unico (token com expiracao de 48h). Cliente clica, define senha, ativa conta.
- **D-02:** Operador pre-configura TUDO antes de convidar: dominio, endpoints, monitors. Quando cliente ativa conta, dashboard ja tem dados reais populados. Experiencia "wow" no primeiro acesso -- estrategico para retencao.
- **D-03:** Signup publico removido. Pagina /signup sera removida ou convertida para "Solicitar demonstracao". Nenhum usuario anonimo consegue criar conta sozinho.
- **D-04:** Landing page e vitrine institucional publica. Explica o Cyphron, gera credibilidade, CTA e "Solicitar demonstracao" (formulario de contato ou link WhatsApp). NAO tem signup/criar conta.
- **D-05:** Landing page existente (criada por AI Studio) sera REESCRITA DO ZERO. Motivo: elementos nao planejados ("14 dias gratis", signup publico, precos) que conflitam com o modelo de negocio. Estrutura nova alinhada ao planejamento GSD.
- **D-06:** Conteudo da landing: Hero com proposta de valor, features/pilares de seguranca, como funciona (3 passos), FAQ sobre o produto, CTA final. Sem precos, sem trial, sem signup.
- **D-07:** Primeiro acesso = ativacao simples (define senha via link) + tour guiado rapido (3-4 telas). Tour mostra highlights: "Seu score de seguranca", "Seus alertas", "Resumos da IA", "Configuracoes". Apos o tour, cliente cai no dashboard com dados reais.
- **D-08:** SEM wizard de configuracao para o cliente. Tudo ja foi configurado pelo operador. Cliente so consome dados, nao configura monitors.
- **D-09:** Quando operador adiciona dominio no painel, sistema valida alcancabilidade (HTTP check + DNS resolve). Ja existe infra similar no uptime monitor. Feedback imediato: "dominio acessivel" ou "dominio inacessivel".
- **D-10:** DNS TXT ownership verification (ONBRD-05) deferido para quando modelo mudar para self-service. Nao necessario no invite-only pois operador e confiavel.

### Claude's Discretion
- Design visual da landing page (componentes, layout, responsivo) -- seguir paleta Orbit Navy #0A1024 + Electric Blue #0066FF
- Template do email de convite (HTML, texto, branding Cyphron)
- Implementacao do tour guiado (biblioteca ou custom -- ex: react-joyride, custom overlay, ou intro.js)
- Endpoint de convite (POST /api/admin/invitations) -- schema, validacao, expiracao
- Tabela de invitations no banco (token, email, client_id, expires_at, used_at)
- Remocao/redirecionamento da pagina /signup existente

### Deferred Ideas (OUT OF SCOPE)
- **Self-service signup** -- Para quando tiver product-market fit e quiser escalar sem operador
- **Verificacao DNS TXT** (ONBRD-05) -- Necessario quando mudar para self-service
- **Selecao de plano no signup** (ONBRD-02) -- Pertence a Phase 12 (Billing)
- **Precos na landing page** -- So quando tiver planos definidos (Phase 12)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ONBRD-01 | Usuario pode ver landing page com info do produto e opcoes de plano | Landing page reescrita como vitrine institucional. "Opcoes de plano" deferido para Phase 12 -- landing mostra features sem precos per D-06. |
| ONBRD-02 | Usuario pode selecionar um plano durante o signup | **DEFERRED to Phase 12 (Billing).** Invite-only model has no plan selection at signup time. |
| ONBRD-03 | Apos signup, usuario e guiado por wizard de onboarding | Reinterpretado: apos ativacao (nao signup), cliente ve tour guiado rapido (3-4 telas) via react-joyride. Sem wizard de configuracao per D-08. |
| ONBRD-04 | Wizard valida alcancabilidade do dominio | Reinterpretado: validacao ocorre quando OPERADOR adiciona dominio (painel admin), nao durante onboarding do cliente. Reutiliza `_is_url_safe()` + httpx de `clients.py`. |
| ONBRD-05 | Usuario pode verificar propriedade do dominio via DNS TXT | **DEFERRED per D-10.** Nao necessario em modelo invite-only (operador e confiavel). |
| ONBRD-06 | Apos conclusao do onboarding, monitoramento inicia automaticamente | Reinterpretado: monitores ja iniciaram ANTES do convite (operador configura e ativa). Quando cliente ativa conta, dados ja estao populados per D-02. |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| react-joyride | 3.0.2 | Guided tour overlay (3-4 screens on first login) | Most popular React tour library, 400K+ weekly downloads, actively maintained (released 5 days ago), works with React 19 [VERIFIED: npm registry] |
| framer-motion | 12.38.0 | Landing page animations (already installed) | Already in package.json, used by existing landing components [VERIFIED: codebase] |
| shadcn/ui | 4.1.0 | UI components for landing + activation page (already installed) | Already in package.json, used across entire frontend [VERIFIED: codebase] |
| supabase_auth | 2.28.3 | Backend admin.invite_user_by_email / admin.create_user for invite flow | Already installed, has admin.invite_user_by_email and admin.generate_link methods [VERIFIED: pip show + method introspection] |
| secrets (stdlib) | Python 3.14 | Custom invitation token generation (token_urlsafe) | Python stdlib, cryptographically secure, standard pattern for invite tokens [VERIFIED: Python docs] |
| jinja2 | (already installed) | HTML email template rendering | Already used by `email.py` for notification templates [VERIFIED: codebase] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | (already installed) | Domain reachability validation (HTTP check) | When operator adds domain -- reuse existing `_is_url_safe()` + httpx pattern from `clients.py` [VERIFIED: codebase] |
| lucide-react | 0.577.0 | Icons for landing page and tour overlays | Already installed and used everywhere [VERIFIED: codebase] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| react-joyride | Custom overlay | More control, but 2-3x more code for spotlight, tooltip positioning, step management. Not worth it for 3-4 screens. |
| react-joyride | @reactour/tour | Similar features but smaller ecosystem. react-joyride is more mature and better documented. |
| Custom invite token | Supabase inviteUserByEmail | Supabase's built-in invite sends their own email template -- we lose branding control and Cyphron-branded email design per discretion area. Custom token gives full control. |
| Custom invite token | Supabase generate_link(type="invite") | Could generate a Supabase-managed invite link, but mixes Supabase session flow with custom business logic (48h expiry, used_at tracking). Custom token is simpler and more testable. |

**Installation:**
```bash
cd frontend && npm install react-joyride
```

No backend packages needed -- all dependencies already installed.

## Architecture Patterns

### Recommended Project Structure
```
backend/app/
  api/
    admin_invitations.py     # POST /api/admin/invitations (new)
  api/client_api/
    auth.py                  # Add GET /activate (verify token, activate account)
  models/
    invitation.py            # Invitation model (new)
  schemas/
    invitation.py            # Pydantic schemas (new)
  templates/email/
    invitation.html           # Branded invite email template (new)

frontend/src/
  pages/
    LandingPage.tsx          # REWRITTEN from scratch
    client/
      ActivatePage.tsx       # New: /activate/:token page
  components/
    landing/
      Hero.tsx               # REWRITTEN (remove signup CTA, add demo CTA)
      Features3Pillars.tsx   # REWRITTEN (keep concept, update content)
      HowItWorksSteps.tsx    # REWRITTEN (3 steps: contrate, monitore, proteja)
      FAQAccordion.tsx       # REWRITTEN (product FAQ, no pricing FAQ)
      CTAFinal.tsx           # REWRITTEN (CTA = Solicitar demonstracao)
      Navbar.tsx             # REWRITTEN (remove signup button, add login link)
      Footer.tsx             # Keep/adapt
    onboarding/
      GuidedTour.tsx         # New: react-joyride wrapper for first-login tour
```

### Pattern 1: Custom Invite Token Flow
**What:** Operator creates invitation from admin panel. Backend generates a cryptographic token, stores it in `invitations` table with 48h expiry, creates a Supabase Auth user (no password, email confirmed), and sends branded email with activation link.
**When to use:** Invite-only access model where operator controls who gets access.
**Example:**
```python
# Source: Python stdlib secrets + existing supabase_service.py pattern
import secrets
from datetime import datetime, timedelta

def create_invitation(email: str, client_id: int, db: AsyncSession) -> Invitation:
    token = secrets.token_urlsafe(32)  # 256-bit secure token
    expires_at = datetime.utcnow() + timedelta(hours=48)
    
    invitation = Invitation(
        token=token,
        email=email,
        client_id=client_id,
        expires_at=expires_at,
    )
    db.add(invitation)
    
    # Create Supabase Auth user without password (email pre-confirmed)
    from supabase_auth.types import AdminUserAttributes
    supabase = _get_supabase_admin()
    supabase.admin.create_user(AdminUserAttributes(
        email=email,
        email_confirm=True,  # Pre-confirm since operator is trusted
        app_metadata={"client_id": client_id},
    ))
    
    # Create ClientUser bridge record
    client_user = ClientUser(
        supabase_uid=str(auth_response.user.id),
        client_id=client_id,
        email=email,
        name=email.split("@")[0],  # Placeholder, updated on activation
        role=ClientUserRole.OWNER.value,
        is_active=False,  # Activated when password is set
    )
    db.add(client_user)
    await db.commit()
    
    return invitation
```

### Pattern 2: Client Activation Flow
**What:** Client clicks link from email, lands on `/activate/:token`. Frontend validates token via backend API, shows password-setting form. On submit, backend marks invitation as used, activates the ClientUser record, and the frontend signs in via Supabase.
**When to use:** First-time access for invited clients.
**Example:**
```typescript
// Source: Existing Supabase auth pattern from client-auth.ts
// Frontend: ActivatePage.tsx
async function handleActivate(token: string, password: string) {
  // 1. Backend validates token + sets password via Supabase admin
  const response = await fetch(`${API_BASE}/api/client/auth/activate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, password }),
  });
  
  if (!response.ok) throw new Error("Activation failed");
  const { email } = await response.json();
  
  // 2. Sign in with Supabase using the new password
  const { error } = await supabase.auth.signInWithPassword({ email, password });
  if (error) throw error;
  
  // 3. Redirect to dashboard (tour will start automatically on first visit)
  navigate("/dashboard");
}
```

### Pattern 3: Guided Tour on First Login
**What:** After activation, client lands on dashboard. If `is_first_login` flag is true, react-joyride tour starts automatically showing 3-4 highlight screens.
**When to use:** First-time dashboard access after account activation.
**Example:**
```typescript
// Source: react-joyride docs (https://react-joyride.com)
import Joyride, { type Step } from "react-joyride";

const TOUR_STEPS: Step[] = [
  {
    target: "[data-tour='score']",
    content: "Aqui esta seu Score de Seguranca. Quanto mais alto, mais seguro.",
    disableBeacon: true,
  },
  {
    target: "[data-tour='alerts']",
    content: "Alertas aparecem aqui quando detectamos algo no seu dominio.",
  },
  {
    target: "[data-tour='ai-summary']",
    content: "Resumos da IA explicam o que aconteceu em linguagem simples.",
  },
  {
    target: "[data-tour='settings']",
    content: "Configure suas preferencias de notificacao aqui.",
  },
];

function GuidedTour({ run, onFinish }: { run: boolean; onFinish: () => void }) {
  return (
    <Joyride
      steps={TOUR_STEPS}
      run={run}
      continuous
      showProgress
      showSkipButton
      callback={({ status }) => {
        if (status === "finished" || status === "skipped") onFinish();
      }}
      styles={{
        options: {
          primaryColor: "#0066FF",
          zIndex: 10000,
        },
      }}
    />
  );
}
```

### Pattern 4: Domain Reachability Validation (Operator-side)
**What:** When operator adds a domain in the admin panel wizard, backend validates the domain is reachable via HTTP check + DNS resolution before saving.
**When to use:** During operator's client onboarding wizard (existing OnboardingWizard.tsx).
**Example:**
```python
# Source: Existing pattern in backend/app/api/clients.py (validate_endpoint)
# Extend to also validate domain (not just endpoint URLs)
async def validate_domain_reachability(domain: str) -> tuple[bool, str | None]:
    """Check domain reachability: DNS resolve + HTTP GET."""
    import socket
    import httpx
    
    # Step 1: DNS resolution
    try:
        socket.getaddrinfo(domain, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror:
        return False, "Dominio nao resolve via DNS"
    
    # Step 2: HTTP check
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(f"https://{domain}")
            return True, None
    except httpx.ConnectError:
        # Try HTTP fallback
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                resp = await client.get(f"http://{domain}")
                return True, None
        except Exception:
            return False, "Dominio inacessivel via HTTP/HTTPS"
    except httpx.TimeoutException:
        return False, "Timeout ao acessar dominio"
```

### Anti-Patterns to Avoid
- **Letting client configure monitors:** D-08 is explicit -- client NEVER configures anything. All configuration is operator-side.
- **Using Supabase built-in invite email:** Loses branding control. Use custom email via existing SMTP infrastructure.
- **Storing plain invite tokens:** Always hash the token in the DB (store hash, send original to user). Compare via hash on activation.
- **Skipping SSRF protection on domain validation:** Must reuse `_is_url_safe()` pattern to prevent SSRF -- operator could accidentally add internal IPs.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Guided product tour | Custom spotlight + tooltip system | react-joyride v3.x | Step management, scroll-into-view, keyboard nav, accessibility -- all built-in. 3-4 screens not worth custom code. |
| Secure random tokens | Math.random or uuid4 | `secrets.token_urlsafe(32)` | Cryptographically secure, URL-safe encoding, Python stdlib. uuid4 is predictable if entropy is weak. |
| Email HTML templates | Inline HTML strings | Jinja2 templates (existing pattern) | Already using Jinja2 in `email.py`. Maintainable, testable, variables escaped. |
| Landing page animations | Custom CSS animations | framer-motion (already installed) | Already in package.json, used by existing components. Consistent animation patterns. |
| Form validation | Custom regex everywhere | Pydantic schemas (backend) + HTML5 validation (frontend) | Existing pattern. Pydantic for type safety, HTML5 for UX. |

**Key insight:** This phase is mostly about wiring together existing infrastructure (Supabase Auth, SMTP email, httpx validation, shadcn/ui) in a new flow. The only genuinely new library is react-joyride for the tour.

## Common Pitfalls

### Pitfall 1: Supabase User Created Without Password -- Login Fails
**What goes wrong:** `admin.create_user()` with no password creates a user that cannot sign in via `signInWithPassword()`. If the activation flow doesn't properly set the password via admin API first, the client gets stuck.
**Why it happens:** Supabase Auth requires a password for `signInWithPassword()`. Creating a user without one is valid but they can only sign in via magic link or after password is set server-side.
**How to avoid:** On activation, the backend MUST call `admin.update_user_by_id(uid, {"password": password})` BEFORE the frontend tries `signInWithPassword()`. Sequence: backend sets password -> frontend signs in.
**Warning signs:** "Invalid login credentials" error on the activation page after setting password.

### Pitfall 2: Token Expiry Race Condition
**What goes wrong:** Client starts filling the activation form, but the 48h token expires between page load and form submission.
**Why it happens:** Token validation only happens on initial page load, not on submit.
**How to avoid:** Validate token on BOTH page load (to show form or error) AND on form submission (to prevent stale activation). Return clear error message: "Convite expirado. Solicite um novo ao seu consultor."
**Warning signs:** Form renders normally but submission fails with cryptic error.

### Pitfall 3: Landing Page Elements Leaking to New Design
**What goes wrong:** Old landing components (SocialProof, Testimonials, ProductPreview) are referenced or imported accidentally in the new landing page.
**Why it happens:** D-05 says rewrite from scratch, but files coexist in the same directory during development.
**How to avoid:** Delete old landing components first (or move to a `_deprecated/` folder), THEN create new ones. Clear separation prevents accidental imports.
**Warning signs:** "Teste gratis por 14 dias" or "/signup" links appearing in the new landing.

### Pitfall 4: Missing `data-tour` Attributes
**What goes wrong:** react-joyride steps target CSS selectors that don't exist in the dashboard, so the tour shows nothing or errors.
**Why it happens:** Tour steps are defined in the tour component but the target elements are in different dashboard components (Overview, sidebar, etc.).
**How to avoid:** Add `data-tour="score"`, `data-tour="alerts"`, etc. to the actual dashboard components during this phase. Verify each selector exists before considering the tour complete.
**Warning signs:** Tour starts but no spotlight appears, or tour skips to the end immediately.

### Pitfall 5: Email Delivery Failure Silent
**What goes wrong:** SMTP send fails silently (no SMTP configured in dev, or credentials wrong), operator thinks invite was sent but client never receives it.
**Why it happens:** Existing email code logs warnings but doesn't raise errors when SMTP is unconfigured.
**How to avoid:** The invitation endpoint MUST return different responses for "invitation created + email sent" vs "invitation created + email NOT sent (SMTP unconfigured)". In dev, log the activation URL to console.
**Warning signs:** Operator invites client, gets success message, but client never receives email.

### Pitfall 6: ClientUser.is_active Not Checked in Auth Flow
**What goes wrong:** If a ClientUser is created with `is_active=False` during invitation, but the `get_current_client_user` dependency already checks `is_active`, the client can never sign in even after activation if the flag isn't flipped.
**Why it happens:** The existing auth dependency in `deps.py` line 122 checks `if not client_user or not client_user.is_active`.
**How to avoid:** The activation endpoint MUST set `is_active=True` on the ClientUser record as part of the atomic activation operation.
**Warning signs:** Client gets "User not found" error after successfully setting password.

## Code Examples

### Invitation Model (new)
```python
# Source: Existing model patterns from client.py, client_user.py
import datetime
from sqlalchemy import String, ForeignKey, func, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class Invitation(Base):
    __tablename__ = "invitations"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255))
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime.datetime] = mapped_column()
    used_at: Mapped[datetime.datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    
    client: Mapped["Client"] = relationship()
```

### Invitation Schema (new)
```python
# Source: Existing schema patterns from client_auth.py
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class CreateInvitationRequest(BaseModel):
    email: EmailStr
    client_id: int

class CreateInvitationResponse(BaseModel):
    message: str
    email: str
    expires_at: datetime
    email_sent: bool

class ActivateAccountRequest(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=2, max_length=255)

class ActivateAccountResponse(BaseModel):
    message: str
    email: str
```

### Branded Email Template
```html
<!-- Source: Existing pattern from templates/email/notification.html -->
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <style>
        body { font-family: -apple-system, sans-serif; background: #0A1024; color: #e2e8f0; margin: 0; padding: 20px; }
        .container { max-width: 600px; margin: 0 auto; background: #0f1729; border-radius: 12px; padding: 40px; border: 1px solid rgba(140,160,220,0.1); }
        .logo { text-align: center; margin-bottom: 24px; }
        .btn { display: inline-block; background: #0066FF; color: white; padding: 14px 32px; border-radius: 8px; text-decoration: none; font-weight: 600; }
        .footer { font-size: 13px; color: #888; border-top: 1px solid rgba(255,255,255,0.05); padding-top: 16px; margin-top: 32px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">
            <img src="{{ logo_url }}" alt="Cyphron" width="48" height="48" />
        </div>
        <h2 style="color: #F8FAFC; text-align: center;">Bem-vindo ao Cyphron</h2>
        <p>Ola {{ client_name }},</p>
        <p>Voce foi convidado para acessar o painel de monitoramento de seguranca da sua empresa. Seu ambiente ja esta configurado e monitorado.</p>
        <p style="text-align: center; margin: 32px 0;">
            <a href="{{ activation_url }}" class="btn">Ativar Minha Conta</a>
        </p>
        <p style="font-size: 14px; color: #94A3B8;">Este link expira em 48 horas. Se voce nao solicitou este acesso, ignore este email.</p>
        <div class="footer">
            Cyphron - Monitoramento Continuo de Seguranca<br>
            Este e um comunicado automatico. Para duvidas, entre em contato com seu consultor.
        </div>
    </div>
</body>
</html>
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Self-service signup (`ClientSignupPage`) | Invite-only via operator panel | Phase 11 (D-01) | Remove `/signup`, add `/activate/:token` |
| Client configures own domain/endpoints | Operator pre-configures everything | Phase 11 (D-02, D-08) | No wizard for client, tour only |
| Public landing with pricing + trial CTA | Institutional landing, demo CTA | Phase 11 (D-04, D-05, D-06) | Full rewrite of landing components |

**Deprecated/outdated:**
- `ClientSignupPage.tsx`: Will be removed (references "Crie sua conta gratis", "14 dias gratis")
- `clientSignup()` in `client-auth.ts`: Signup API function no longer needed
- `POST /api/client/auth/signup`: Endpoint replaced by invite activation flow
- Old landing components (SocialProof, Testimonials, CTA, Problem, TargetAudience, Features, HowItWorks): All contain conflicting messaging

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | react-joyride v3.x works with React 19 without issues | Standard Stack | LOW -- could need compatibility shim. Verify with quick prototype. |
| A2 | `admin.create_user()` with `email_confirm=True` and no password allows subsequent `update_user_by_id()` to set password | Architecture Pattern 1 | HIGH -- if this doesn't work, need alternate approach (generate_link with invite type). Test during implementation. |
| A3 | Supabase `signInWithPassword()` works immediately after `admin.update_user_by_id()` sets the password | Architecture Pattern 2 | MEDIUM -- there could be a propagation delay. Test during implementation. |

## Open Questions

1. **WhatsApp link vs Contact form for demo CTA?**
   - What we know: D-04 says "formulario de contato ou link WhatsApp"
   - What's unclear: Which one to implement (or both?)
   - Recommendation: Implement WhatsApp link (simpler, immediate -- `https://wa.me/55XXXXXXXXXXX`) as primary CTA, with a simple contact form as secondary. User can decide at review time.

2. **Logo asset for email template**
   - What we know: Logo exists at `frontend/src/assets/cyphron_logo/logo-icon.svg`
   - What's unclear: SVG cannot be reliably embedded in HTML emails. Need PNG version hosted at a public URL.
   - Recommendation: Use a data URI encoded PNG fallback for dev, plan for CDN-hosted logo in production.

3. **First-login detection mechanism**
   - What we know: Tour should only show on first visit after activation
   - What's unclear: Where to store "has_seen_tour" flag
   - Recommendation: Use `localStorage` key (`cyphron_tour_completed`). Simple, no backend needed. If client clears browser, tour shows again -- acceptable UX.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.14 | Backend | Yes | 3.14 | -- |
| supabase_auth | Invite flow | Yes | 2.28.3 | -- |
| SMTP server | Email delivery | Conditional (via .env) | -- | Log activation URL to console in dev |
| react-joyride | Guided tour | Not yet installed | 3.0.2 (npm) | Custom overlay (not recommended) |
| httpx | Domain validation | Yes | (bundled) | -- |

**Missing dependencies with no fallback:** None -- all critical deps available.

**Missing dependencies with fallback:**
- react-joyride: Needs `npm install react-joyride` in frontend directory. No fallback needed, straightforward install.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 (asyncio_mode=auto) |
| Config file | `backend/pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `cd backend && python -m pytest tests/test_invitations.py -x` |
| Full suite command | `cd backend && python -m pytest tests/ -x --timeout=30` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ONBRD-01 | Landing page renders at / with institutional content | manual (visual) | Manual browser check | N/A |
| ONBRD-03 | Tour starts on first login after activation | manual (visual) | Manual browser check | N/A |
| ONBRD-04 | Domain reachability validated when operator adds domain | unit | `python -m pytest tests/test_domain_validation.py -x` | No -- Wave 0 |
| ONBRD-06 | Monitors already running when client activates | integration | `python -m pytest tests/test_invitations.py -x` | No -- Wave 0 |
| D-01 | Invitation created with 48h expiry token | unit | `python -m pytest tests/test_invitations.py::test_create_invitation -x` | No -- Wave 0 |
| D-01 | Activation sets password and activates account | unit | `python -m pytest tests/test_invitations.py::test_activate_account -x` | No -- Wave 0 |
| D-01 | Expired token rejected on activation | unit | `python -m pytest tests/test_invitations.py::test_expired_token -x` | No -- Wave 0 |
| D-09 | Domain HTTP check + DNS resolve | unit | `python -m pytest tests/test_domain_validation.py -x` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_invitations.py -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_invitations.py` -- covers invitation CRUD, token validation, activation flow, expiry
- [ ] `tests/test_domain_validation.py` -- covers domain reachability checks (HTTP + DNS)

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | Yes | Supabase Auth (existing) + invite token with 48h expiry + password min 8 chars |
| V3 Session Management | Yes | Supabase JWT sessions (existing from Phase 9) |
| V4 Access Control | Yes | Operator-only invitation creation (existing get_current_user dependency) |
| V5 Input Validation | Yes | Pydantic schemas for all new endpoints + EmailStr validation |
| V6 Cryptography | Yes | `secrets.token_urlsafe(32)` for tokens, SHA-256 hash stored in DB (never store plaintext token) |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Invite token brute force | Spoofing | 256-bit token (secrets.token_urlsafe(32)), rate limit activation endpoint |
| Invite token replay | Tampering | Mark token as `used_at` on first use, reject reuse |
| Expired token bypass | Elevation | Server-side expiry check on both validation AND activation (not just client-side) |
| SSRF via domain validation | Tampering | Reuse `_is_url_safe()` which rejects private/reserved/loopback/link-local IPs |
| Mass invite abuse | DoS | Rate limit POST /api/admin/invitations (e.g., 10/minute) |
| Landing page form injection | Tampering | CTA is WhatsApp link (no form processing backend) or simple mailto -- no user input stored |
| Token leakage in logs | Info Disclosure | Never log full token, only first 8 chars for debugging |

## Sources

### Primary (HIGH confidence)
- **Codebase inspection** -- All existing patterns verified by reading actual source files: `supabase_service.py`, `clients.py` (validate_endpoint), `email.py`, `deps.py`, `client_user.py`, `App.tsx`, `ClientsPage.tsx`, `OnboardingWizard.tsx`
- **npm registry** -- react-joyride v3.0.2 verified via `npm view react-joyride version` [VERIFIED: npm registry]
- **pip registry** -- supabase_auth v2.28.3 verified via `pip show supabase-auth` [VERIFIED: pip show]
- **Python introspection** -- `SyncGoTrueAdminAPI` methods confirmed: create_user, invite_user_by_email, generate_link, update_user_by_id [VERIFIED: runtime introspection]
- **Python docs** -- `secrets.token_urlsafe()` [CITED: docs.python.org/3/library/secrets.html]

### Secondary (MEDIUM confidence)
- **Supabase docs** -- invite_user_by_email, generate_link, admin.createUser [CITED: supabase.com/docs/reference/python/auth-admin-inviteuserbyemail]
- **Supabase discussion #20333** -- Password set after invite flow [CITED: github.com/orgs/supabase/discussions/20333]
- **react-joyride docs** -- API usage, Step interface, callback status [CITED: react-joyride.com]

### Tertiary (LOW confidence)
- **react-joyride + React 19 compatibility** -- Not explicitly verified. The library was updated 5 days ago (v3.0.2) which suggests active maintenance, but React 19 support not explicitly confirmed in release notes. [ASSUMED]

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all core deps already in codebase except react-joyride (verified on npm)
- Architecture: HIGH -- patterns derived from existing codebase (supabase_service.py, clients.py, email.py)
- Pitfalls: HIGH -- derived from code reading (deps.py is_active check, email silent failure pattern)
- Invite flow Supabase integration: MEDIUM -- create_user without password + update_user_by_id for password needs runtime testing (A2, A3)

**Research date:** 2026-04-08
**Valid until:** 2026-05-08 (stable stack, no fast-moving dependencies)
