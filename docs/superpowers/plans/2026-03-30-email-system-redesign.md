# Email System Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace automated sensitive email system with manual operator-triggered notifications and a generic monthly status email, adding audit logging.

**Architecture:** Remove the existing alert_email_service (15-min grouping + AI reformulation) and report email sending. Add a new `/api/alerts/{alert_id}/notify` endpoint for manual incident notification, a monthly status Celery task, and an `email_log` table for audit trail. Frontend gets a button + modal on the alert detail screen.

**Tech Stack:** FastAPI, Celery + Redis, SQLAlchemy + Alembic, Supabase (PostgreSQL), React + Vite, fastapi-mail

**Spec:** `docs/superpowers/specs/2026-03-30-email-system-design.md`

---

## File Map

### New Files
| File | Purpose |
|------|---------|
| `backend/app/models/email_log.py` | EmailLog SQLAlchemy model |
| `backend/app/schemas/email_log.py` | Pydantic schemas for notify endpoint |
| `backend/app/templates/email/notification.html` | Simple HTML template for both email types |
| `backend/tests/test_email_notify.py` | Tests for the notify endpoint and email functions |
| `alembic/versions/xxxx_add_email_log_and_consolidate_flags.py` | Migration (auto-generated) |

### Modified Files
| File | Changes |
|------|---------|
| `backend/app/models/__init__.py` | Import EmailLog |
| `backend/app/utils/email.py` | Remove `send_report_email` + `send_alert_email`, add `send_incident_notification` + `send_monthly_status` |
| `backend/app/schemas/alert.py` | Add `notification_sent: bool` and `client_has_email: bool` to AlertResponse |
| `backend/app/api/alerts.py` | Add `/notify` endpoint, populate new AlertResponse fields |
| `backend/app/api/reports.py` | Remove `send_report_email_endpoint` |
| `backend/app/models/client.py` | Replace `email_alerts_enabled` + `email_report_enabled` with `email_notifications_enabled` |
| `backend/app/services/monitor_service.py` | Remove `_dispatch_alert_email()` and its call sites |
| `backend/app/celery_app.py` | Remove `alert_email_service` from autodiscover, modify monthly task |
| `backend/app/monitors/report_generator.py` | Switch email sending from PDF report to generic monthly status |
| `frontend/src/types/index.ts` | Add `notification_sent`, `client_has_email`, `client_email` to Alert interface |
| `frontend/src/pages/AlertDetailPage.tsx` | Add "Notificar Cliente" button + modal |
| `backend/tests/e2e/test_e2e_alert_email.py` | Rewrite tests for new flow |

### Deleted Files
| File | Reason |
|------|--------|
| `backend/app/services/alert_email_service.py` | Entire automated alert email flow removed |
| `backend/app/templates/email/alert.html` | Old alert template |
| `backend/app/templates/email/report.html` | Old report template |

---

## Task 1: Create EmailLog model and migration

**Files:**
- Create: `backend/app/models/email_log.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/models/client.py`

- [ ] **Step 1: Create the EmailLog model**

Create `backend/app/models/email_log.py`:

```python
import datetime
import enum

from sqlalchemy import Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EmailType(str, enum.Enum):
    INCIDENT_NOTIFICATION = "incident_notification"
    MONTHLY_STATUS = "monthly_status"


class EmailStatus(str, enum.Enum):
    SENT = "sent"
    FAILED = "failed"


class EmailLog(Base):
    __tablename__ = "email_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    alert_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("alerts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    type: Mapped[EmailType] = mapped_column(Enum(EmailType))
    recipient_email: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[EmailStatus] = mapped_column(Enum(EmailStatus))
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime.datetime] = mapped_column(server_default=func.now())
    sent_by: Mapped[str] = mapped_column(String(20))  # "operator" or "system"
    created_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now(), index=True
    )
```

- [ ] **Step 2: Register model in `__init__.py`**

Add to `backend/app/models/__init__.py`:

```python
from app.models.email_log import EmailLog  # noqa: F401
```

- [ ] **Step 3: Update Client model — replace boolean flags**

In `backend/app/models/client.py`, replace:
```python
email_alerts_enabled: Mapped[bool] = mapped_column(default=False)
email_report_enabled: Mapped[bool] = mapped_column(default=False)
```

