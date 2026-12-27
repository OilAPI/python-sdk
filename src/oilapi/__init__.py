"""The official Python client for OilAPI (https://oilapi.net).

Fuel prices at the pump by country, state and station, taxes, set prices, crude benchmarks and exchange rates.

>>> from oilapi import Client
>>> oil = Client("...")
>>> for row in oil.prices.latest("diesel").items():
...     print(row["name"], row["price"], row["currency"])
"""

from ._client import BASE_URL, AsyncClient, Client
from ._errors import (
    APIError,
    AuthenticationError,
    ConnectionError,
    NotFoundError,
    QuotaExceededError,
    RateLimitError,
    ServerError,
    OilAPIError,
    UpgradeRequiredError,
    ValidationError,
)
from ._response import AsyncResponse, RateLimit, Response
from ._version import __version__

__all__ = [
    "Client",
    "AsyncClient",
    "Response",
    "AsyncResponse",
    "RateLimit",
    "BASE_URL",
    "OilAPIError",
    "ConnectionError",
    "APIError",
    "AuthenticationError",
    "UpgradeRequiredError",
    "NotFoundError",
    "ValidationError",
    "RateLimitError",
    "QuotaExceededError",
    "ServerError",
    "__version__",
]
