"""The clients: :class:`Client` (blocking) and :class:`AsyncClient` (asyncio). Both reach every endpoint the same way."""

from __future__ import annotations

import asyncio
import json
import os
import platform
import random
import re
import time
from datetime import date, datetime, timezone
from typing import Any, Awaitable, Mapping, Optional
from urllib.parse import quote

import httpx

from . import _resources as res
from ._errors import (
    QuotaExceededError,
    APIError,
    ConnectionError,
    OilAPIError,
    RateLimitError,
    ServerError,
    error_from_response,
)
from ._response import AsyncResponse, RateLimit, Response
from ._version import __version__

__all__ = ["Client", "AsyncClient", "BASE_URL"]

BASE_URL = "https://api.oilapi.net"
_PATH_PARAM = re.compile(r"\{(\w+)\}")


def _moment(v: Any) -> Any:
    """A moment as the API reads it: UTC, to the second."""
    return v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if isinstance(v, datetime) else v


def _text(v: Any) -> str:
    """One value as the API reads it: booleans as true or false, dates as YYYY-MM-DD in UTC, a list joined by
    commas, a dict as JSON."""
    if isinstance(v, datetime):
        return (v.astimezone(timezone.utc) if v.tzinfo else v).date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, dict):
        return json.dumps(v, separators=(",", ":"))
    if isinstance(v, (list, tuple)):
        return ",".join(_text(x) for x in v)
    return str(v)


class _Base:
    """What both clients share: the key, the address, the parameters and the retry rules."""

    def __init__(self, api_key: Optional[str], *, base_url: str, timeout: float, max_retries: int,
                 max_retry_delay: float) -> None:
        key = (api_key if api_key is not None else os.environ.get("OIL_API_KEY") or "").strip()
        if not key:
            raise OilAPIError("No API key: pass it to Client(\"...\"), or set OIL_API_KEY. "
                                "Get a free key at https://oilapi.net/signup")
        self._headers = {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": f"oilapi-python/{__version__} python/{platform.python_version()}",
        }
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max(0, max_retries)
        self.max_retry_delay = max_retry_delay
        self.last_rate_limit: Optional[RateLimit] = None
        """The limits the last answer reported, or ``None`` before the first call."""

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.base_url}>"

    def build_url(self, path: str, params: Optional[Mapping[str, Any]] = None) -> tuple[str, dict[str, str]]:
        """The address and query for a path. Names in braces are filled from ``params``; ``None`` is never sent."""
        left = dict(params or {})

        def fill(m: "re.Match[str]") -> str:
            v = left.pop(m.group(1), None)
            if v is None or v == "":
                raise ValueError(f"{m.group(1)} is required for this call.")
            return quote(_text(v), safe="")

        filled = _PATH_PARAM.sub(fill, path if path.startswith("/") else "/" + path)
        return self.base_url + filled, {k: _text(_moment(v) if k.endswith("since") else v) for k, v in left.items() if v is not None}

    def _wait(self, attempt: int, retry_after: Optional[str]) -> Optional[float]:
        """Seconds to wait before the next try, or ``None`` when the API asks for longer than is allowed."""
        if retry_after is not None:
            try:
                asked = max(0.0, float(retry_after))
                return asked if asked <= self.max_retry_delay else None
            except ValueError:
                pass
        return float(min(self.max_retry_delay, 0.5 * (2 ** attempt) * (1 + random.random() / 4)))

    def _retry_in(self, e: OilAPIError, attempt: int) -> Optional[float]:
        """Retried: the minute's rate limit (the call was refused before it ran), a server error and a lost
        connection. Never: a spent quota, a bad request, a missing key or plan."""
        if attempt >= self.max_retries:
            return None
        if isinstance(e, RateLimitError):
            if isinstance(e, QuotaExceededError):
                return None
        elif not isinstance(e, (ServerError, ConnectionError)):
            return None
        r = e.response if isinstance(e, APIError) else None
        return self._wait(attempt, r.headers.get("retry-after") if r is not None else None)

    def _read(self, r: httpx.Response) -> httpx.Response:
        self.last_rate_limit = RateLimit.from_headers(r.headers)
        if r.status_code >= 400:
            raise error_from_response(r)
        return r

    @staticmethod
    def _body(r: httpx.Response) -> tuple[Any, dict[str, Any]]:
        try:
            body = r.json()
        except ValueError:
            body = None
        if not isinstance(body, dict) or "data" not in body:
            raise APIError(f"The API sent an answer this client could not read (HTTP {r.status_code}).", status=r.status_code,
                           code="bad_response", error={}, response=r)
        meta = body.get("meta")
        return body["data"], meta if isinstance(meta, dict) else {}