With:
```python
email_notifications_enabled: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
```

(Add `from sqlalchemy import text` to imports if not already present.)

- [ ] **Step 4: Generate Alembic migration**

Run:
```bash
cd backend && alembic revision --autogenerate -m "add email_log table and consolidate client email flags"
```

- [ ] **Step 5: Edit migration to add data migration logic**

In the generated migration file, add to `upgrade()` BEFORE the drop columns:

```python
# Consolidate email flags: new = old_alerts OR old_reports
op.execute(
    "UPDATE clients SET email_notifications_enabled = "
    "(email_alerts_enabled OR email_report_enabled)"
)
```

And ensure the migration order is:
1. Add `email_notifications_enabled` column
2. Run the UPDATE
3. Drop `email_alerts_enabled` and `email_report_enabled`
4. Create `email_logs` table

- [ ] **Step 6: Run migration**

Run:
```bash
cd backend && alembic upgrade head
```

- [ ] **Step 7: Commit**

```bash
git add backend/app/models/email_log.py backend/app/models/__init__.py backend/app/models/client.py backend/alembic/versions/
git commit -m "feat: add email_log table and consolidate client email flags"
```

---

**Note: Tasks 2, 3, and 4 remove interdependent code. Do NOT restart the app between them — the import chain (`reports.py` → `email.py` → `alert_email_service.py`) will break mid-sequence. Complete all three, then verify in Task 4 Step 3.**

## Task 2: Clean up email utility functions

**Files:**
- Modify: `backend/app/utils/email.py`
- Create: `backend/app/templates/email/notification.html`

- [ ] **Step 1: Create the new simple email template**

Create `backend/app/templates/email/notification.html`:

```html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background-color: #ffffff;
            color: #333333;
            margin: 0;
            padding: 20px;
            line-height: 1.6;
        }
        .container {
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
        }
        .body-text {
            font-size: 16px;
            margin-bottom: 30px;
            white-space: pre-wrap;
        }
        .footer {
            font-size: 13px;
            color: #888888;
            border-top: 1px solid #eeeeee;
            padding-top: 15px;
            margin-top: 30px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="body-text">{{ body }}</div>
        <div class="footer">
            Este é um comunicado da Cyphron. Para dúvidas, entre em contato com seu consultor de segurança.
        </div>
    </div>
</body>
</html>
```

- [ ] **Step 2: Replace email functions in `email.py`**

In `backend/app/utils/email.py`:

Keep: `_get_mail_config()` (lines 13-27) and `send_password_reset_email()` (lines 30-75).

Remove: `send_report_email()` (lines 78-133) and `send_alert_email()` (lines 136-185).

Add the following two new functions after `send_password_reset_email()`:

```python
async def send_incident_notification(
    recipient_email: str,
    subject: str,
    body: str,
) -> None:
    """Send a generic incident notification email to a client."""
    config = _get_mail_config()
    if config is None:
        logger.warning("SMTP not configured — skipping incident notification")
        return

    config.TEMPLATE_FOLDER = _EMAIL_TEMPLATE_DIR
    mail = FastMail(config)
    message = MessageSchema(
        subject=subject,
        recipients=[recipient_email],
        template_body={"body": body},
        subtype=MessageType.html,
    )
    await mail.send_message(message, template_name="notification.html")
    logger.info("Incident notification sent to %s", recipient_email)


async def send_monthly_status(recipient_email: str) -> None:
    """Send the generic monthly monitoring-active status email."""
    config = _get_mail_config()
    if config is None:
        logger.warning("SMTP not configured — skipping monthly status email")
        return

    config.TEMPLATE_FOLDER = _EMAIL_TEMPLATE_DIR
    body = (
        "Prezado(a), informamos que o monitoramento de segurança da sua "
        "infraestrutura está ativo e operando normalmente. Caso tenha "
        "dúvidas, entre em contato com seu consultor. — Equipe Cyphron"
    )
    mail = FastMail(config)
    message = MessageSchema(
        subject="Cyphron — Monitoramento Ativo",
        recipients=[recipient_email],
        template_body={"body": body},
        subtype=MessageType.html,
    )
    await mail.send_message(message, template_name="notification.html")
    logger.info("Monthly status email sent to %s", recipient_email)
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/utils/email.py backend/app/templates/email/notification.html
git commit -m "feat: replace email functions with generic notification and monthly status"
```

