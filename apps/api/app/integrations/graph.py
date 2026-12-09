"""Meta Graph API client for the Instagram endpoints this app uses.

Only three jobs live here:
- resolve which Instagram account an access token can manage,
- read the scopes a token actually carries (never assume),
- send a public comment reply.

Every failure raises `GraphError` with Meta's own message, so the dashboard can
show the real reason instead of a generic "something went wrong".
"""

from __future__ import annotations

import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

TIMEOUT = httpx.Timeout(15.0, connect=10.0)


class GraphError(RuntimeError):
    """A Graph API call failed. The message is safe to show to the owner."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _base() -> str:
    return f"https://graph.facebook.com/{get_settings().graph_api_version}"


async def _get(path: str, params: dict[str, str]) -> dict:
    url = f"{_base()}/{path.lstrip('/')}"
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(url, params=params)
    except httpx.HTTPError as exc:  # network, DNS, timeout
        logger.warning("graph: request failed for %s: %s", path, exc)
        raise GraphError("Meta se connection nahi bana. Thodi der baad try karo.") from exc

    payload = _json_or_none(response)
    if response.status_code >= 400 or not isinstance(payload, dict):
        raise GraphError(_error_message(payload, response.status_code), response.status_code)
    return payload


async def _post(path: str, data: dict[str, str]) -> dict:
    url = f"{_base()}/{path.lstrip('/')}"
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(url, data=data)
    except httpx.HTTPError as exc:
        logger.warning("graph: request failed for %s: %s", path, exc)
        raise GraphError("Meta se connection nahi bana. Thodi der baad try karo.") from exc

    payload = _json_or_none(response)
    if response.status_code >= 400 or not isinstance(payload, dict):
        raise GraphError(_error_message(payload, response.status_code), response.status_code)
    return payload


def _json_or_none(response: httpx.Response) -> dict | None:
    try:
        value = response.json()
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _error_message(payload: dict | None, status_code: int) -> str:
    error = (payload or {}).get("error") or {}
    message = error.get("message") if isinstance(error, dict) else None
    if message:
        return str(message)[:300]
    return f"Meta ne request reject kar di (HTTP {status_code})."


async def resolve_account(access_token: str, ig_user_id: str | None = None) -> dict:
    """Return {ig_user_id, username, account_type} for the token.

    Tries the connected pages first (system-user tokens), then a direct id, then
    the token's own profile. Raises GraphError when none of them resolves.
    """
    if ig_user_id:
        payload = await _get(
            ig_user_id, {"fields": "id,username,account_type", "access_token": access_token}
        )
        if payload.get("id") and payload.get("username"):
            return _account(payload)

    try:
        pages = await _get(
            "me/accounts",
            {
                "fields": "name,instagram_business_account{id,username,account_type}",
                "access_token": access_token,
            },
        )
        for page in pages.get("data") or []:
            linked = page.get("instagram_business_account") if isinstance(page, dict) else None
            if isinstance(linked, dict) and linked.get("id") and linked.get("username"):
                return _account(linked)
    except GraphError:
        # No page-level permission on this token: fall through to /me.
        pass

    payload = await _get(
        "me", {"fields": "id,username,account_type", "access_token": access_token}
    )
    if payload.get("id") and payload.get("username"):
        return _account(payload)

    raise GraphError(
        "Is token se koi Instagram professional account nahi mila. "
        "Meta dashboard me account select karke naya token banao."
    )


def _account(payload: dict) -> dict:
    return {
        "ig_user_id": str(payload["id"]),
        "username": str(payload["username"]),
        "account_type": payload.get("account_type") or None,
    }


async def token_scopes(access_token: str) -> list[str]:
    """Scopes the token really has, via /debug_token.

    Returns an empty list when Meta gives no scope list; callers must treat an
    empty list as "unknown", not as "granted".
    """
    settings = get_settings()
    if not settings.meta_configured:
        return []
    try:
        payload = await _get(
            "debug_token",
            {
                "input_token": access_token,
                "access_token": f"{settings.meta_app_id}|{settings.meta_app_secret}",
            },
        )
    except GraphError as exc:
        logger.info("graph: debug_token unavailable: %s", exc.message)
        return []
    data = payload.get("data")
    scopes = data.get("scopes") if isinstance(data, dict) else None
    if not isinstance(scopes, list):
        return []
    return [str(scope) for scope in scopes]


async def reply_to_comment(comment_id: str, message: str, access_token: str) -> dict:
    """Post a public reply to a comment."""
    if not comment_id or not message.strip():
        raise ValueError("comment_id and message are required")
    return await _post(
        f"{comment_id}/replies",
        {"message": message[:2000], "access_token": access_token},
    )
