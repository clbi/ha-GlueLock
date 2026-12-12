"""Minimal async client for the Glue Home REST API."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import API_KEY_NAME, API_SCOPES, API_URL

USER_AGENT = "ha-gluelock"
OPERATION_POLL_INTERVAL = 2
OPERATION_TIMEOUT = 60


class GlueError(Exception):
    """Generic API error."""


class GlueAuthError(GlueError):
    """Credentials or API key were rejected."""


class GlueConnectionError(GlueError):
    """The API could not be reached."""


class GlueOperationError(GlueError):
    """A lock or unlock operation did not complete."""


async def _read(resp: aiohttp.ClientResponse) -> Any:
    if resp.status in (401, 403):
        raise GlueAuthError(f"HTTP {resp.status}")
    if resp.status >= 400:
        text = await resp.text()
        raise GlueError(f"HTTP {resp.status}: {text}")
    if resp.status == 204:
        return None
    return await resp.json(content_type=None)


async def async_create_api_key(
    session: aiohttp.ClientSession, username: str, password: str
) -> str:
    """Create an API key from the user's Glue username and password."""
    try:
        async with session.post(
            f"{API_URL}/v1/api-keys",
            json={"name": API_KEY_NAME, "scopes": API_SCOPES},
            auth=aiohttp.BasicAuth(username, password),
            headers={"User-Agent": USER_AGENT},
            timeout=aiohttp.ClientTimeout(total=30),
        ) as resp:
            data = await _read(resp)
    except (aiohttp.ClientError, TimeoutError) as err:
        raise GlueConnectionError(str(err)) from err
    if not isinstance(data, dict) or not data.get("apiKey"):
        raise GlueError("No apiKey in response")
    return data["apiKey"]


class GlueApi:
    """Client bound to one API key."""

    def __init__(self, session: aiohttp.ClientSession, api_key: str) -> None:
        self._session = session
        self._headers = {
            "Authorization": f"Api-Key {api_key}",
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        }

    async def _request(self, method: str, path: str, json: Any = None) -> Any:
        try:
            async with self._session.request(
                method,
                f"{API_URL}{path}",
                json=json,
                headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                return await _read(resp)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise GlueConnectionError(str(err)) from err

    async def async_get_locks(self) -> list[dict[str, Any]]:
        """Return all locks on the account."""
        return await self._request("GET", "/v1/locks") or []

    async def async_get_events(self) -> list[dict[str, Any]]:
        """Return recent events for all locks, newest first."""
        return await self._request("GET", "/v1/events") or []

    async def async_operate(self, lock_id: str, operation: str) -> None:
        """Send 'lock' or 'unlock' and wait until the lock reports a result."""
        op = await self._request(
            "POST", f"/v1/locks/{lock_id}/operations", json={"type": operation}
        )
        op_id = op.get("id") if isinstance(op, dict) else None
        status = op.get("status") if isinstance(op, dict) else None
        if not op_id:
            raise GlueOperationError(f"Unexpected response: {op}")

        loop = asyncio.get_running_loop()
        deadline = loop.time() + OPERATION_TIMEOUT
        while status == "pending" and loop.time() < deadline:
            await asyncio.sleep(OPERATION_POLL_INTERVAL)
            op = await self._request(
                "GET", f"/v1/locks/{lock_id}/operations/{op_id}"
            )
            status = op.get("status") if isinstance(op, dict) else None

        if status != "completed":
            reason = op.get("reason") if isinstance(op, dict) else None
            raise GlueOperationError(
                f"{operation} ended with status {status!r}"
                + (f": {reason}" if reason else "")
            )
