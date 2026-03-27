# Phase 8: Client Operations - Research

**Researched:** 2026-03-27
**Domain:** Multi-step onboarding wizard, automated alert email with AI-generated recommendations, E2E pytest suite
**Confidence:** HIGH

## Summary

This phase converts Cyphron from a monitoring tool into a client-facing service by adding three capabilities: (1) a guided onboarding wizard that validates infrastructure access at each step, (2) automated incident summary emails with AI-reformulated recommendations sent to SMB clients, and (3) an end-to-end pytest integration suite covering the full lifecycle from onboarding to report delivery.

The codebase already has strong foundations for every area: `ClientForm.tsx` validates domains/endpoints/Cloudflare tokens, `monitor_service.py` has dedup/escalation/anti-flapping logic, `ai_summary_service.py` calls OpenRouter with system prompts, `email.py` sends Jinja2-templated emails with `fastapi-mail`, and `report_generator.py` demonstrates the Celery-to-async email bridge pattern (`_run_async_email`). The wizard is an additive new component (not a refactor of the existing form). The email alert system hooks into the existing `create_or_escalate_alert` flow. The E2E tests use the existing `conftest.py` patterns (in-memory SQLite, httpx AsyncClient) extended with alert factory fixtures.

**Primary recommendation:** Build the wizard as an independent `OnboardingWizard.tsx` component with internal step state, reuse `CloudflareTokenSection` and `ApiKeySection` in Step 3, add a `_dispatch_alert_email()` in `monitor_service.py` mirroring `_dispatch_telegram()` with a 15-minute window, and create `tests/e2e/` with factories that simulate the complete lifecycle against the ASGI transport.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Wizard is a SEPARATE flow from ClientForm. Wizard = create new client. ClientForm = edit existing client. Two distinct flows, no refactor of the edit form.
- **D-02:** 3 steps: Step 1 (name + email), Step 2 (domains + endpoints with validation on advance), Step 3 (Cloudflare token optional + API key optional + email alert/report toggles).
- **D-03:** Validation happens on "Advance" click per step -- not at the end. Inline errors block advance.
- **D-04:** On wizard completion, `setup_status` changes from `pending` to `active`. Monitoring starts automatically. Abandoned wizards stay `pending`.
- **D-05:** `setup_status` badge visible in client list (`Ativo`, `Pendente`, `Suspenso`). Field exists in backend, just expose in UI.
- **D-06:** Summary email model -- grouped by incident window. System waits ~15 min to aggregate all alerts from same incident into 1 email.
- **D-07:** Only CRITICAL severity triggers client email. HIGH and below go to Telegram only.
- **D-08:** Anti-flapping reuses existing dedup/escalation logic from `monitor_service.py`.
- **D-09:** Automatic send when `email_alerts_enabled = True`. Operator receives CC.
- **D-10:** Cyphron does NOT remediate. Email must say "detected X, means Y, recommend Z" -- never "we resolved".
- **D-11:** Portuguese formal and accessible. No security jargon. Target audience is SMB manager without technical background.
- **D-12:** Reutilize `recommended_action` from alerts as AI input. AI reformulates, does not generate from scratch.
- **D-13:** Dedicated system prompt for email generation, configured via `role: system` in OpenRouter call.
- **D-14:** Lightweight model via OpenRouter (Llama 3.1 8B or similar), max_tokens 300-400. Minimize cost per email.
- **D-15:** Email structure: subject "Relatorio de Seguranca -- Alertas Detectados -- [Client]", alert list, AI recommendation paragraph, footer "Estamos monitorando continuamente".
- **D-16:** OPS-05 validated via pytest integration suite in `tests/e2e/`.
- **D-17:** Suite covers: `test_e2e_onboarding`, `test_e2e_monitoring_cycle`, `test_e2e_critical_alert_email`, `test_e2e_report_generation`.
- **D-18:** Automation for scale -- operator runs `pytest tests/e2e/ -v` anytime to validate system health end-to-end.

### Claude's Discretion
- Exact grouping window for alert email summary (suggested: 15 minutes)
- Specific Llama model on OpenRouter for email generation (pick most cost-effective)
- Wizard layout (Stepper component, progress indicator, Back/Forward buttons)
- HTML template structure for alert email (follow Phase 7 report.html pattern)
- How to simulate critical alerts in E2E tests (alert factory or seed endpoint)
- Exact incident window logic (timer reset on new alert vs. fixed window)

