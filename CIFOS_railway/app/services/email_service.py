import aiosmtplib
from email.message import EmailMessage
from app.core.config import settings

# Garder la fonction de rendu de template telle quelle
def render_email_template(template_name: str, context: dict) -> str:
    from jinja2 import Environment, FileSystemLoader
    import os
    
    # S'assurer que le chemin est correct
    template_dir = os.path.join(os.path.dirname(__file__), "..", "..", "templates")
    env = Environment(loader=FileSystemLoader(template_dir))
    
    try:
        template = env.get_template(f"emails/{template_name}")
        return template.render(**context)
    except Exception as e:
        print(f"Erreur rendu template: {e}")
        return "Erreur lors de la génération de l'email"

async def send_email(to_email: str, subject: str, html_content: str):
    """
    Envoie un vrai email via SMTP (Gmail, SendGrid, etc.)
    """
    message = EmailMessage()
    message["From"] = settings.EMAILS_FROM_EMAIL
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(html_content, subtype="html")

    try:
        # Connexion et envoi asynchrone
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            start_tls=True, # Important pour Gmail (port 587)
            timeout=10
        )
        print(f"✅ Email envoyé avec succès à {to_email}")
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi de l'email à {to_email} : {e}")
        # Ici, tu pourrais loguer l'erreur dans un fichier de logs