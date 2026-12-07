import httpx
from html import escape
from app.config import settings

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def send_verification_email(recipient_email: str, recipient_name: str, verification_url: str):
    if not settings.BREVO_API_KEY:
        raise RuntimeError("BREVO_API_KEY is missing")

    if not settings.BREVO_SENDER_EMAIL:
        raise RuntimeError("BREVO_SENDER_EMAIL is missing")

    safe_name = escape(recipient_name)
    safe_url = escape(verification_url, quote=True)

    payload = {
        "sender": {
            "name": settings.BREVO_SENDER_NAME,
            "email": settings.BREVO_SENDER_EMAIL
        },
        "to": [
            {
                "email": recipient_email,
                "name": recipient_name
            }
        ],
        "subject": "Verify your TalentBridge account",
        "htmlContent": f"""
            <html>
                <body>
                    <h2>Welcome to TalentBridge, {safe_name}!</h2>

                    <p>
                        Thank you for registering.
                        Please verify your email address
                        by clicking the button below.
                    </p>

                    <a href="{safe_url}"
                       style="background-color:#2563eb;
                       color:white;
                       padding:12px 20px;
                       text-decoration:none;
                       border-radius:5px;">
                        Verify Email
                    </a>

                    <p>
                        This verification link expires after
                        24 hours.
                    </p>

                    <p>If you did not create this account,
                    you can ignore this email.</p>
                </body>
            </html>
        """
    }

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json"
    }

    try:
        response = httpx.post(
            BREVO_API_URL,
            json=payload,
            headers=headers,
            timeout=20.0
        )

        response.raise_for_status()

        return response.json()

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Brevo rejected the email request: "
            f"HTTP {exc.response.status_code}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Could not connect to Brevo"
        ) from exc


def send_password_reset_email(recipient_email: str, recipient_name: str, reset_url: str):
    if not settings.BREVO_API_KEY:
        raise RuntimeError("BREVO_API_KEY is missing")

    if not settings.BREVO_SENDER_EMAIL:
        raise RuntimeError("BREVO_SENDER_EMAIL is missing")

    safe_name = escape(recipient_name)
    safe_url = escape(reset_url, quote=True)

    payload = {
        "sender": {
            "name": settings.BREVO_SENDER_NAME,
            "email": settings.BREVO_SENDER_EMAIL
        },
        "to": [
            {
                "email": recipient_email,
                "name": recipient_name
            }
        ],
        "subject": "Reset your TalentBridge password",
        "htmlContent": f"""
            <html>
                <body>
                    <h2>Hello {safe_name},</h2>
                    <p>We received a request to reset your TalentBridge password.</p>
                    <a href="{safe_url}">
                        Reset My Password
                    </a>
                    <p>This link expires after 10 minutes.</p>
                    <p>If you did not request this, you can ignore this email.</p>
                </body>
            </html>
        """
    }

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json"
    }

    try:
        response = httpx.post(
            BREVO_API_URL,
            json=payload,
            headers=headers,
            timeout=20.0
        )
        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Brevo rejected the email request: HTTP {exc.response.status_code}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Could not connect to Brevo"
        ) from exc