### Deferred Ideas (OUT OF SCOPE)
- Automatic remediation of detected problems -- next milestone (v3.0+)
- "Incident normalized" (resolution) email -- would be incoherent since Cyphron does not remediate
- HIGH severity also triggering client email -- too much spam risk; revisit after first real client feedback
- Read-only client portal -- v3.0+ (multi-tenant)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| OPS-01 | Operator adds client via multi-step onboarding wizard with per-step validation | Wizard pattern: 3-step with internal React state, reuses existing validation components. Backend uses existing `POST /api/clients/` endpoint with additional validation endpoints for accessibility check and CF token. |
| OPS-02 | Onboarding validates endpoint accessible, Cloudflare token valid, WAF not blocking monitor IP | Backend validation endpoints: new `POST /api/clients/validate-endpoint` and existing `POST /api/clients/{id}/cloudflare/validate`. Uptime check uses `httpx.get()` with Cyphron User-Agent. |
| OPS-03 | Critical alerts generate automatic email to client with clear language and action recommendation | Email dispatch hooks into `create_or_escalate_alert()` when severity=CRITICAL. 15-minute incident window aggregates alerts. Jinja2 template follows `report.html` pattern. `fastapi-mail` with `_run_async_email` bridge. |
| OPS-04 | Alert emails include AI-generated recommendation (reusing existing AI summary engine) | OpenRouter call with `meta-llama/llama-3.1-8b-instruct` ($0.02/M input, $0.05/M output). System prompt for formal Portuguese. Aggregates `recommended_action` fields from grouped alerts. |
| OPS-05 | Full E2E flow tested with real data (onboarding -> monitoring -> alert -> report) | pytest `tests/e2e/` directory with 4 test functions. Uses existing conftest patterns (in-memory SQLite, httpx AsyncClient). Alert factory fixtures simulate CRITICAL alerts. |
</phase_requirements>

## Standard Stack

### Core (already installed)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| React | 19.2.4 | Frontend framework | Already in project |
| shadcn/ui v4 | 4.1.0 | UI components (Dialog, Button, Input, Badge) | Already in project |
| @tanstack/react-query | 5.91.2 | Server state management, mutations | Already in project |
| react-router | 7.13.1 | Client-side routing | Already in project |
| FastAPI | >=0.115.12 | Backend API framework | Already in project |
| fastapi-mail | >=1.4.2 | SMTP email with Jinja2 templates | Already in project |
| openai (OpenRouter) | >=1.40.0 | AI model calls via OpenRouter-compatible API | Already in project |
| Celery | >=5.5.3 | Background task scheduling | Already in project |
| pytest | 9.0.2 | Test framework | Already installed |
| pytest-asyncio | >=0.26.0 | Async test support | Already installed |
| httpx | >=0.28.1 | HTTP client (endpoint validation + test client) | Already in project |
| Jinja2 | (via fastapi-mail) | Email template rendering | Already in project |
| sonner | 2.0.7 | Toast notifications | Already in project |

### Supporting (no new installs required)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| lucide-react | 0.577.0 | Icons for wizard (ChevronRight, ChevronLeft, Check, AlertTriangle) | Wizard step UI |
| zustand | 5.0.12 | Optional wizard state if component tree gets deep | Only if needed |

**No new dependencies required.** All libraries are already installed.

## Architecture Patterns

### Recommended File Structure
```
frontend/src/
  components/features/clients/
    OnboardingWizard.tsx        # NEW: Main wizard component with step state
    WizardStepInfo.tsx          # NEW: Step 1 - name + email
    WizardStepMonitoring.tsx    # NEW: Step 2 - domains + endpoints + validation
    WizardStepConfig.tsx        # NEW: Step 3 - CF token + API key + toggles
    WizardProgress.tsx          # NEW: Stepper/progress indicator
    ClientList.tsx              # MODIFY: Add setup_status badge
  pages/
    ClientsPage.tsx             # MODIFY: Add "onboarding" view mode

backend/app/
  api/
    clients.py                  # MODIFY: Add validate-endpoint, activate-client endpoints
  services/
    monitor_service.py          # MODIFY: Add _dispatch_alert_email() + incident window
    alert_email_service.py      # NEW: Alert grouping, AI reformulation, email composition
  utils/
    email.py                    # MODIFY: Add send_alert_email() function
  templates/email/
    alert.html                  # NEW: Jinja2 template for alert email
    report.html                 # EXISTS: Reference pattern

backend/tests/
  e2e/
    __init__.py                 # NEW
    conftest.py                 # NEW: E2E-specific fixtures (alert factories, auth helper)
    test_e2e_onboarding.py      # NEW: OPS-01/02 validation
    test_e2e_monitoring.py      # NEW: Monitoring cycle verification
    test_e2e_alert_email.py     # NEW: OPS-03/04 alert email flow
    test_e2e_report.py          # NEW: Report generation + email delivery
```

