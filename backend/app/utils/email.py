import logging
from pathlib import Path

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

from app.config import settings

logger = logging.getLogger(__name__)

_EMAIL_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "email"


def _get_mail_config() -> ConnectionConfig | None:
    """Build mail config. Returns None if SMTP is not configured."""
    if not settings.SMTP_HOST:
        return None
    return ConnectionConfig(
        MAIL_USERNAME=settings.SMTP_USER,
        MAIL_PASSWORD=settings.SMTP_PASSWORD,
        MAIL_FROM=settings.SMTP_FROM or settings.SMTP_USER,
        MAIL_PORT=settings.SMTP_PORT,
        MAIL_SERVER=settings.SMTP_HOST,
        MAIL_STARTTLS=True,
        MAIL_SSL_TLS=False,
        USE_CREDENTIALS=True,
        VALIDATE_CERTS=True,
    )


async def send_password_reset_email(email: str, token: str, frontend_url: str) -> None:
    """Send a password reset email with the given token.

    If SMTP_HOST is empty, logs a warning and skips sending (dev mode fallback).
    """
    reset_url = f"{frontend_url}/reset-password?token={token}"

    config = _get_mail_config()
    if config is None:
        logger.warning(
            "SMTP not configured. Password reset link for %s: %s",
            email,
            reset_url,
        )
        return

    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #0f172a; color: #e2e8f0; padding: 20px;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #1e293b; border-radius: 8px; padding: 32px;">
            <h2 style="color: #3b82f6;">Cyphron - Redefinir Senha</h2>
            <p>Voce solicitou a redefinicao da sua senha.</p>
            <p>Clique no link abaixo para criar uma nova senha:</p>
            <a href="{reset_url}"
               style="display: inline-block; background-color: #3b82f6; color: white;
                      padding: 12px 24px; border-radius: 6px; text-decoration: none;
                      margin: 16px 0;">
                Redefinir Senha
            </a>
            <p style="color: #94a3b8; font-size: 14px;">
                Este link expira em 15 minutos. Se voce nao solicitou a redefinicao, ignore este email.
            </p>
        </div>
    </body>
    </html>
    """

    message = MessageSchema(
        subject="Cyphron - Redefinir Senha",
        recipients=[email],
        body=html_body,
        subtype=MessageType.html,
    )

    fm = FastMail(config)
    await fm.send_message(message)


async def send_report_email(
    recipients: list[str],
    client_name: str,
    period: str,
    score: int,
    pdf_bytes: bytes,
    pdf_filename: str,
) -> bool:
    """Send report email with PDF attachment to given recipients.

    Args:
        recipients: List of email addresses (operator + optionally client).
        client_name: Client name for email subject and body.
        period: Period string (e.g., "Mar/2026") for subject and body.
        score: Security score for the period.
        pdf_bytes: PDF file contents as bytes.
        pdf_filename: Filename for the PDF attachment.

    Returns:
        True if email sent successfully, False otherwise.
    """
    config = _get_mail_config()
    if config is None:
        logger.warning("SMTP not configured, skipping report email for %s", client_name)
        return False

    # Set template folder for Jinja2 rendering
    config.TEMPLATE_FOLDER = _EMAIL_TEMPLATE_DIR

    try:
        message = MessageSchema(
            subject=f"Relatorio de Seguranca Mensal - {client_name} - {period}",
            recipients=recipients,
            template_body={
                "client_name": client_name,
                "period": period,
                "score": score,
            },
            subtype=MessageType.html,
            attachments=[{
                "file": pdf_bytes,
                "filename": pdf_filename,
                "headers": {"Content-Type": "application/pdf"},
            }],
        )

        fm = FastMail(config)
        await fm.send_message(message, template_name="report.html")
        logger.info("Report email sent to %s for client %s", recipients, client_name)
        return True
    except Exception:
        logger.error(
            "Failed to send report email for %s to %s",
            client_name, recipients, exc_info=True,
        )
        return False


async def send_alert_email(
    recipients: list[str],
    cc: list[str],
    client_name: str,
    alerts: list[dict],
    recommendation: str,
) -> bool:
    """Send grouped alert email to client with operator CC.

    Args:
        recipients: Client email address(es).
        cc: Operator email(s) for CC per D-09.
        client_name: Client name for subject and body.
        alerts: List of dicts with keys: type_label, severity, description.
        recommendation: AI-reformulated recommendation paragraph.

    Returns:
        True if email sent successfully, False otherwise.
    """
    config = _get_mail_config()
    if config is None:
        logger.warning("SMTP not configured, skipping alert email for %s", client_name)
        return False

    config.TEMPLATE_FOLDER = _EMAIL_TEMPLATE_DIR

    try:
        message = MessageSchema(
            subject=f"Relatorio de Seguranca - Alertas Detectados - {client_name}",
            recipients=recipients,
            cc=cc,
            template_body={
                "client_name": client_name,
                "alerts": alerts,
                "recommendation": recommendation,
                "alert_count": len(alerts),
            },
            subtype=MessageType.html,
        )

        fm = FastMail(config)
        await fm.send_message(message, template_name="alert.html")
        logger.info("Alert email sent to %s (cc: %s) for client %s", recipients, cc, client_name)
        return True
    except Exception:
        logger.error(
            "Failed to send alert email for %s to %s",
            client_name, recipients, exc_info=True,
        )
        return False
