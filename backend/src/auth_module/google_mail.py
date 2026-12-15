import base64
import json
import logging
import os
from email.message import EmailMessage
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


def _fernet() -> Fernet:
    key = os.getenv("GOOGLE_TOKEN_ENCRYPTION_KEY")
    if not key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google token encryption is not configured",
        )
    try:
        return Fernet(key.encode("ascii"))
    except (UnicodeEncodeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GOOGLE_TOKEN_ENCRYPTION_KEY is invalid",
        ) from exc


def encrypt_refresh_token(refresh_token: str) -> str:
    return _fernet().encrypt(refresh_token.encode("utf-8")).decode("ascii")


def _decrypt_refresh_token(encrypted_token: str | None) -> str:
    if not encrypted_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Reconnect your Google account and grant Gmail send access",
        )
    try:
        return _fernet().decrypt(encrypted_token.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeEncodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google mail authorization is unavailable; reconnect your Google account",
        ) from exc


def _post_json(url: str, data: bytes, headers: dict[str, str]) -> dict[str, object]:
    request = Request(url, data=data, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read())
    except HTTPError as exc:
        logger.warning("Google mail request failed with HTTP %s", exc.code)
        if exc.code in {400, 401, 403}:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Google authorization is invalid or missing Gmail send access; sign in again and grant access",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google could not process the email request",
        ) from exc
    except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        reason = exc.reason if isinstance(exc, URLError) else exc
        logger.warning(
            "Google mail request to %s failed: %r",
            urlsplit(url).hostname,
            reason,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach Google to send the email",
        ) from exc
    if not isinstance(result, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google returned an invalid email response",
        )
    return result


def send_gmail_email(
    encrypted_refresh_token: str | None,
    sender: str,
    recipient: str,
    subject: str,
    body: str,
    html_body: str,
) -> None:
    client_id = os.getenv("CLIENT_ID")
    client_secret = os.getenv("CLIENT_SECRET")
    if not client_id or not client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured",
        )

    refresh_token = _decrypt_refresh_token(encrypted_refresh_token)
    token_response = _post_json(
        "https://oauth2.googleapis.com/token",
        urlencode({
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }).encode("ascii"),
        {"Content-Type": "application/x-www-form-urlencoded"},
    )
    access_token = token_response.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google did not provide an email access token",
        )

    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    message.add_alternative(html_body, subtype="html")
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")
    _post_json(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
        json.dumps({"raw": raw_message}).encode("utf-8"),
        {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
    )