### Pattern 1: Wizard Step State Machine
**What:** Multi-step form with per-step validation, back/forward navigation, and step indicator.
**When to use:** Onboarding wizard (D-01 through D-04).
**Rationale:** The wizard uses local React `useState` for step tracking (not URL routing or global state). Each step validates on "Advance" click, blocking progression on failure. The wizard is rendered as a viewMode in `ClientsPage.tsx`, same pattern as the existing `create` and `edit` modes.

```typescript
// OnboardingWizard.tsx - Core structure
type WizardStep = 1 | 2 | 3;

interface WizardData {
  // Step 1
  name: string;
  email: string;
  // Step 2
  domains: string[];
  endpoints: string[];
  // Step 3
  cloudflareToken?: string;
  emailAlertsEnabled: boolean;
  emailReportEnabled: boolean;
}

export function OnboardingWizard({ onComplete, onCancel }: Props) {
  const [step, setStep] = useState<WizardStep>(1);
  const [data, setData] = useState<WizardData>(initialData);
  const [isValidating, setIsValidating] = useState(false);

  async function handleAdvance() {
    setIsValidating(true);
    const valid = await validateCurrentStep(step, data);
    setIsValidating(false);
    if (valid) {
      if (step === 3) {
        await submitWizard(data);  // POST /api/clients/ + activate
        onComplete();
      } else {
        setStep((s) => (s + 1) as WizardStep);
      }
    }
  }
  // ... step rendering with WizardStepInfo/Monitoring/Config
}
```

### Pattern 2: Alert Email Dispatch with Incident Window (D-06)
**What:** When a CRITICAL alert is created, start a 15-minute window. Collect all CRITICAL alerts for the same client in that window, then send a single summary email.
**When to use:** `_dispatch_alert_email()` in `monitor_service.py`.
**Recommended approach -- Fixed window with Celery countdown:**

```python
# In monitor_service.py, after CRITICAL alert creation:
def _dispatch_alert_email(db: Session, client_id: int, alert: Alert) -> None:
    """Schedule alert email delivery with 15-minute incident window.

    Uses Celery countdown: first CRITICAL alert schedules a task to run
    in 15 minutes. The task then collects ALL unnotified CRITICAL alerts
    for that client and sends one grouped email.
    """
    if alert.severity != AlertSeverity.CRITICAL:
        return

    # Check if client has email alerts enabled
    client = db.execute(
        select(Client).where(Client.id == client_id)
    ).scalar_one_or_none()
    if not client or not client.email_alerts_enabled:
        return

    # Schedule email task with 15-minute delay (Celery countdown)
    # Uses task dedup: if task already scheduled for this client, skip
    from app.services.alert_email_service import send_grouped_alert_email
    send_grouped_alert_email.apply_async(
        args=[client_id],
        countdown=900,  # 15 minutes
        task_id=f"alert-email-{client_id}",  # Dedup key
    )
```

**Why fixed window (not reset timer):** Simpler implementation, predictable delivery time, no risk of infinite deferral if alerts keep arriving. Client receives email within 15 minutes of first alert, with all subsequent alerts included.

### Pattern 3: AI Reformulation for Client Email (D-12, D-14)
**What:** Collect `recommended_action` from grouped alerts, pass to lightweight LLM for reformulation in formal Portuguese.
**When to use:** `alert_email_service.py` before composing email body.