class Client(_Base):
    """OilAPI client.

    >>> oil = Client("...")                 # or set OIL_API_KEY
    >>> for row in oil.prices.latest("diesel").items():
    ...     print(row["name"], row["price"], row["currency"])

    Every endpoint hangs off one of the resources below, and :meth:`get` reaches any path directly. Use it in a
    ``with`` block, or call :meth:`close`, to free the connection.
    """

    def __init__(self, api_key: Optional[str] = None, *, base_url: str = BASE_URL, timeout: float = 30.0,
                 max_retries: int = 2, max_retry_delay: float = 60.0, http_client: Optional[httpx.Client] = None) -> None:
        super().__init__(api_key, base_url=base_url, timeout=timeout, max_retries=max_retries, max_retry_delay=max_retry_delay)
        self._http = http_client or httpx.Client()
        self._own_http = http_client is None
        self._sleep = time.sleep

        self.prices = res.Prices[Response](self)
        self.stations = res.Stations[Response](self)
        self.benchmarks = res.Benchmarks[Response](self)
        self.taxes = res.Taxes[Response](self)
        self.countries = res.Countries[Response](self)
        self.series = res.Series[Response](self)
        self.fx = res.Fx[Response](self)
        self.account = res.Account[Response](self)

    def __enter__(self) -> "Client":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        if self._own_http:
            self._http.close()

    def get(self, path: str, params: Optional[Mapping[str, Any]] = None) -> Response:
        """Any GET path, with its query: ``oil.get("/v1/stations/{id}/history", {"id": "st_gtydfc3d"})``."""
        url, query = self.build_url(path, params)
        attempt = 0
        while True:
            try:
                try:
                    r = self._read(self._http.get(url, params=query, headers=self._headers,
                                              timeout=self.timeout, follow_redirects=False))
                    break
                except httpx.TransportError as e:
                    raise ConnectionError(f"Could not reach the OilAPI: {e}") from e
            except OilAPIError as e:
                wait = self._retry_in(e, attempt)
                if wait is None:
                    raise
            self._sleep(wait)
            attempt += 1

        def following(where: dict[str, Any]) -> Response:
            again = {k: v for k, v in (params or {}).items() if k not in ("page", "cursor")}
            return self.get(path, {**again, **where})

        return Response(*self._body(r), r, following)


class AsyncClient(_Base):
    """OilAPI client for asyncio: the same resources and calls as :class:`Client`, awaited.

    >>> async with AsyncClient("...") as oil:
    ...     page = await oil.prices.latest("diesel")
    ...     async for row in page.items():
    ...         print(row["name"], row["price"], row["currency"])
    """

    def __init__(self, api_key: Optional[str] = None, *, base_url: str = BASE_URL, timeout: float = 30.0,
                 max_retries: int = 2, max_retry_delay: float = 60.0,
                 http_client: Optional[httpx.AsyncClient] = None) -> None:
        super().__init__(api_key, base_url=base_url, timeout=timeout, max_retries=max_retries, max_retry_delay=max_retry_delay)
        self._http = http_client or httpx.AsyncClient()
        self._own_http = http_client is None
        self._sleep = asyncio.sleep

        self.prices = res.Prices[Awaitable[AsyncResponse]](self)
        self.stations = res.Stations[Awaitable[AsyncResponse]](self)
        self.benchmarks = res.Benchmarks[Awaitable[AsyncResponse]](self)
        self.taxes = res.Taxes[Awaitable[AsyncResponse]](self)
        self.countries = res.Countries[Awaitable[AsyncResponse]](self)
        self.series = res.Series[Awaitable[AsyncResponse]](self)
        self.fx = res.Fx[Awaitable[AsyncResponse]](self)
        self.account = res.Account[Awaitable[AsyncResponse]](self)

    async def __aenter__(self) -> "AsyncClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._own_http:
            await self._http.aclose()

    async def get(self, path: str, params: Optional[Mapping[str, Any]] = None) -> AsyncResponse:
        """Any GET path, with its query."""
        url, query = self.build_url(path, params)
        attempt = 0
        while True:
            try:
                try:
                    r = self._read(await self._http.get(url, params=query, headers=self._headers,
                                                    timeout=self.timeout, follow_redirects=False))
                    break
                except httpx.TransportError as e:
                    raise ConnectionError(f"Could not reach the OilAPI: {e}") from e
            except OilAPIError as e:
                wait = self._retry_in(e, attempt)
                if wait is None:
                    raise
            await self._sleep(wait)
            attempt += 1

        async def following(where: dict[str, Any]) -> AsyncResponse:
            again = {k: v for k, v in (params or {}).items() if k not in ("page", "cursor")}
            return await self.get(path, {**again, **where})

        return AsyncResponse(*self._body(r), r, following)
