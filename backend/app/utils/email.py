import asyncio
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.config import settings

logger = logging.getLogger(__name__)

_EMAIL_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "email"
_jinja_env = Environment(loader=FileSystemLoader(str(_EMAIL_TEMPLATE_DIR)), autoescape=True)


def _smtp_configured() -> bool:
    return bool(settings.SMTP_HOST)


def _send_smtp(recipient: str, subject: str, html_body: str) -> None:
    """Send an email via SMTP (synchronous — run in thread)."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html"))

    if settings.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT) as s:
            s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            s.send_message(msg)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as s:
            s.starttls()
            s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            s.send_message(msg)


def _render_template(template_name: str, **kwargs: str) -> str:
    template = _jinja_env.get_template(template_name)
    return template.render(**kwargs)


async def send_renewal_email(
    email: str, client_name: str, period_end_iso: str
) -> bool:
    """Send a lightweight renewal confirmation (Pix manual flow).

    Used when the operator manually extends a subscription by 30 days
    after receiving off-platform payment. Plain inline HTML — no
    template dependency — so this path keeps working even if the
    templates directory is misconfigured in a new environment.
    """
    if not _smtp_configured():
        logger.warning(
            "SMTP not configured. Manual renewal for %s new period_end=%s",
            email, period_end_iso,
        )
        return False

    subject = "Cyphron — assinatura renovada"
    html_body = f"""
    <!doctype html>
    <html><body style="font-family: Arial, sans-serif; background:#f6f7f9; padding:32px; color:#111;">
      <div style="max-width:520px; margin:0 auto; background:#fff; border-radius:8px; padding:28px;">
        <h2 style="margin:0 0 12px; color:#00874a;">Assinatura renovada</h2>
        <p>Olá, {client_name},</p>
        <p>Confirmamos o recebimento do seu pagamento. Sua assinatura Cyphron
        está ativa e válida até <strong>{period_end_iso}</strong>.</p>
        <p>Você pode continuar acessando seu painel normalmente em
        <a href="https://cyphronsec.com/login" style="color:#00874a;">cyphronsec.com/login</a>.</p>
        <p style="color:#667; font-size:12px; margin-top:24px;">
        Qualquer dúvida, responda este e-mail ou escreva para
        <a href="mailto:support@cyphronsec.com" style="color:#667;">support@cyphronsec.com</a>.
        </p>
      </div>
    </body></html>
    """
    try:
        await asyncio.to_thread(_send_smtp, email, subject, html_body)
        logger.info("Renewal email sent to %s", email)
        return True
    except Exception as e:
        logger.error("Failed to send renewal email to %s: %s", email, e)
        return False


async def send_password_reset_email(email: str, token: str, frontend_url: str) -> None:
    """Send a password reset email with the given token."""
    reset_url = f"{frontend_url}/reset-password?token={token}"

    if not _smtp_configured():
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

    await asyncio.to_thread(_send_smtp, email, "Cyphron - Redefinir Senha", html_body)


async def send_incident_notification(
    recipient_email: str,
    subject: str,
    body: str,
) -> None:
    """Send a generic incident notification email to a client."""
    if not _smtp_configured():
        logger.warning("SMTP not configured — skipping incident notification")
        return

    html_body = _render_template("notification.html", body=body)
    await asyncio.to_thread(_send_smtp, recipient_email, subject, html_body)
    logger.info("Incident notification sent to %s", recipient_email)


async def send_invitation_email(
    email: str, client_name: str, activation_url: str
) -> bool:
    """Send branded invitation email with activation link.

    Returns True on success, False on failure (never raises).
    """
    if not _smtp_configured():
        logger.warning(
            "SMTP not configured. Activation link for %s: %s",
            email,
            activation_url,
        )
        return False

    try:
        html_body = _render_template(
            "invitation.html",
            client_name=client_name,
            activation_url=activation_url,
        )
        await asyncio.to_thread(
            _send_smtp, email, "Cyphron - Ative sua conta", html_body
        )
        logger.info("Invitation email sent to %s", email)
        return True
    except Exception as e:
        logger.error("Failed to send invitation email to %s: %s", email, e)
        return False


async def send_report_email(
    recipients: list[str],
    client_name: str,
    period: str,
    score: float,
    pdf_bytes: bytes,
    pdf_filename: str,
) -> bool:
    """Send report email with PDF attachment to one or more recipients.

    Returns True on success, False on failure (never raises).
    """
    if not _smtp_configured():
        logger.warning(
            "SMTP not configured. Skipping report email for %s (%s)",
            client_name,
            period,
        )
        return False

    try:
        html_body = _render_template(
            "report.html",
            body={
                "client_name": client_name,
                "period": period,
                "score": score,
            },
        )

        def _send_with_attachment() -> None:
            for recipient in recipients:
                msg = MIMEMultipart("mixed")
                msg["Subject"] = f"Cyphron — Relatório de Segurança — {client_name}"
                msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
                msg["To"] = recipient

                from email.mime.base import MIMEBase
                from email import encoders

                html_part = MIMEText(html_body, "html")
                msg.attach(html_part)

                attachment = MIMEBase("application", "pdf")
                attachment.set_payload(pdf_bytes)
                encoders.encode_base64(attachment)
                attachment.add_header(
                    "Content-Disposition",
                    f'attachment; filename="{pdf_filename}"',
                )
                msg.attach(attachment)

                if settings.SMTP_PORT == 465:
                    with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT) as s:
                        s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                        s.send_message(msg)
                else:
                    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as s:
                        s.starttls()
                        s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                        s.send_message(msg)

        await asyncio.to_thread(_send_with_attachment)
        logger.info(
            "Report email sent to %s for %s (%s)", recipients, client_name, period
        )
        return True
    except Exception as e:
        logger.error("Failed to send report email: %s", e)
        return False


async def send_checkout_email(
    email: str, client_name: str, checkout_url: str
) -> bool:
    """Send Stripe Checkout link to client via email.

    Per D-08: operator sends checkout link after client activation.
    Returns True on success, False on failure (never raises).
    """
    if not _smtp_configured():
        logger.warning(
            "SMTP not configured. Checkout link for %s: %s",
            email,
            checkout_url,
        )
        return False

    try:
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #0A1024; color: #e2e8f0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: #111827; border-radius: 8px; padding: 32px;">
                <h2 style="color: #0066FF;">Cyphron - Ative sua Assinatura</h2>
                <p>Ola, {client_name}!</p>
                <p>Seu monitoramento de seguranca esta configurado e pronto. Para ativar sua assinatura e garantir protecao continua, clique no botao abaixo:</p>
                <a href="{checkout_url}"
                   style="display: inline-block; background-color: #0066FF; color: white;
                          padding: 14px 28px; border-radius: 6px; text-decoration: none;
                          margin: 16px 0; font-weight: bold;">
                    Ativar Assinatura
                </a>
                <p style="color: #94a3b8; font-size: 14px;">
                    Este link e unico e seguro. Voce sera redirecionado para o ambiente de pagamento da Stripe.
                </p>
                <p style="color: #94a3b8; font-size: 13px; margin-top: 24px;">
                    Duvidas? Responda este email ou entre em contato com seu consultor.
                </p>
            </div>
        </body>
        </html>
        """
        await asyncio.to_thread(
            _send_smtp, email, "Cyphron - Ative sua Assinatura", html_body
        )
        logger.info("Checkout email sent to %s", email)
        return True
    except Exception as e:
        logger.error("Failed to send checkout email to %s: %s", email, e)
        return False


async def send_monthly_status(recipient_email: str) -> None:
    """Send the generic monthly monitoring-active status email."""
    if not _smtp_configured():
        logger.warning("SMTP not configured — skipping monthly status email")
        return

    body = (
        "Prezado(a), informamos que o monitoramento de segurança da sua "
        "infraestrutura está ativo e operando normalmente. Caso tenha "
        "dúvidas, entre em contato com seu consultor. — Equipe Cyphron"
    )
    html_body = _render_template("notification.html", body=body)
    await asyncio.to_thread(
        _send_smtp, recipient_email, "Cyphron — Monitoramento Ativo", html_body
    )
    logger.info("Monthly status email sent to %s", recipient_email)