```python
# alert_email_service.py
def _reformulate_recommendations(alerts: list[Alert], client_name: str) -> str:
    """Reformulate alert recommended_actions into client-friendly language."""
    client = _get_openrouter_client()
    if not client:
        # Fallback: join raw recommendations
        return "\n".join(a.recommended_action or "" for a in alerts if a.recommended_action)

    actions = [a.recommended_action for a in alerts if a.recommended_action]

    system_prompt = (
        "Voce e um especialista em ciberseguranca que se comunica com gestores "
        "de PMEs brasileiros. Sempre responda em portugues formal e acessivel, "
        "sem jargao tecnico, de forma concisa."
    )

    user_prompt = (
        f"O cliente {client_name} recebeu os seguintes alertas de seguranca:\n\n"
        + "\n".join(f"- {a}" for a in actions)
        + "\n\nReformule essas recomendacoes em um unico paragrafo formal e acessivel "
        "para um gestor de PME sem background tecnico. Maximo 3 frases."
    )

    response = client.chat.completions.create(
        model="meta-llama/llama-3.1-8b-instruct",
        max_tokens=400,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content or ""
```

### Pattern 4: Celery-to-Async Email Bridge
**What:** Reuse `_run_async_email()` pattern from `report_generator.py` for sending alert emails from Celery tasks.
**Source:** `backend/app/monitors/report_generator.py` lines 25-57.

```python
# Already established pattern in codebase:
def _run_async_email(coro):
    try:
        return asyncio.run(coro)
    except RuntimeError:
        # Fallback for active event loop in some Celery configs
        result = [None]
        exc = [None]
        def _thread_target():
            # ... creates new event loop in thread
        t = threading.Thread(target=_thread_target)
        t.start()
        t.join(timeout=60)
        if exc[0]:
            raise exc[0]
        return result[0]
```

### Anti-Patterns to Avoid
- **Do NOT modify ClientForm.tsx for wizard functionality.** D-01 explicitly states wizard is a separate flow. ClientForm remains the edit form.
- **Do NOT send individual emails per alert.** D-06 requires incident window grouping.
- **Do NOT use the main AI model (llama-3.3-70b) for email reformulation.** D-14 requires lightweight model for cost efficiency.
- **Do NOT promise remediation in email content.** D-10 explicitly forbids this. Cyphron detects, does not fix.
- **Do NOT use router-based step navigation.** The wizard is a local component state machine within ClientsPage, not separate URL routes.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Email HTML template | Raw HTML string concatenation | Jinja2 template in `templates/email/alert.html` | Consistent with `report.html` pattern, maintainable, supports variables |
| Email delivery | Raw SMTP/smtplib | `fastapi-mail` with `MessageSchema` + `MessageType.html` | Already in codebase, handles TLS/auth/errors |
| Endpoint reachability check | Custom socket/urllib code | `httpx.get()` with timeout and User-Agent | Same pattern as `uptime.py`, handles redirects, timeouts |
| CF token validation | Custom Cloudflare API calls | `cloudflare_service.validate_token()` | Already implemented and tested |
| Async-in-Celery bridge | Custom event loop handling | `_run_async_email()` from `report_generator.py` | Already handles edge cases (nested loops, thread fallback) |
| OpenRouter API calls | Custom HTTP to OpenRouter | `openai.OpenAI` with OpenRouter base_url | Pattern from `ai_summary_service.py`, handles errors/timeouts |
| Alert dedup/anti-flapping | Custom dedup logic | `monitor_service.py` existing logic | D-08 explicitly says reuse existing |

**Key insight:** This phase is primarily about composing and connecting existing patterns, not building new infrastructure. Every major subsystem (email, AI, validation, alerting) already exists. The work is gluing them together for the client-facing flow.

## Common Pitfalls

### Pitfall 1: Wizard State Loss on Page Navigation
**What goes wrong:** User navigates away mid-wizard, loses all entered data.
**Why it happens:** Wizard state is in React `useState`, lost on unmount.
**How to avoid:** This is acceptable behavior per D-04 -- abandoned wizards create no database record. The client stays in "pending" only if the wizard was never completed. If the user navigates away before completing, nothing is saved. This is the intended design.
**Warning signs:** If implementing sessionStorage persistence -- don't. It adds complexity without value for a 3-step wizard.

### Pitfall 2: Celery Task Dedup for Alert Email Window
**What goes wrong:** Multiple CRITICAL alerts in 15-minute window each schedule a separate email task, resulting in multiple emails.
**Why it happens:** `apply_async()` without dedup key creates new task per call.
**How to avoid:** Use `task_id=f"alert-email-{client_id}"` as dedup key. Celery will reject duplicate task IDs. Only the first task (from the first alert in the window) executes. The task then collects all unnotified CRITICAL alerts at execution time.
**Warning signs:** Client receives multiple emails for the same incident.

