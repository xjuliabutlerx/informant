"""send_email.py — Send the HTML brief via Gmail using smtplib."""

import os
import smtplib
from email.message import EmailMessage
from email.utils import formataddr


def send_email(html_body: str, recipient: str, subject: str, sender_name: str = "Informant") -> None:
    """
    Send an HTML email via Gmail SMTP using an App Password.

    Reads GMAIL_ADDRESS and GMAIL_APP_PASSWORD from the environment.

    Args:
        html_body: The complete HTML string to use as the email body.
        recipient: The destination email address.
        subject: The email subject line.
        sender_name: Display name shown in the From field (default: "Informant").
    """
    sender = os.environ["GMAIL_ADDRESS"]
    app_password = os.environ["GMAIL_APP_PASSWORD"]

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((sender_name, sender))
    msg["To"] = recipient

    # Set a plain-text fallback for clients that don't render HTML
    plain_fallback = (
        "Your morning brief is ready. "
        "Please open this email in an HTML-capable client to read it."
    )
    msg.set_content(plain_fallback)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender, app_password)
        smtp.send_message(msg)

    print(f"Email sent to {recipient}.")
