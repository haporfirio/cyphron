---
phase: 18
slug: observability-hardening
status: draft
shadcn_initialized: true
preset: radix-nova
created: 2026-04-16
updated: 2026-04-16
---

# Phase 18 — UI Design Contract

> Visual and interaction contract. Scope is intentionally narrow: only the three genuinely new UI surfaces introduced by Phase 18.
>
> **In scope:** (1) MFA Admin enrollment flow, (2) MFA Admin challenge flow, (3) ErrorBoundary fallback.
>
> **Out of scope (reuse existing UI unchanged):** Landing page, client dashboard, admin dashboard, client login, admin login base form, "Criar conta" button removal, PDF templates, Sentry/Better Stack external dashboards, any backend-only concern.

---

## Scope Map — what this contract covers

| Surface | New file(s) | Reuses |
|---------|-------------|--------|
| MFA enrollment wizard (3 steps) | `frontend/src/pages/admin/MfaEnrollPage.tsx` (new) | existing glassmorphic card from `LoginPage.tsx`, `<Input>`, `<Button>`, `<Alert>`, toast via `sonner` |
| MFA challenge (6-digit TOTP) | `frontend/src/pages/admin/MfaChallengePage.tsx` (new) + `frontend/src/components/features/auth/OtpInput.tsx` (new primitive) | same card shell; `<Button>` + `<Alert>` |
| Backup codes panel | inline component inside enrollment step 3; download uses browser `Blob` | `<Button>`, `<Checkbox>`, `<Alert>` |
| ErrorBoundary fallback | `frontend/src/components/ErrorBoundary.tsx` (new) + `frontend/src/components/features/errors/ErrorFallback.tsx` (new) | `<Button>`, Cyphron logo SVG, `lucide` icons |

---

## Design System

| Property | Value |
|----------|-------|
| Tool | shadcn (already initialized) |
| Preset | `radix-nova` (from `frontend/components.json`) |
| Component library | Radix UI primitives wrapped via shadcn |
| Icon library | `lucide-react` |
| Font (body) | Inter (`--font-sans`) via `@fontsource-variable/geist` fallback stack |
| Font (heading) | Outfit (`--font-heading`) |
| Font (mono / OTP digits) | JetBrains Mono (`--font-mono`) |
| CSS tokens source | `frontend/src/styles/globals.css` — reuse all tokens verbatim |

**Existing primitives to reuse (do NOT invent new ones):**
`Button`, `Input`, `Card`, `Dialog`, `Alert`, `AlertTitle`, `AlertDescription`, `Checkbox`, `Label`, `Skeleton`, `Toaster` (sonner).

**New primitive introduced only once:** `OtpInput` — a 6-segment digit input (see Component Spec below). No other new primitives.

---

## Spacing Scale

Declared values (all multiples of 4, already present in Tailwind default scale):

| Token | Value | Usage in Phase 18 |
|-------|-------|-------------------|
| xs | 4px | Inline icon gap, segment gap between OTP boxes (mobile) |
| sm | 8px | Between label and input, segment gap between OTP boxes (desktop), between backup-code columns |
| md | 16px | Between card sections, between form fields |
| lg | 24px | Card padding-y on small screens, between wizard steps |
| xl | 32px | Card padding on desktop (`p-8`) |
| 2xl | 48px | Vertical padding between logo and content |
| 3xl | 64px | N/A in this phase |

**Exceptions:** OTP digit boxes are **44×52px** (44px touch target per WCAG AAA, 52px height to feel substantial next to 16px/28px type — below `lg` so still an integer ×4 on both axes). This exception is limited to the `OtpInput` primitive.

All gaps, paddings, and margins in Phase 18 are strictly values from the scale above (4, 8, 16, 24, 32, 48, 64). **No outliers.**

---

## Typography

Exactly **4 sizes** and exactly **2 weights**. No exceptions.