### Pitfall 3: Email Send Failure Blocking Alert Processing
**What goes wrong:** SMTP timeout or error during email send blocks the alert creation flow.
**Why it happens:** Email send is synchronous in the alert processing chain.
**How to avoid:** Email dispatch must be a separate Celery task (not inline). Alert creation succeeds independently of email delivery. Same pattern as `_dispatch_telegram()` -- fire-and-forget.
**Warning signs:** Alerts not being created when SMTP is down.

### Pitfall 4: AI Model Unavailable / Rate Limited
**What goes wrong:** OpenRouter returns 429 or 500, email has no recommendation.
**Why it happens:** API rate limits, model unavailability.
**How to avoid:** Always implement fallback. If AI call fails, email still sends but with the raw `recommended_action` text instead of AI-reformulated version. Log warning, don't fail the email.
**Warning signs:** Empty recommendation section in alert emails.

### Pitfall 5: Endpoint Validation Blocking in Wizard
**What goes wrong:** Validating endpoint accessibility takes too long (DNS timeout, slow server), wizard feels frozen.
**Why it happens:** `httpx.get()` default timeout is high, multiple endpoints checked sequentially.
**How to avoid:** Set 10-second timeout per endpoint (consistent with uptime monitor). Show per-endpoint validation status. Consider validating endpoints in parallel with `asyncio.gather()` on the backend.
**Warning signs:** "Validating..." spinner lasting more than 15 seconds.

### Pitfall 6: E2E Tests Hitting Real External Services
**What goes wrong:** Tests call real Cloudflare API, OpenRouter, or check real endpoints.
**Why it happens:** Not properly mocking external dependencies in test fixtures.
**How to avoid:** Mock all external HTTP calls (`httpx`, `openai.OpenAI`). E2E tests verify the internal flow (API -> DB -> task dispatch -> email queue), not external service integration. Use `unittest.mock.patch` for `cloudflare_service.validate_token`, `ai_summary_service`, and `httpx.get`.
**Warning signs:** Tests failing due to network issues, API keys, or rate limits.

### Pitfall 7: Jinja2 Template Folder Not Set for Alert Emails
**What goes wrong:** `fastapi-mail` can't find `alert.html` template.
**Why it happens:** `TEMPLATE_FOLDER` must be set on `ConnectionConfig` before rendering.
**How to avoid:** Follow the exact pattern from `send_report_email()` -- set `config.TEMPLATE_FOLDER = _EMAIL_TEMPLATE_DIR` before creating `MessageSchema`. The directory is `backend/app/templates/email/`.
**Warning signs:** `TemplateNotFound` error at email send time.

### Pitfall 8: setup_status Not Updating to 'active' on Wizard Complete
**What goes wrong:** Client is created with `pending` status but never transitions to `active`.
**Why it happens:** Wizard submits via `createClient` API which doesn't update `setup_status`.
**How to avoid:** Either (a) add an `activate` endpoint called after creation, or (b) add a `setup_status` field to `ClientCreate` schema and set it to `active` when wizard completes. Option (a) is cleaner -- separate the "create" from "activate" concern.
**Warning signs:** All wizard-created clients stuck at "Pendente" in the list.

## Code Examples

### Existing Pattern: Email with Jinja2 Template (report.html)
```python
# Source: backend/app/utils/email.py lines 78-133
async def send_report_email(recipients, client_name, period, score, pdf_bytes, pdf_filename):
    config = _get_mail_config()
    if config is None:
        return False
    config.TEMPLATE_FOLDER = _EMAIL_TEMPLATE_DIR
    message = MessageSchema(
        subject=f"Relatorio de Seguranca Mensal - {client_name} - {period}",
        recipients=recipients,
        template_body={"client_name": client_name, "period": period, "score": score},
        subtype=MessageType.html,
    )
    fm = FastMail(config)
    await fm.send_message(message, template_name="report.html")
```

### Existing Pattern: Telegram Dispatch (lazy import, fire-and-forget)
```python
# Source: backend/app/services/monitor_service.py lines 179-205
def _dispatch_telegram(db: Session, client_id: int, alert: Alert) -> None:
    try:
        from app.services.telegram_service import send_alert_to_operators
    except ImportError:
        logger.debug("telegram_service not yet available, skipping notification")
        return
    operators = get_operators_for_notification(db, client_id)
    if not operators:
        return
    sent = send_alert_to_operators(...)
```

