import logging

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

from app.config import settings

logger = logging.getLogger(__name__)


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