---

## Task 3: Remove automated alert email service

**Files:**
- Delete: `backend/app/services/alert_email_service.py`
- Modify: `backend/app/services/monitor_service.py`
- Modify: `backend/app/celery_app.py`

- [ ] **Step 1: Delete alert_email_service.py**

```bash
rm backend/app/services/alert_email_service.py
```

- [ ] **Step 2: Remove `_dispatch_alert_email` from monitor_service.py**

In `backend/app/services/monitor_service.py`:

Remove the entire `_dispatch_alert_email()` function (lines 213-250).

Remove the two call sites:
- Line 147: the call inside alert escalation logic
- Line 179: the call inside new alert creation logic

Also remove the import of `send_grouped_alert_email` if present at the top.

- [ ] **Step 3: Remove alert_email_service from Celery autodiscover**

In `backend/app/celery_app.py`, remove `"alert_email_service"` from the autodiscover list (around line 98).

- [ ] **Step 4: Verify the app still starts**

Run:
```bash
cd backend && python -c "from app.main import app; print('OK')"
```

- [ ] **Step 5: Commit**

```bash
git add -u backend/app/services/alert_email_service.py backend/app/services/monitor_service.py backend/app/celery_app.py
git commit -m "refactor: remove automated alert email service and dispatch logic"
```

---

## Task 4: Remove report email endpoint and old templates

**Files:**
- Modify: `backend/app/api/reports.py`
- Delete: `backend/app/templates/email/alert.html`
- Delete: `backend/app/templates/email/report.html`

- [ ] **Step 1: Remove send_report_email_endpoint from reports.py**

In `backend/app/api/reports.py`, remove the entire `send_report_email_endpoint` function (lines 323-388) and its `@router.post("/{report_id}/send-email")` decorator.

Also remove any import of `send_report_email` from `app.utils.email` at the top of the file.

- [ ] **Step 2: Delete old email templates**

```bash
rm backend/app/templates/email/alert.html
rm backend/app/templates/email/report.html
```

- [ ] **Step 3: Commit**

```bash
git add -u backend/app/api/reports.py backend/app/templates/email/alert.html backend/app/templates/email/report.html
git commit -m "refactor: remove report email endpoint and old email templates"
```

---

## Task 5: Add notify endpoint and AlertResponse fields

**Files:**
- Create: `backend/app/schemas/email_log.py`
- Modify: `backend/app/schemas/alert.py`
- Modify: `backend/app/api/alerts.py`

- [ ] **Step 1: Create email_log schemas**

Create `backend/app/schemas/email_log.py`:

```python
from pydantic import BaseModel, Field


class NotifyRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class NotifyResponse(BaseModel):
    status: str
    email_log_id: int
```

- [ ] **Step 2: Add fields to AlertResponse schema**

In `backend/app/schemas/alert.py`, add two fields to `AlertResponse`:

```python
notification_sent: bool = False
client_has_email: bool = False
client_email: str | None = None
```

Place them after `resolved_at` and before `model_config`.

- [ ] **Step 3: Add the notify endpoint to alerts API**