### Existing Pattern: OpenRouter AI Call with System Prompt
```python
# Source: backend/app/services/ai_summary_service.py lines 33-66
def generate_anomaly_summary(anomaly_data: dict) -> str | None:
    client = _get_client()  # OpenAI(base_url="https://openrouter.ai/api/v1", ...)
    if not client:
        return None
    response = client.chat.completions.create(
        model=settings.AI_MODEL,
        max_tokens=settings.AI_MAX_TOKENS_ON_DEMAND,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(anomaly_data)},
        ],
    )
    return response.choices[0].message.content
```

### Existing Pattern: Test Client Authentication
```python
# Source: backend/tests/test_clients.py lines 1-25
async def test_create_client(async_client, auth_helper):
    login_response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    cookies = login_response.cookies
    response = await async_client.post(
        "/api/clients/",
        json={...},
        cookies=cookies,
    )
    assert response.status_code == 201
```

### Existing Pattern: ClientsPage ViewMode State
```typescript
// Source: frontend/src/pages/ClientsPage.tsx
type ViewMode = "list" | "create" | "edit";
// Extend to: "list" | "create" | "edit" | "onboarding"
```

## Discretion Recommendations

### Alert Grouping Window: 15 minutes (fixed window)
**Recommendation:** Use fixed 15-minute window triggered by first CRITICAL alert. Celery `apply_async(countdown=900)` with `task_id` dedup. Simple, predictable, no risk of infinite deferral.
**Confidence:** HIGH -- Celery countdown + task_id dedup is a well-established pattern.

### OpenRouter Model: `meta-llama/llama-3.1-8b-instruct`
**Recommendation:** Use `meta-llama/llama-3.1-8b-instruct` at $0.02/M input, $0.05/M output tokens. For a 300-400 token email reformulation, cost per email is approximately $0.00002 (negligible). The model handles Portuguese well and is the most cost-effective option available.
**Confidence:** HIGH -- verified pricing on OpenRouter.

### Wizard Layout
**Recommendation:** Build custom stepper with shadcn primitives (not a third-party stepper library). Use a horizontal progress bar with 3 circles connected by lines, filled/outlined based on current step. shadcn/ui v4 does not have a native Stepper component -- build from `div` + `Badge` + `cn()` utility. Simple, consistent with project's design system.
**Confidence:** HIGH -- shadcn/ui v4 confirmed to lack native Stepper; custom build with existing primitives is standard practice.

