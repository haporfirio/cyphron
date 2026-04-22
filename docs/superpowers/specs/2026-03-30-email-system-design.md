# Email System Redesign — Cyphron

**Date:** 2026-03-30
**Status:** Approved
**Author:** Henrique + Claude

---

## Context

Cyphron is a security monitoring platform operated by a single consultant (Henrique) serving Brazilian SMBs. The dashboard is operator-only — clients never log in. Email is the only digital touchpoint with clients between biweekly/monthly meetings.

The existing email system sends automated CRITICAL alert emails (with AI-reformulated recommendations and 15-minute grouping) and monthly reports with PDF attachments. Both contain sensitive security data that could be exploited if intercepted.

## Problem

Automated emails carrying detailed security data (CVEs, vulnerability descriptions, security scores, PDF reports) represent a security risk. If a client's email is compromised, an attacker gains a roadmap of the client's weaknesses.

## Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Email content | Generic, no technical details | Zero information leakage if email compromised |
| Incident notification trigger | Manual (operator-triggered) | Henrique reviews and validates before any client communication |
| Monthly status email | Automated | Contains no sensitive data — just "monitoring is active" |
| PDF attachment | Removed from email | PDF stays in dashboard for operator use only |
| Automated CRITICAL alerts to clients | Removed | Replaced by manual notification |
| Email audit log | Database table | Legal/compliance trail of all notifications sent |
| Telegram for operator | Unchanged | Remains the primary alert channel for Henrique |

## Email Types

### 1. Incident Notification (Manual)

**Trigger:** Operator clicks "Notificar Cliente" button on alert detail screen.

**Flow:**
1. Button visible only on CRITICAL/HIGH alerts, only if client has email registered
2. Button disabled if notification already sent for that alert
3. Click opens modal with:
   - Client name and email (read-only)
   - Pre-filled editable textarea with default message
   - "Cancelar" and "Enviar notificação" buttons
4. On confirm: POST `/api/alerts/{alert_id}/notify` with edited message
5. Backend sends email, creates `email_log` record
6. Frontend shows success/error feedback, button changes to "Notificacao enviada" (disabled)

**Default message:**
> "Prezado(a), identificamos uma situação que requer atenção em sua infraestrutura. Nossa equipe entrará em contato para detalhar as medidas necessárias. — Equipe Cyphron"

**Email:**
- Subject: "Cyphron — Notificação de Segurança"
- Body: operator-edited text
- Footer: "Este é um comunicado da Cyphron. Para dúvidas, entre em contato com seu consultor de segurança."
- No images, no links, no attachments, no tracking pixels

### 2. Monthly Status Confirmation (Automated)

**Trigger:** Celery Beat task, 1st of each month.

**Recipients:** All clients with `email_notifications_enabled=True` and valid email.

**Email:**
- Subject: "Cyphron — Monitoramento Ativo"
- Body: "Prezado(a), informamos que o monitoramento de segurança da sua infraestrutura está ativo e operando normalmente. Caso tenha dúvidas, entre em contato com seu consultor. — Equipe Cyphron"
- Same footer as incident notification
- No data, no scores, no attachments

## Database Changes

### New table: `email_log`

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key (auto-increment, matches existing schema convention) |
| `client_id` | INTEGER | FK -> clients |
| `alert_id` | INTEGER (nullable) | FK -> alerts (null for monthly emails) |
| `type` | ENUM | `incident_notification` or `monthly_status` |
| `recipient_email` | VARCHAR | Email address at time of sending |
| `subject` | VARCHAR | Email subject line |
| `body` | TEXT | Full text sent (what operator confirmed/edited) |
| `status` | ENUM | `sent` or `failed` |
| `error_message` | TEXT (nullable) | Error details if failed |
| `sent_at` | TIMESTAMP | When the email was sent |
| `sent_by` | VARCHAR | `operator` or `system` |
| `created_at` | TIMESTAMP | Record creation time (server default) |

- `alert_id` is nullable because monthly emails are not tied to a specific alert
- `recipient_email` is captured at send time (if client changes email later, log reflects what was used)
- Audit log is immutable — no updates, no deletes
- Indexes on `client_id` and `alert_id` for lookup performance
- Follows `AuditLog` pattern (own `created_at`, no `updated_at` since records are immutable)

## Backend Changes

### New

- `POST /api/alerts/{alert_id}/notify` — manual incident notification endpoint
  - Rate limit: `10/minute` (consistent with existing mutating endpoints)
  - Validates alert exists, client has email
  - Validates no prior notification for this alert (query `email_log` for `alert_id`)
  - Sends email via fastapi-mail
  - Creates `email_log` record
  - Request body: `{ "message": string }` (required, max 2000 chars)
  - Response (success 200): `{ "status": "sent", "email_log_id": int }`
  - Response (404): alert not found
  - Response (409): notification already sent for this alert
  - Response (422): client has no email registered
  - Response (500): email send failure (logged in `email_log` with `status=failed`)
- `send_incident_notification(client_email, subject, body)` in `email.py`
- `send_monthly_status(client_email)` in `email.py`
- Celery Beat task for monthly status emails (modifies existing `generate-monthly-reports` task — PDF generation stays but email sending switches to generic status)
- `AlertResponse` schema additions: `notification_sent: bool` (derived from `email_log` query) and `client_has_email: bool` (derived from client relationship)

### Removed

- `alert_email_service.py` — entire file (15-minute grouping, AI reformulation, automated client alerts)
- `send_report_email()` — PDF attachment sending function
- `send_alert_email()` — automated alert email function
- `templates/email/alert.html` — old alert email template
- `templates/email/report.html` — old report email template
- `alert_email_service` from Celery autodiscover list in `celery_app.py`
- `POST /api/reports/{report_id}/send-email` endpoint in `reports.py` (depends on removed `send_report_email()`)

### Modified

- `email.py` — cleaned up, old functions replaced with new ones
- Monthly Celery Beat task — PDF generation stays for dashboard, email sending switches to generic status
- Client model — `email_alerts_enabled` and `email_report_enabled` consolidated into single `email_notifications_enabled` flag
  - Migration logic: `email_notifications_enabled = email_alerts_enabled OR email_report_enabled`
  - Old columns dropped after migration
- `monitor_service.py` — remove `_dispatch_alert_email()` function and all call sites that dispatch automated client alert emails

### Unchanged

- `send_password_reset_email()` — operational, not client-facing
- All monitors, alert creation, Telegram notifications
- PDF report generation (stays in dashboard, just not emailed)
- All scoring, dashboard, client management

## Frontend Changes

### Alert Detail Screen

- New "Notificar Cliente" button
  - Condition: alert severity is CRITICAL or HIGH
  - Condition: client has email registered
  - Disabled state: notification already sent for this alert
- Notification modal:
  - Client name + email (read-only)
  - Textarea with default message (editable)
  - Cancel + Send buttons
  - Success/error toast after send
  - Button state changes to "Notificação enviada" (disabled) on success

### No new pages or screens

All changes are contained within the existing alert detail view.

## Email Template Specs

Both templates use:
- Simple HTML (text on white background)
- Mobile responsive
- No images, no logos, no tracking pixels, no external links
- Sender name: "Cyphron" (not personal email)
- Portuguese (Brazil) language

## Security Considerations

- No sensitive data in any client-facing email
- No links to dashboard (clients don't have access)
- No PDF attachments
- Email content is generic enough that interception reveals nothing exploitable
- Audit log provides accountability without exposing data in email
- Operator remains the security filter — no automated sensitive communication