In `backend/app/api/alerts.py`, add the following imports at the top:

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.alert import Alert
from app.models.email_log import EmailLog, EmailType, EmailStatus
from app.schemas.email_log import NotifyRequest, NotifyResponse
from app.utils.email import send_incident_notification
```

Note: check if `select`, `selectinload`, `Alert`, and `HTTPException` are already imported — only add what's missing.

Add the endpoint (before the DELETE endpoints):

```python
@router.post("/{alert_id}/notify", response_model=NotifyResponse)
@limiter.limit("10/minute")
async def notify_client(
    request: Request,
    alert_id: int,
    payload: NotifyRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a manual incident notification email to the client."""
    # Fetch alert with client
    result = await session.execute(
        select(Alert).options(selectinload(Alert.client)).where(Alert.id == alert_id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")

    client = alert.client
    if not client or not client.email:
        raise HTTPException(status_code=422, detail="Cliente não possui email cadastrado")

    # Check if already notified
    existing = await session.execute(
        select(EmailLog).where(
            EmailLog.alert_id == alert_id,
            EmailLog.type == EmailType.INCIDENT_NOTIFICATION,
            EmailLog.status == EmailStatus.SENT,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Notificação já enviada para este alerta")

    # Send email
    subject = "Cyphron — Notificação de Segurança"
    log_entry = EmailLog(
        client_id=client.id,
        alert_id=alert_id,
        type=EmailType.INCIDENT_NOTIFICATION,
        recipient_email=client.email,
        subject=subject,
        body=payload.message,
        sent_by="operator",
        status=EmailStatus.SENT,
    )

    try:
        await send_incident_notification(
            recipient_email=client.email,
            subject=subject,
            body=payload.message,
        )
    except Exception as e:
        log_entry.status = EmailStatus.FAILED
        log_entry.error_message = str(e)[:500]
        session.add(log_entry)
        await session.commit()
        raise HTTPException(status_code=500, detail="Falha ao enviar email")

    session.add(log_entry)
    await session.commit()
    await session.refresh(log_entry)

    await record_audit(
        session=session,
        user_id=current_user.id,
        action="notify",
        resource_type="alert",
        resource_id=alert_id,
        ip_address=request.client.host if request.client else "unknown",
        details={"recipient": client.email},
    )

    return NotifyResponse(status="sent", email_log_id=log_entry.id)
```

- [ ] **Step 4: Populate `notification_sent` and `client_has_email` in alert responses**

In `backend/app/api/alerts.py`, modify the helper that builds AlertResponse dicts to include the two new fields. In the list endpoint and detail endpoint, after fetching alerts, add a query to check email_log:

For the detail endpoint (GET `/{alert_id}`), after fetching the alert:

```python
# Check notification status
notif_result = await session.execute(
    select(EmailLog).where(
        EmailLog.alert_id == alert_id,
        EmailLog.type == EmailType.INCIDENT_NOTIFICATION,
        EmailLog.status == EmailStatus.SENT,
    )
)
notification_sent = notif_result.scalar_one_or_none() is not None
client_has_email = bool(alert.client and alert.client.email)
```

Then include these when constructing the response dict:
```python
"notification_sent": notification_sent,
"client_has_email": client_has_email,
```

For the list endpoint, add `notification_sent=False` and `client_has_email=bool(alert.client and alert.client.email)` — the list view doesn't need the per-alert email_log query (the button only appears on the detail page).

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/email_log.py backend/app/schemas/alert.py backend/app/api/alerts.py
git commit -m "feat: add manual notify endpoint and notification status to alert response"
```

---

## Task 6: Modify monthly report task to send generic status email

**Files:**
- Modify: `backend/app/monitors/report_generator.py`

- [ ] **Step 1: Read the current report_generator.py**

Read `backend/app/monitors/report_generator.py` to understand the current monthly flow — specifically where it calls `send_report_email()`.

- [ ] **Step 2: Replace the email sending logic**

In the monthly report Celery task, find where it calls `send_report_email()` and replace with:

```python
from app.utils.email import send_monthly_status
from app.models.email_log import EmailLog, EmailType, EmailStatus

# After PDF generation (keep PDF for dashboard), replace email sending with:
if client.email_notifications_enabled and client.email:
    try:
        await send_monthly_status(client.email)
        email_log = EmailLog(
            client_id=client.id,
            alert_id=None,
            type=EmailType.MONTHLY_STATUS,
            recipient_email=client.email,
            subject="Cyphron — Monitoramento Ativo",
            body="Prezado(a), informamos que o monitoramento de segurança da sua infraestrutura está ativo e operando normalmente. Caso tenha dúvidas, entre em contato com seu consultor. — Equipe Cyphron",
            status=EmailStatus.SENT,
            sent_by="system",
        )
        db.add(email_log)
    except Exception as e:
        logger.error("Failed to send monthly status to %s: %s", client.email, e)
        email_log = EmailLog(
            client_id=client.id,
            alert_id=None,
            type=EmailType.MONTHLY_STATUS,
            recipient_email=client.email,
            subject="Cyphron — Monitoramento Ativo",
            body="(monthly status)",
            status=EmailStatus.FAILED,
            error_message=str(e)[:500],
            sent_by="system",
        )
        db.add(email_log)
```

Remove the import of `send_report_email` from the file. Remove any PDF attachment email logic. Keep PDF generation itself (for dashboard display).

- [ ] **Step 3: Update references to old client flags**

In the same file, replace any references to `email_report_enabled` with `email_notifications_enabled`.

- [ ] **Step 4: Commit**

```bash
git add backend/app/monitors/report_generator.py
git commit -m "refactor: switch monthly task from PDF email to generic status notification"
```

---

## Task 7: Remove AI email config from settings

**Files:**
- Modify: `backend/app/config.py`

- [ ] **Step 1: Remove unused email AI settings**

In `backend/app/config.py`, remove these settings (no longer used since alert_email_service is deleted):

```python
AI_ALERT_EMAIL_MODEL: str = "meta-llama/llama-3.1-8b-instruct"
AI_ALERT_EMAIL_MAX_TOKENS: int = 400
ALERT_EMAIL_WINDOW_SECONDS: int = 900
```

Keep all SMTP settings and OPENROUTER settings (may be used elsewhere like AI summaries).

- [ ] **Step 2: Commit**

```bash
git add backend/app/config.py
git commit -m "chore: remove unused alert email AI config settings"
```

---

## Task 8: Add "Notificar Cliente" button and modal to frontend

**Files:**
- Modify: `frontend/src/types/index.ts`
- Modify: `frontend/src/pages/AlertDetailPage.tsx`

- [ ] **Step 1: Read the current frontend files**

Read `frontend/src/pages/AlertDetailPage.tsx`, `frontend/src/types/index.ts`, and `frontend/src/lib/api-client.ts` (or similar) to understand the component structure, TypeScript types, and API client pattern.

- [ ] **Step 2: Update Alert TypeScript interface**

In `frontend/src/types/index.ts`, add to the `Alert` interface:

```typescript
notification_sent: boolean;
client_has_email: boolean;
client_email: string | null;
```

- [ ] **Step 3: Add the notification modal and button**

In `frontend/src/pages/AlertDetailPage.tsx`:

Add state for the modal:
```tsx
const [notifyModalOpen, setNotifyModalOpen] = useState(false);
const [notifyMessage, setNotifyMessage] = useState(
  "Prezado(a), identificamos uma situação que requer atenção em sua infraestrutura. Nossa equipe entrará em contato para detalhar as medidas necessárias. — Equipe Cyphron"
);
const [notifySending, setNotifySending] = useState(false);
```

Add the send handler. **Important:** Use the codebase's existing API client pattern (check `@/lib/api-client` or similar — the codebase uses a fetch-based `apiClient`, NOT axios). Adapt the handler to match:

```tsx
const handleSendNotification = async () => {
  setNotifySending(true);
  try {
    // ADAPT: use the project's actual API client pattern (apiClient, fetch wrapper, etc.)
    // Check how other POST calls are made in the codebase and follow that pattern
    await apiClient(`/api/alerts/${alert.id}/notify`, {
      method: "POST",
      body: JSON.stringify({ message: notifyMessage }),
    });
    toast.success("Notificação enviada com sucesso");
    setNotifyModalOpen(false);
    // Refetch alert to update notification_sent status
    queryClient.invalidateQueries(["alert", alert.id]);
  } catch (err: any) {
    toast.error(err?.message || "Erro ao enviar notificação");
  } finally {
    setNotifySending(false);
  }
};
```

Add the button (near the existing resolve button, around line 276):
```tsx
{/* Notify Client Button — only for CRITICAL/HIGH with client email */}
{alert.client_has_email &&
  ["critical", "high"].includes(alert.severity) && (
    <button
      onClick={() => setNotifyModalOpen(true)}
      disabled={alert.notification_sent}
      className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
        alert.notification_sent
          ? "bg-gray-700 text-gray-400 cursor-not-allowed"
          : "bg-blue-600 hover:bg-blue-700 text-white"
      }`}
    >
      {alert.notification_sent ? "Notificação enviada" : "Notificar Cliente"}
    </button>
  )}
```

Add the modal (at the end of the component, before the closing fragment/div):
```tsx
{/* Notification Modal */}
{notifyModalOpen && (
  <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
    <div className="bg-[#0F1A2E] border border-gray-700 rounded-xl p-6 w-full max-w-lg mx-4">
      <h3 className="text-lg font-semibold text-white mb-4">
        Notificar Cliente
      </h3>
      <div className="mb-4 text-sm text-gray-400">
        <p><strong>Cliente:</strong> {alert.client_name}</p>
        <p><strong>Email:</strong> {alert.client_email || "—"}</p>
      </div>
      <textarea
        value={notifyMessage}
        onChange={(e) => setNotifyMessage(e.target.value)}
        rows={6}
        maxLength={2000}
        className="w-full bg-[#1A2540] border border-gray-600 rounded-lg p-3 text-white text-sm resize-none focus:border-blue-500 focus:outline-none"
      />
      <p className="text-xs text-gray-500 mt-1 mb-4">
        {notifyMessage.length}/2000
      </p>
      <div className="flex justify-end gap-3">
        <button
          onClick={() => setNotifyModalOpen(false)}
          disabled={notifySending}
          className="px-4 py-2 rounded-lg text-sm text-gray-300 hover:bg-gray-700 transition-colors"
        >
          Cancelar
        </button>
        <button
          onClick={handleSendNotification}
          disabled={notifySending || !notifyMessage.trim()}
          className="px-4 py-2 rounded-lg text-sm font-medium bg-blue-600 hover:bg-blue-700 text-white disabled:opacity-50 transition-colors"
        >
          {notifySending ? "Enviando..." : "Enviar notificação"}
        </button>
      </div>
    </div>
  </div>
)}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/types/index.ts frontend/src/pages/AlertDetailPage.tsx
git commit -m "feat: add notify client button and modal to alert detail page"
```

---

## Task 9: Update tests

**Files:**
- Modify: `backend/tests/e2e/test_e2e_alert_email.py`
- Create: `backend/tests/test_email_notify.py`

- [ ] **Step 1: Read existing test files**

Read `backend/tests/e2e/test_e2e_alert_email.py` and `backend/tests/test_alerts.py` to understand test patterns, fixtures, and helpers.

- [ ] **Step 2: Rewrite e2e alert email tests**

Replace the contents of `backend/tests/e2e/test_e2e_alert_email.py` — the old tests tested the automated alert email service which no longer exists. Replace with tests that verify:

```python
def test_critical_alert_does_not_auto_send_email():
    """Verify that creating a CRITICAL alert does NOT trigger automated email."""
    # Create a critical alert
    # Assert no Celery task was scheduled
    # Assert no email_log entries created

def test_monitor_service_has_no_dispatch_email():
    """Verify _dispatch_alert_email was removed."""
    import app.services.monitor_service as ms
    assert not hasattr(ms, "_dispatch_alert_email")
```

- [ ] **Step 3: Create tests for the notify endpoint**

Create `backend/tests/test_email_notify.py`:

```python
import pytest
from unittest.mock import AsyncMock, patch


class TestNotifyEndpoint:
    """Tests for POST /api/alerts/{alert_id}/notify"""

    async def test_notify_sends_email_and_creates_log(
        self, auth_client, sample_alert_critical, db_session
    ):
        """Happy path: operator sends notification, email_log created."""
        with patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock):
            response = await auth_client.post(
                f"/api/alerts/{sample_alert_critical.id}/notify",
                json={"message": "Test notification message"},
            )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "sent"
        assert "email_log_id" in data

    async def test_notify_returns_404_for_missing_alert(self, auth_client):
        response = await auth_client.post(
            "/api/alerts/99999/notify",
            json={"message": "Test"},
        )
        assert response.status_code == 404

    async def test_notify_returns_422_if_client_has_no_email(
        self, auth_client, sample_alert_no_email
    ):
        response = await auth_client.post(
            f"/api/alerts/{sample_alert_no_email.id}/notify",
            json={"message": "Test"},
        )
        assert response.status_code == 422

    async def test_notify_returns_409_if_already_notified(
        self, auth_client, sample_alert_critical, db_session
    ):
        """Second notification for same alert returns 409."""
        with patch("app.api.alerts.send_incident_notification", new_callable=AsyncMock):
            await auth_client.post(
                f"/api/alerts/{sample_alert_critical.id}/notify",
                json={"message": "First"},
            )
            response = await auth_client.post(
                f"/api/alerts/{sample_alert_critical.id}/notify",
                json={"message": "Second"},
            )
        assert response.status_code == 409

    async def test_notify_message_max_length(self, auth_client, sample_alert_critical):
        response = await auth_client.post(
            f"/api/alerts/{sample_alert_critical.id}/notify",
            json={"message": "x" * 2001},
        )
        assert response.status_code == 422  # Validation error

    async def test_notify_returns_500_on_smtp_failure(
        self, auth_client, sample_alert_critical, db_session
    ):
        """SMTP failure returns 500 and creates FAILED email_log."""
        with patch(
            "app.api.alerts.send_incident_notification",
            new_callable=AsyncMock,
            side_effect=Exception("SMTP connection refused"),
        ):
            response = await auth_client.post(
                f"/api/alerts/{sample_alert_critical.id}/notify",
                json={"message": "Test"},
            )
        assert response.status_code == 500
        # Verify FAILED log was created in email_logs table

    async def test_alert_response_includes_notification_status(
        self, auth_client, sample_alert_critical
    ):
        """AlertResponse has notification_sent=False before notification."""
        response = await auth_client.get(
            f"/api/alerts/{sample_alert_critical.id}"
        )
        data = response.json()
        assert data["notification_sent"] is False
        assert "client_has_email" in data
```

**Important:** The test fixture names above (`auth_client`, `sample_alert_critical`, `sample_alert_no_email`, `db_session`) are placeholders. Check `backend/tests/conftest.py` and `backend/tests/e2e/conftest.py` for the actual fixture names used in the codebase (likely `async_client`, `auth_helper`, `sample_client`, `sample_alerts`) and adapt accordingly. Create new fixtures if needed for the specific test scenarios.

- [ ] **Step 4: Run all tests**

Run:
```bash
cd backend && pytest tests/ -v
```

Expected: all tests pass.

- [ ] **Step 5: Commit**

```bash
git add backend/tests/e2e/test_e2e_alert_email.py backend/tests/test_email_notify.py
git commit -m "test: add notify endpoint tests and update e2e alert email tests"
```

---

## Task 10: Update client flag references across codebase

**Files:**
- Any file referencing `email_alerts_enabled` or `email_report_enabled`

- [ ] **Step 1: Search for old flag references**

Run:
```bash
grep -r "email_alerts_enabled\|email_report_enabled" backend/ --include="*.py" -l
```

- [ ] **Step 2: Update each file found**

Replace `email_alerts_enabled` and `email_report_enabled` with `email_notifications_enabled` in every file found. Known files include:
- `backend/app/schemas/client.py` — Pydantic schemas
- `backend/app/api/clients.py` — API endpoints
- `backend/app/services/client_service.py` — Service layer
- `backend/tests/e2e/conftest.py` — Test fixtures (`active_client` fixture)
- `backend/tests/e2e/test_e2e_onboarding.py` — Onboarding tests
- `backend/tests/e2e/test_e2e_report.py` — Report tests
- `backend/tests/test_reports.py` — Report unit tests
- Any other files found by the grep

Note: leave old Alembic migration files untouched (they represent historical state).

- [ ] **Step 3: Run tests to verify nothing broke**

Run:
```bash
cd backend && pytest tests/ -v
```

- [ ] **Step 4: Commit**

```bash
git add -u backend/
git commit -m "refactor: update all references from old email flags to email_notifications_enabled"
```

---

## Task 11: Final verification

- [ ] **Step 1: Start the backend and verify no import errors**

Run:
```bash
cd backend && python -c "from app.main import app; print('Backend OK')"
```

- [ ] **Step 2: Verify deleted files are gone**

Run:
```bash
test ! -f backend/app/services/alert_email_service.py && echo "OK: alert_email_service deleted"
test ! -f backend/app/templates/email/alert.html && echo "OK: alert.html deleted"
test ! -f backend/app/templates/email/report.html && echo "OK: report.html deleted"
```

- [ ] **Step 3: Verify no dangling references**

Run:
```bash
grep -r "send_report_email\|send_alert_email\|alert_email_service\|_dispatch_alert_email\|email_alerts_enabled\|email_report_enabled" backend/ --include="*.py" -l
```

Expected: no results (or only test files asserting removal).

- [ ] **Step 4: Run full test suite**

Run:
```bash
cd backend && pytest tests/ -v
```

Expected: all tests pass.

- [ ] **Step 5: Final commit if any cleanup was needed**

```bash
git add -u
git commit -m "chore: final cleanup for email system redesign"
```