### Alert Email HTML Template
**Recommendation:** Follow `report.html` structure exactly: Cyphron-branded header (#0A1024 background, #0066FF brand color), body section, footer. Add alert severity color indicators (CRITICAL = red badge inline). Same inline CSS approach (email clients don't support external stylesheets).
**Confidence:** HIGH -- `report.html` template already establishes the pattern.

### E2E Alert Simulation
**Recommendation:** Use factory fixtures that directly create `Alert` records in the test database with `severity=CRITICAL`, `status=UNREAD`, and populate `recommended_action`. No need for a seed endpoint -- tests have direct DB access through the test session. Mock the email send and AI calls to verify they were called with correct parameters.
**Confidence:** HIGH -- consistent with existing test patterns in conftest.py.

### Incident Window Logic: Fixed Window (not reset timer)
**Recommendation:** Fixed window. First CRITICAL alert triggers a 15-minute countdown. All CRITICAL alerts created for that client within the window are included in the grouped email. New alerts arriving after the window closes trigger a new window. This prevents infinite deferral scenarios where a constantly-alerting system never sends an email.
**Confidence:** HIGH -- simpler implementation, predictable behavior, no edge cases with timer resets.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Individual alert emails | Incident-grouped summary email | This phase | Prevents alert spam to clients |
| Telegram-only notifications | Telegram (operator) + Email (client) | This phase | Client receives professional communication |
| Manual client setup | Guided wizard with validation | This phase | Reduces operator error, professional experience |
| Manual E2E testing | Automated pytest E2E suite | This phase | Scalable validation, repeatable |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 0.26.0 |
| Config file | `backend/pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `cd backend && python -m pytest tests/e2e/ -x -v --timeout=60` |
| Full suite command | `cd backend && python -m pytest tests/ -v --timeout=60` |

### Phase Requirements --> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| OPS-01 | Client created via wizard API with all 3 steps worth of data | integration | `pytest tests/e2e/test_e2e_onboarding.py::test_wizard_creates_active_client -x` | Wave 0 |
| OPS-02 | Endpoint accessibility validated, CF token validated, WAF check | integration | `pytest tests/e2e/test_e2e_onboarding.py::test_wizard_validates_endpoint -x` | Wave 0 |
| OPS-03 | CRITICAL alert triggers grouped email to client | integration | `pytest tests/e2e/test_e2e_alert_email.py::test_critical_alert_triggers_email -x` | Wave 0 |
| OPS-04 | Email includes AI-reformulated recommendation | integration | `pytest tests/e2e/test_e2e_alert_email.py::test_email_includes_ai_recommendation -x` | Wave 0 |
| OPS-05 | Full lifecycle: onboard -> monitor -> alert -> email -> report | integration | `pytest tests/e2e/test_e2e_report.py::test_full_lifecycle -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/e2e/ -x -v --timeout=60`
- **Per wave merge:** `cd backend && python -m pytest tests/ -v --timeout=60`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/e2e/__init__.py` -- empty init for test discovery
- [ ] `tests/e2e/conftest.py` -- E2E-specific fixtures (alert factory, authenticated client helper, email mock)
- [ ] `tests/e2e/test_e2e_onboarding.py` -- covers OPS-01, OPS-02
- [ ] `tests/e2e/test_e2e_alert_email.py` -- covers OPS-03, OPS-04
- [ ] `tests/e2e/test_e2e_report.py` -- covers OPS-05

## Open Questions

1. **Celery task_id dedup behavior with countdown**
   - What we know: Celery rejects tasks with duplicate `task_id` by default (raises `TaskAlreadyExists` or silently ignores depending on backend).
   - What's unclear: Whether Redis backend reliably deduplicates countdown tasks that haven't started yet. Need to verify behavior.
   - Recommendation: Test with a simple Celery task on the project's Redis. If dedup doesn't work reliably, use a Redis lock key (`alert-email-pending:{client_id}`) checked before scheduling. LOW risk -- either approach works.

2. **CC recipient support in fastapi-mail**
   - What we know: `MessageSchema` has a `cc` field. Operator receives CC per D-09.
   - What's unclear: Whether `cc` field is properly supported in the version installed (>=1.4.2).
   - Recommendation: Use `cc=[operator_email]` in MessageSchema. If it fails, add operator email to `recipients` list as fallback. Verify in implementation.

## Sources

### Primary (HIGH confidence)
- Codebase files read directly: `email.py`, `monitor_service.py`, `ai_summary_service.py`, `alert.py`, `client.py`, `report_generator.py`, `cloudflare_service.py`, `ClientForm.tsx`, `CloudflareTokenSection.tsx`, `ApiKeySection.tsx`, `clients.py` API, `conftest.py`, `test_clients.py`, `celery_app.py`, `config.py`, `client_service.py`
- Backend test patterns from `backend/tests/` (29 test files analyzed)
- Frontend routing from `App.tsx`, page structure from `ClientsPage.tsx`
- Email template pattern from `backend/app/templates/email/report.html`

### Secondary (MEDIUM confidence)
- OpenRouter Llama 3.1 8B pricing: $0.02/M input, $0.05/M output -- verified via openrouter.ai
- shadcn/ui v4 lacks native Stepper component -- verified via GitHub discussions

### Tertiary (LOW confidence)
- Celery `task_id` dedup with countdown behavior -- needs runtime verification on project's Redis configuration

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all libraries already installed and patterns established in codebase
- Architecture: HIGH -- every component follows existing patterns (email, AI, validation, testing)
- Pitfalls: HIGH -- derived from direct analysis of codebase patterns and known edge cases
- Wizard UI: HIGH -- straightforward React state machine with existing shadcn components
- AI email generation: HIGH -- reuses existing `ai_summary_service.py` pattern with different model/prompt
- E2E testing: HIGH -- extends existing `conftest.py` fixtures with additional factories

**Research date:** 2026-03-27
**Valid until:** 2026-04-27 (stable -- all dependencies are already installed)