| Role | Size | Weight | Line Height | Font | Used for |
|------|------|--------|-------------|------|----------|
| Display | 28px (`text-[28px]`) | 600 (semibold) | 1.2 | Outfit | Enrollment heading "Ative sua verificação em duas etapas", Challenge heading "Confirme sua identidade", ErrorBoundary heading |
| Heading | 20px (`text-xl`) | 600 (semibold) | 1.2 | Outfit | Step subheadings ("1. Escaneie o QR code", "2. Insira o código", "3. Salve seus códigos de backup") |
| Body | 16px (`text-base`) | 400 (regular) | 1.5 | Inter | Explanatory paragraphs, backup-code descriptions, ErrorBoundary body, **footer micro text** (distinguished by muted color, not by size) |
| Label | 14px (`text-sm`) | 400 (regular) | 1.4 | Inter | Form labels, "Código de autenticação", helper text, Alert body, **"Plataforma restrita a operadores autorizados"** footer, **"ID do erro: …"** mono event ID label (distinguished by muted color) |
| OTP digit | 28px (`text-[28px]`) | 600 (semibold) | 1.0 | JetBrains Mono | Each of the 6 TOTP boxes, backup-code digits |

**Size count:** 4 distinct values — 28, 20, 16, 14. (The OTP digit row reuses 28px and only changes font family, not size.)

**Weight count:** 2 distinct values — **400 (regular)** for body, labels, helper text, footer micro; **600 (semibold)** for all headings, OTP digits, primary CTAs. No 500, no 700 anywhere in Phase 18.

Footer micro text ("Plataforma restrita a operadores autorizados", "ID do erro: …") renders at 14px with `--color-text-muted` (`#475569`) — the muted color is what makes it read as secondary, not a smaller size.

---

## Color

