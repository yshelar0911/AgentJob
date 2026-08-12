from __future__ import annotations

import httpx

from app.settings import settings


def notify_telegram(message: str) -> bool:
    if not settings.telegram_token or not settings.telegram_chat_id:
        return False

    url = f"https://api.telegram.org/bot{settings.telegram_token}/sendMessage"
    try:
        response = httpx.post(
            url,
            data={"chat_id": settings.telegram_chat_id, "text": message},
            timeout=settings.request_timeout_seconds,
        )
        return response.is_success
    except httpx.HTTPError:
        return False


def notify_manual(company: str, url: str, reason: str) -> bool:
    return notify_telegram(
        f"JobPilot manual action required\nCompany: {company}\nReason: {reason}\nURL: {url}"
    )