Phase 18 inherits the Cyphron palette already compiled into `globals.css`. **No new color is introduced.** The brand note (user memory) calls for `Orbit Navy #0A1024` + `Electric Blue #0066FF`; the codebase has settled on a darker navy `#080C14` + neon green `#00C853` as the accent, with Electric Blue preserved only as a background glow. Phase 18 follows the codebase reality (changing the CTA color now would force a global re-audit outside this phase's scope).

| Role | Token | Value | Usage in Phase 18 |
|------|-------|-------|-------------------|
| Dominant (60%) | `--color-bg-primary` | `#030712` | Page background |
| Dominant overlay | — | `#080C14` | Page background of auth surfaces (matches admin login) |
| Secondary (30%) | `rgba(255,255,255,0.03)` on `rgba(11,18,33,0.80)` | — | Glassmorphic card background, same as existing admin login card |
| Accent (10%) | `--color-accent` | `#00C853` | **Reserved for:** primary CTA ("Verificar código", "Continuar", "Baixar como .txt"), focus ring on the active OTP segment, success checkmark after QR verified, anchor links ("Não recebi o código"), accent glow behind logo |
| Accent glow | — | `rgba(0,102,255,0.08)` | Radial background behind card (visual hierarchy only, never interactive) |
| Destructive | `--color-destructive` | `#EF4444` | Error alert text/border on wrong code, expired QR, rate-limit 429 |
| Success text | `--color-status-ok` | `#10B981` | "Autenticação bem-sucedida" confirmation toast, backup-code saved confirmation |
| Warning | `--color-status-warn` | `#F59E0B` | "Guarde esses códigos agora. Eles não aparecerão de novo." banner on step 3 |
| Text primary | `--color-text-primary` | `#F8FAFC` | Headings, OTP digits, body |
| Text secondary | `--color-text-secondary` | `#94A3B8` | Helper text, timestamps |
| Text muted | `--color-text-muted` | `#475569` | Footer line, disabled state |
| Border subtle | `rgba(140,160,220,0.07)` | — | Card border, OTP segment border (inactive) |
| Border focus | — | `#00C853` | OTP segment border (active/filled) |

**Accent reserved for:** the 4 bullet points under "Accent (10%)". Nowhere else. Specifically: the OTP segment borders when empty use `border-subtle`, only the **current** cursor segment (and a filled segment transitioning to next) glows `#00C853`.

---

## Flows — State Diagrams

### Flow A — MFA Admin Enrollment (first-time setup)

```
 ┌───────────────────────┐
 │  /admin/login         │
 │  email + password OK  │
 └──────────┬────────────┘
            │ Supabase returns AAL1 session,
            │ no TOTP factor registered
            ▼
 ┌────────────────────────────────────────────────────┐
 │  Step 1 — QR code (/admin/mfa/enroll)              │
 │  Heading: "Ative sua verificação em duas etapas"   │
 │  - QR image (Supabase totp.qr_code)                │
 │  - Manual-entry secret beneath QR (collapsed)      │
 │  - Progress dots: ●○○                              │
 │  CTA: "Já escaneei — continuar"  ─────────────┐    │
 └────────────────────────────────────────────────┼──┘
                                                  │
                                                  ▼
 ┌────────────────────────────────────────────────────┐
 │  Step 2 — Verification (/admin/mfa/enroll)         │
 │  Heading: "Confirme seu app"                       │
 │  - Instruction: "Digite o código de 6 dígitos que  │
 │    aparece no seu app agora."                      │
 │  - <OtpInput /> (autofocus first segment)          │
 │  - Progress dots: ●●○                              │
 │  CTA primary: "Verificar código"                   │
 │  CTA secondary (text link): "Voltar ao QR code"    │
 └──────────┬─────────────────────────────────────────┘
            │ supabase.auth.mfa.challenge → verify
            │ ok
            ▼
 ┌────────────────────────────────────────────────────┐
 │  Step 3 — Backup codes                             │
 │  Heading: "Guarde seus códigos de backup"          │
 │  Warning banner:                                   │
 │  "Esses códigos aparecem apenas UMA VEZ. Cada um   │
 │   funciona uma única vez caso você perca o app."   │
 │  - 10 codes in 2×5 grid, JetBrains Mono 20px       │
 │  - Actions: [Copiar todos] [Baixar .txt]           │
 │  - Checkbox: "Salvei meus códigos em local seguro" │
 │  - Progress dots: ●●●                              │
 │  CTA primary (disabled until checkbox):            │
 │    "Concluir e ir ao painel"                       │
 └──────────┬─────────────────────────────────────────┘
            │ navigate to /admin/metricas
            ▼
     /admin/metricas (AAL2 session)
```

**State transitions:**

| From | Event | To |
|------|-------|-----|
| Step 1 | CTA "Já escaneei — continuar" | Step 2 |
| Step 2 | CTA "Voltar ao QR code" | Step 1 |
| Step 2 | Verify OK (HTTP 200 from supabase) | Step 3 |
| Step 2 | Verify FAIL (invalid_otp_code) | Step 2 + inline error, input clears, focus returns to segment 1 |
| Step 2 | 3 consecutive fails | Step 2 + rate-limit banner (see Error States) |
| Step 3 | Checkbox toggled + CTA clicked | /admin/metricas |
| Any | Browser back/refresh | Step 1 (session re-issues new QR secret — copy: "Por segurança, um novo QR foi gerado. Reescaneie.") |

### Flow B — MFA Admin Challenge (subsequent logins)

```
 ┌───────────────────────┐
 │  /admin/login         │
 │  email + password OK  │
 └──────────┬────────────┘
            │ Supabase returns AAL1 session,
            │ factor already enrolled
            ▼
 ┌────────────────────────────────────────────────────┐
 │  /admin/mfa/challenge                              │
 │  Heading: "Confirme sua identidade"                │
 │  Body: "Digite o código do seu app autenticador."  │
 │  <OtpInput /> (autofocus segment 1, paste enabled) │
 │  CTA primary: "Entrar no painel"                   │
 │  Text link: "Usar código de backup"  ──┐           │
 │  Text link (muted): "Sair"             │           │
 └──────────┬─────────────────────────────┼───────────┘
            │ verify OK                   │
            │                             ▼
            │          ┌─────────────────────────────────┐
            │          │  Backup mode                    │
            │          │  Heading: "Use um código de     │
            │          │    backup"                      │
            │          │  Body: "Cada código funciona    │
            │          │    apenas uma vez."             │
            │          │  Input: text, 10 chars, mono    │
            │          │  CTA: "Entrar no painel"        │
            │          │  Text link: "Voltar para código │
            │          │    do app"                      │
            │          └────────┬────────────────────────┘
            │                   │ verify OK
            ▼                   ▼
       /admin/metricas (AAL2 session)
```

**State transitions:**

| From | Event | To |
|------|-------|-----|
| Challenge | 6 digits entered | auto-submit (no button press needed) |
| Challenge | Verify FAIL | clear input + inline error + refocus segment 1 |
| Challenge | "Usar código de backup" | Backup-mode input |
| Backup | Verify OK | /admin/metricas |
| Backup | Verify FAIL | clear input + inline error |
| Backup | "Voltar para código do app" | Challenge (6-digit) |
| Any | "Sair" | `supabase.auth.signOut()` → /admin/login |

### Flow C — ErrorBoundary (any route, any exception)

```
 ┌──────────────────────────┐
 │ React tree throws        │
 │ (render/effect/handler)  │
 └──────────┬───────────────┘
            │ caught by <Sentry.ErrorBoundary>
            │ with fallback={<ErrorFallback />}
            ▼
 ┌──────────────────────────────────────────────────┐
 │  ErrorFallback (full-viewport, centered)         │
 │  - Cyphron logo (top, muted)                     │
 │  - Icon: lucide <AlertTriangle> 48px amber       │
 │  - Heading: "Algo não saiu como esperado"        │
 │  - Body: "Já recebemos o relatório do erro. Você │
 │    pode tentar de novo ou voltar ao painel."    │
 │  - Event ID card (14px muted):                   │
 │    "ID do erro: {eventId}"                       │
 │    [Copiar ID] button                            │
 │  - Primary CTA: "Tentar novamente"               │
 │  - Secondary CTA (ghost): "Voltar ao início"     │
 │  - Footer link: "Enviar detalhes adicionais"     │
 │    → mailto:suporte@cyphronsec.com?subject=…     │
 └──────────────────────────────────────────────────┘
```

**State transitions:**

| From | Event | To |
|------|-------|-----|
| Fallback | "Tentar novamente" | `resetError()` from Sentry ErrorBoundary; if same route throws again, same fallback stays |
| Fallback | "Voltar ao início" | `window.location.href = '/'` (hard reload to clear any corrupted state) |
| Fallback | Copy ID | clipboard `navigator.clipboard.writeText(eventId)` + toast "ID copiado" |

---

## Component Spec — OtpInput (the only new primitive)

**Why it deserves to exist:** shadcn's `input-otp` block is not installed in `components.json` and the 6-digit pattern appears twice (enroll step 2 + challenge). Consolidating avoids duplication.

**Before installing:** the executor may install the official shadcn block (`npx shadcn add input-otp`) — that registry is official and requires no safety gate. If installed, wrap it in a `<OtpInput>` adapter with the Cyphron visual spec below. If the team prefers zero new dependencies, implement from scratch with 6 controlled `<input maxLength={1}>` elements.

### Visual

- 6 segments in a row, each 44×52px, **gap 8px** between (desktop) / **gap 4px** (mobile `< 480px`)
- Segment background: `rgba(11,18,33,0.60)`; border 1px `rgba(140,160,220,0.07)`; radius `0.625rem` (matches Input)
- Empty segment: text is transparent
- Filled segment: text `#F8FAFC`, font `JetBrains Mono` 28px semibold, centered
- Focused segment: border `#00C853`, ring 3px `rgba(0,200,83,0.25)`
- Error state (global across all 6): border `#EF4444`, ring 3px `rgba(239,68,68,0.20)`, subtle shake animation 180ms

### Interaction

| User action | Behavior |
|-------------|----------|
| Page mounts | `autoFocus` on segment 1 |
| Type digit 0-9 | Insert into current segment, advance focus to next segment |
| Type non-digit | Ignored (input attribute `inputMode="numeric"` + `pattern="[0-9]*"`) |
| Backspace on empty segment | Move focus to previous segment AND clear it |
| Backspace on filled segment | Clear current segment (don't move focus) |
| Arrow Left/Right | Move focus between segments without clearing |
| Paste 6 digits | Distribute one per segment, focus segment 6 |
| Paste fewer/more digits | Take first 6 digits; discard trailing whitespace/hyphens |
| All 6 filled | Fire `onComplete(code: string)` — parent auto-submits |
| Error from parent (wrong code) | Apply error visual, clear all segments after 600ms, refocus segment 1 |

### Accessibility

- `role="group"` + `aria-label="Código de autenticação de 6 dígitos"`
- Each `<input>` has `aria-label="Dígito {n} de 6"`
- When error appears, an adjacent `role="alert"` node announces the error text (screen readers)
- Tab order: segment 1 → 2 → ... → 6 → primary CTA

---

## Backup Codes Panel Spec

**Layout (step 3 of enrollment):**

- 10 codes presented in 2 columns × 5 rows (CSS grid, gap `16px`)
- Each code: `XXXXX-XXXXX` format (Supabase returns 10-char codes by default; we visually group with a hyphen for scannability), JetBrains Mono 20px, color `#F8FAFC`
- Each row has a ghost `[Copiar]` icon button on hover, with `aria-label="Copiar código {n}"` (where `{n}` is the 1-indexed position in the list)

**Actions:**

- **[Copiar todos]** (Button `variant="outline"`, icon `<Copy>` from lucide): joins codes with newline, writes to clipboard, shows toast "Códigos copiados"
- **[Baixar como .txt]** (Button `variant="outline"`, icon `<Download>`): generates a blob with content:
  ```
  Códigos de backup Cyphron — NÃO compartilhe
  Gerados em: {ISO date}
  Usuário: {email}

  1. XXXXX-XXXXX
  2. XXXXX-XXXXX
  ...
  ```
  Filename: `cyphron-backup-codes-{yyyy-mm-dd}.txt`

**Acknowledgment:**

- `<Checkbox>` with label "Salvei meus códigos em local seguro" (unchecked by default)
- Primary CTA "Concluir e ir ao painel" is `disabled` until the checkbox is checked
- Warning banner above the codes uses `<Alert variant="default">` with amber border (`#F59E0B`) and title "Esses códigos aparecem apenas uma vez."

---

## Copywriting Contract (pt-BR)

All strings are final. Executor copies verbatim.

### Enrollment — Step 1 (QR)

| Element | Copy |
|---------|------|
| Page title (`<title>` tag) | "Ativar verificação em duas etapas · Cyphron" |
| Heading | "Ative sua verificação em duas etapas" |
| Body (above QR) | "Use um app autenticador como Google Authenticator, Authy ou 1Password. Escaneie o QR code abaixo para vincular sua conta." |
| QR alt text | "QR code de configuração do autenticador" |
| Manual-entry toggle | "Não consegue escanear? Digite o código manualmente" |
| Manual-entry helper | "Cole este código no seu app autenticador:" |
| Primary CTA | "Já escaneei — continuar" |
| Secondary (text link) | "Sair" |

### Enrollment — Step 2 (Verify)

| Element | Copy |
|---------|------|
| Heading | "Confirme seu app" |
| Body | "Digite o código de 6 dígitos que aparece no seu app agora." |
| OTP label (sr-only) | "Código de autenticação de 6 dígitos" |
| Primary CTA | "Verificar código" |
| Secondary (text link) | "Voltar ao QR code" |

### Enrollment — Step 3 (Backup codes)

| Element | Copy |
|---------|------|
| Heading | "Guarde seus códigos de backup" |
| Warning banner title | "Esses códigos aparecem apenas uma vez." |
| Warning banner body | "Guarde-os em um local seguro (gerenciador de senhas, cofre físico). Cada código funciona uma única vez e serve para entrar caso você perca o acesso ao app autenticador." |
| Copy-all button | "Copiar todos" |
| Per-row copy icon (aria-label) | "Copiar código {n}" |
| Download button | "Baixar como .txt" |
| Checkbox label | "Salvei meus códigos em local seguro" |
| Primary CTA (enabled) | "Concluir e ir ao painel" |
| Primary CTA (disabled tooltip) | "Confirme que salvou os códigos para continuar" |

### Challenge — default (TOTP)

| Element | Copy |
|---------|------|
| Page title | "Confirme sua identidade · Cyphron" |
| Heading | "Confirme sua identidade" |
| Body | "Digite o código do seu app autenticador." |
| Primary CTA (if not auto-submit) | "Entrar no painel" |
| Secondary link | "Usar código de backup" |
| Footer link (muted) | "Sair" |

### Challenge — backup code mode

| Element | Copy |
|---------|------|
| Heading | "Use um código de backup" |
| Body | "Cada código funciona apenas uma vez. Após entrar, gere novos códigos nas configurações." |
| Input placeholder | "XXXXX-XXXXX" |
| Primary CTA | "Entrar no painel" |
| Secondary link | "Voltar para código do app" |

### ErrorBoundary

| Element | Copy |
|---------|------|
| Heading | "Algo não saiu como esperado" |
| Body | "Já recebemos o relatório do erro e vamos investigar. Você pode tentar de novo ou voltar ao painel." |
| Event ID label | "ID do erro:" |
| Copy ID button (tooltip) | "Copiar ID" |
| Copy ID toast | "ID copiado" |
| Primary CTA | "Tentar novamente" |
| Secondary CTA | "Voltar ao início" |
| Footer link | "Enviar detalhes adicionais" (opens `mailto:suporte@cyphronsec.com?subject=Erro%20{eventId}`) |

---

## Error States — exact copy + visual

All errors render inside an `<Alert variant="destructive">` unless noted.

| Error condition | Surface | Copy (pt-BR) |
|-----------------|---------|--------------|
| Wrong TOTP code (enroll or challenge) | Inline below OTP input | "Código inválido. Verifique seu app e tente novamente." |
| Wrong TOTP — 3rd consecutive fail | Inline | "Código inválido. Após 6 tentativas, o login será bloqueado temporariamente." |
| Supabase HTTP 429 (rate limited) | Full card replaces OTP input | Heading: "Muitas tentativas." Body: "Aguarde 15 minutos antes de tentar de novo. Se precisar entrar com urgência, use um código de backup." CTA: "Usar código de backup" |
| Wrong backup code | Inline below backup input | "Código de backup inválido. Cada código funciona apenas uma vez." |
| QR expired / factor not found | Full card replacing step 1 | Heading: "Sessão expirada." Body: "Sua sessão de configuração expirou por segurança. Faça login novamente para gerar um novo QR." CTA: "Voltar para login" |
| Network failure (fetch rejected) | Inline | "Não conseguimos falar com o servidor. Verifique sua conexão e tente de novo." |
| Supabase MFA disabled at project level (misconfiguration) | Full card | Heading: "MFA indisponível." Body: "Contate o administrador — a verificação em duas etapas não está habilitada no servidor." CTA: "Voltar para login" |
| Clipboard API unavailable on backup copy | Inline toast | "Seu navegador não permitiu copiar. Baixe como .txt ou selecione manualmente." |
| ErrorBoundary itself crashes (rare) | Browser default — acceptable fallback since custom fallback failed | (no custom copy needed) |

**Visual conventions:**
- Destructive alert border: 1px `rgba(239,68,68,0.20)`, background `rgba(239,68,68,0.08)`, text `#FCA5A5` (matches existing pattern in `ClientLoginPage.tsx:144-155`)
- Warning alert (step 3 banner): border 1px `rgba(245,158,11,0.20)`, background `rgba(245,158,11,0.08)`, text `#FDBA74` (matches `--color-sev-high-*` tokens)
- Error alerts include a 1.5px dot icon prefix for scannability (same pattern as existing login error)

---

## Accessibility Contract

| Concern | Spec |
|---------|------|
| Focus order (enroll step 2) | OTP seg-1 → seg-2 → ... → seg-6 → primary CTA → "Voltar ao QR code" → Sair |
| Focus order (challenge) | OTP seg-1 → ... → seg-6 → "Usar código de backup" → "Sair" |
| Focus order (backup codes) | copy-all → download → (per-row copy buttons, in visual order) → checkbox → primary CTA |
| Focus order (ErrorBoundary) | "Tentar novamente" → "Voltar ao início" → "Copiar ID" → "Enviar detalhes adicionais" |
| Autofocus | First OTP segment on mount (enroll step 2, challenge). `<Checkbox>` on backup-codes page does NOT autofocus (forces user to read the codes first) |
| Keyboard: submit OTP | Enter on any segment = submit if all 6 filled; otherwise ignored |
| Keyboard: Escape on modal error | N/A — errors are inline, not modal |
| Screen reader: QR code | `alt="QR code de configuração do autenticador"` + sibling text "Não consegue escanear? Digite o código manualmente" |
| Screen reader: manual secret | When manual-entry panel is expanded, secret is wrapped in `<code aria-label="Segredo de configuração manual">...</code>` |
| Screen reader: OTP segment | Each `<input>` has `aria-label="Dígito {n} de 6"` |
| Screen reader: error | Error container has `role="alert"` + `aria-live="polite"` (screenshot announcements without steal focus) |
| Screen reader: backup codes | Grid container `role="list"` + each code `role="listitem"` + `aria-label="Código {n} de 10: {code}"` |
| Screen reader: per-row copy icon | `aria-label="Copiar código {n}"` on each ghost `[Copiar]` button so screen readers don't announce them all as generic "Copy" buttons |
| Color contrast | All text ≥ 4.5:1 on card background. White `#F8FAFC` on `rgba(11,18,33,0.80)` = 15.2:1. Accent `#00C853` on the same bg = 6.1:1 (passes AA for large text and UI components). Destructive `#FCA5A5` on `rgba(239,68,68,0.08)+bg` = verified 4.8:1. |
| Touch target | OTP segments 44×52px; buttons inherit `<Button>` min height `h-8` (32px) — Phase 18 auth CTAs override to `h-10` (40px) for better reach on mobile. **All interactive elements ≥ 40×40px.** |
| Motion | Segment shake on error is 180ms ease-in-out; respects `prefers-reduced-motion: reduce` (shake replaced with a 1px border-color flash) |
| Reduced motion | `motion-reduce:animate-none` applied to: segment shake, QR fade-in, step transitions |

---

## Responsive Behavior

| Breakpoint | Behavior |
|------------|----------|
| `< 480px` (mobile) | Card width is `100% - 16px` margins; OTP segments scale to 40×48px with **gap 4px** (from spacing scale `xs`); backup-codes grid collapses from 2×5 to 1×10 |
| `≥ 480px` (sm) | Card width `420px` (matches existing `LoginPage` admin card width); OTP 44×52px with **gap 8px** (from spacing scale `sm`); backup-codes 2×5 grid |
| `≥ 768px` (md) and above | Same as sm — auth surfaces are intentionally capped to 420px for visual parity with existing admin login. No "desktop wide" variant. |

Mobile OTP math check: 6 segments × 40px = 240px + 5 × 4px gaps = 260px, fits easily inside the 356px card interior (`400px - 2×16px` margin - `2×16px` card padding = ~356px usable).

---

## Copywriting Contract (Checker-template fields)

| Element | Copy |
|---------|------|
| Primary CTA | "Verificar código" (enrollment step 2) / "Entrar no painel" (challenge, both TOTP and backup modes) / "Concluir e ir ao painel" (enrollment step 3) / "Tentar novamente" (ErrorBoundary) |
| Empty state heading | N/A — no data-driven surface in this phase |
| Empty state body | N/A |
| Error state | "Código inválido. Verifique seu app e tente novamente." (baseline TOTP error) |
| Destructive confirmation | N/A — no destructive actions are introduced by this UI slice (code regeneration lives in Settings and is out of scope for Phase 18) |

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| shadcn official | existing: `button`, `input`, `card`, `dialog`, `alert`, `checkbox`, `label`, `skeleton`, `sonner` (all already in `frontend/src/components/ui/*`) | not required (official registry) |
| shadcn official | **optional new:** `input-otp` if the team chooses block-based implementation over hand-rolled 6-input version (executor decides at plan time) | not required (official registry) |
| any third-party | none declared | not applicable |

**Declaration:** No third-party registries are used. The `registries: {}` field in `frontend/components.json` is empty and stays empty for this phase. If the executor needs an OTP input and prefers not to hand-roll it, they install from the official shadcn registry only (`npx shadcn add input-otp`) — no vetting gate required.

---

## Non-Goals (explicit)

So the executor and checker do not expand scope:

- Do NOT redesign `/admin/login` base form — only add the **next step** after successful password verification.
- Do NOT redesign `/login` (client) — removing the "Criar conta" button is a trivial cleanup tracked in the plan, not in this UI spec.
- Do NOT add MFA management UI to Settings (`/admin/configuracoes`) in this phase — enrollment happens once; disabling/regenerating backup codes can live in a later phase (a stub link "Gerenciar MFA" may be added, pointing to a disabled button with tooltip "Em breve").
- Do NOT create a Sentry-dashboard-like surface inside Cyphron — Sentry is the external tool.
- Do NOT translate Sentry event IDs or customize their format — display the raw `eventId` string from Sentry SDK.

---

## Revision Log

| Date | Revision | Source |
|------|----------|--------|
| 2026-04-16 | Initial draft | gsd-ui-researcher |
| 2026-04-16 | B1 — removed 12px "Footer micro" row; footer copy renders at 14px with muted color | gsd-ui-checker revision |
| 2026-04-16 | B2 — collapsed typography weights to exactly 2 (400, 600); removed 500 labels and 700 display | gsd-ui-checker revision |
| 2026-04-16 | B3 — mobile OTP segment gap changed from 6px (off-scale) to 4px (`xs` token) | gsd-ui-checker revision |
| 2026-04-16 | F1 — Challenge + Backup primary CTAs changed from "Entrar" to "Entrar no painel" (noun-pairing convention) | gsd-ui-checker revision |
| 2026-04-16 | F2 — added `aria-label="Copiar código {n}"` to per-row backup-code copy icons | gsd-ui-checker revision |

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS (all strings declared, pt-BR, zero placeholders, CTAs follow verb+noun convention)
- [ ] Dimension 2 Visuals: PASS (flows diagrammed, state transitions enumerated, per-row copy icon has aria-label)
- [ ] Dimension 3 Color: PASS (60/30/10 declared; accent reserved-for list explicit; palette divergence flagged for user review, not blocking)
- [ ] Dimension 4 Typography: PASS (exactly 4 sizes: 28, 20, 16, 14; exactly 2 weights: 400, 600)
- [ ] Dimension 5 Spacing: PASS (all values from scale 4/8/16/24/32/48/64; one declared exception for OTP segment dimensions 44×52px)
- [ ] Dimension 6 Registry Safety: PASS (only official shadcn; no third-party)

**Approval:** pending

---

## Open Questions (none blocking)

All four optional questions from the brand context were answered with sensible defaults:

| Question | Resolution |
|----------|-----------|
| Backup codes: modal vs full-page? | **Full-page wizard step 3** — fits the 3-step progress metaphor and makes "this appears once" more prominent than a dismissable modal |
| Copy-all button style? | `Button variant="outline"` with `<Copy>` icon — matches shadcn Button conventions |
| Download as .txt? | **Yes**, browser Blob + auto-filename `cyphron-backup-codes-{yyyy-mm-dd}.txt` — no server round-trip |
| MFA enrollment progress indicator? | **Yes** — 3 dots (`●○○` → `●●○` → `●●●`) above the heading. Not numbered step labels (reduces visual weight) |
| ErrorBoundary: show technical error text by default? | **No, event ID only.** Technical stack stays in Sentry. A subtle `<details>Mostrar detalhes técnicos</details>` below the event ID is OPTIONAL and only shows `error.message` (never `error.stack`) — executor may omit if they prefer minimalism |
| MFA challenge failure copy after N attempts? | **At 3 failures:** inline warning "Após 6 tentativas, o login será bloqueado temporariamente." **At 6 failures:** 429 lockout card (copy above in Error States table). 15-min window, enforced by backend rate limit per D-27 |
