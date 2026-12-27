"""Every endpoint, grouped as resources. Each is written once and serves both clients: on
:class:`~oilapi.Client` a call returns a :class:`~oilapi.Response`, on
:class:`~oilapi.AsyncClient` an awaitable :class:`~oilapi.AsyncResponse`.

Every plan opens every call. The plan sets how far back it reads: https://oilapi.net/pricing

``country`` is two letters, such as ``fr``. ``fuel`` is a code such as ``diesel`` or ``gasoline_95``. ``fuel_group`` is
``petrol``, ``diesel``, ``gas`` or ``heating``, and gives the everyday grade of a country whatever its code there. ``currency``
turns every price into that currency at the rate of its own day. A page holds up to 50 rows.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Generic, Mapping, Optional, Sequence, TypeVar, Union

R = TypeVar("R")

Day = Union[str, date]
"""``YYYY-MM-DD``, or a date."""


class _Resource(Generic[R]):
    def __init__(self, client: Any) -> None:
        self._c = client

    def _get(self, path: str, /, **params: Any) -> R:
        # "from" is a word Python keeps for itself, so the methods say date_from and date_to.
        named = {{"date_from": "from", "date_to": "to"}.get(k, k): v for k, v in params.items()}
        return self._c.get(path, named)  # type: ignore[no-any-return]


class Prices(_Resource[R]):
    """Pump prices: today, over time, across countries, and those set by a government."""

    def retail(self, country: str, fuel: Optional[str] = None, *, fuel_group: Optional[str] = None,
               region: Optional[str] = None, date_from: Optional[Day] = None, date_to: Optional[Day] = None,
               interval: Optional[str] = None, currency: Optional[str] = None, real: Optional[str] = None,
               limit: Optional[int] = None, page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/prices/retail``: pump prices of a country: every fuel now, or one ``fuel`` over time.
        Also a state or province with ``region``, or several countries such as ``fr,de``."""
        return self._get("/v1/prices/retail", country=country, fuel=fuel, fuel_group=fuel_group, region=region,
                         date_from=date_from, date_to=date_to, interval=interval, currency=currency, real=real,
                         limit=limit, page=page, cursor=cursor)

    def latest(self, fuel: str, *, region: Optional[str] = None,
               countries: Optional[Union[str, Sequence[str]]] = None, currency: Optional[str] = None,
               compare: Optional[str] = None, include_old: Optional[bool] = None, sort: Optional[str] = None,
               per_page: Optional[int] = None, page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/prices/latest``: the newest price of one fuel in every country, cheapest first, with the
        change over a week, a month or a year."""
        return self._get("/v1/prices/latest", fuel=fuel, region=region, countries=countries, currency=currency,
                         compare=compare, include_old=include_old, sort=sort, per_page=per_page, page=page,
                         cursor=cursor)

    def set(self, country: str, fuel: Optional[str] = None, *, region: Optional[str] = None,
            date: Optional[Day] = None, date_from: Optional[Day] = None, date_to: Optional[Day] = None,
            currency: Optional[str] = None, per_page: Optional[int] = None, page: Optional[int] = None,
            cursor: Optional[str] = None) -> R:
        """``GET /v1/prices/set``: prices a government has fixed: those in force on a day, or every level over
        a range, with when each began and ended."""
        return self._get("/v1/prices/set", country=country, fuel=fuel, region=region, date=date, date_from=date_from,
                         date_to=date_to, currency=currency, per_page=per_page, page=page, cursor=cursor)


class Stations(_Resource[R]):
    """Filling stations and their prices."""

    def list(self, near: Optional[str] = None, fuel: Optional[str] = None, *, radius_km: Optional[float] = None,
             country: Optional[str] = None, region: Optional[str] = None, city: Optional[str] = None,
             brand: Optional[str] = None, fuel_group: Optional[str] = None, sort: Optional[str] = None,
             ids: Optional[Union[str, Sequence[str]]] = None, changed_since: Optional[Union[str, datetime]] = None,
             max_checked_age_hours: Optional[float] = None, bbox: Optional[str] = None,
             include_stale: Optional[bool] = None, currency: Optional[str] = None, per_page: Optional[int] = None,
             page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/stations``: stations near a point, in a map view, a country, town or brand, or by id,
        with each price and when it was last confirmed."""
        return self._get("/v1/stations", near=near, fuel=fuel, radius_km=radius_km, country=country, region=region,
                         city=city, brand=brand, fuel_group=fuel_group, sort=sort, ids=ids,
                         changed_since=changed_since, max_checked_age_hours=max_checked_age_hours, bbox=bbox,
                         include_stale=include_stale, currency=currency, per_page=per_page, page=page, cursor=cursor)

    def get(self, station_id: str, *, currency: Optional[str] = None) -> R:  # noqa: A002
        """``GET /v1/stations/{id}``: one station and every price it shows."""
        return self._get("/v1/stations/{id}", id=station_id, currency=currency)

    def history(self, station_id: str, fuel: Optional[str] = None, *, date_from: Optional[Day] = None,  # noqa: A002
                date_to: Optional[Day] = None, currency: Optional[str] = None, per_page: Optional[int] = None,
                page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/stations/{id}/history``: every price change at a station."""
        return self._get("/v1/stations/{id}/history", id=station_id, fuel=fuel, date_from=date_from, date_to=date_to,
                         currency=currency, per_page=per_page, page=page, cursor=cursor)


class Benchmarks(_Resource[R]):
    """Crude oil and product benchmarks."""

    def list(self) -> R:
        """``GET /v1/benchmarks``: every benchmark, such as Brent and WTI, with its latest price."""
        return self._get("/v1/benchmarks")

    def get(self, benchmark: str, interval: Optional[str] = None, *, date_from: Optional[Day] = None,
            date_to: Optional[Day] = None, currency: Optional[str] = None, real: Optional[str] = None,
            limit: Optional[int] = None, page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/benchmarks/{benchmark}``: one benchmark day by day, or averaged by week, month or year."""
        return self._get("/v1/benchmarks/{benchmark}", benchmark=benchmark, interval=interval, date_from=date_from,
                         date_to=date_to, currency=currency, real=real, limit=limit, page=page, cursor=cursor)


class Taxes(_Resource[R]):
    """Taxes, and what a price is made of."""

    def list(self, country: Optional[str] = None, fuel: Optional[str] = None, *, component: Optional[str] = None,
             date_from: Optional[Day] = None, date_to: Optional[Day] = None, currency: Optional[str] = None,
             per_page: Optional[int] = None, page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/taxes``: fuel taxes by part: excise, VAT, carbon and other levies, as each level took
        effect."""
        return self._get("/v1/taxes", country=country, fuel=fuel, component=component, date_from=date_from,
                         date_to=date_to, currency=currency, per_page=per_page, page=page, cursor=cursor)

    def breakdown(self, country: Optional[str] = None, fuel: Optional[str] = None) -> R:
        """``GET /v1/breakdown``: what a litre is made of: taxes, crude, refining and distribution. The
        countries held when ``country`` is left out."""
        return self._get("/v1/breakdown", country=country, fuel=fuel)

    def pass_through(self, place: Optional[str] = None, fuel: Optional[str] = None, *,
                     fit: Optional[str] = None) -> R:
        """``GET /v1/passthrough``: how much of a change in crude reaches the pump in a place, and how fast.
        The places held when ``place`` is left out."""
        return self._get("/v1/passthrough", place=place, fuel=fuel, fit=fit)


class Countries(_Resource[R]):
    """Countries."""

    def list(self, region: Optional[str] = None, *, per_page: Optional[int] = None, page: Optional[int] = None,
             cursor: Optional[str] = None) -> R:
        """``GET /v1/countries``: every country priced, what is held for it and since when."""
        return self._get("/v1/countries", region=region, per_page=per_page, page=page, cursor=cursor)

    def get(self, country: str) -> R:
        """``GET /v1/countries/{country}``: one country: its fuels, its stations and every series held for it."""
        return self._get("/v1/countries/{country}", country=country)


class Series(_Resource[R]):
    """Every series, point by point."""

    def list(self, q: Optional[str] = None, *, family: Optional[str] = None, country: Optional[str] = None,
             product: Optional[str] = None, per_page: Optional[int] = None, page: Optional[int] = None,
             cursor: Optional[str] = None) -> R:
        """``GET /v1/series``: every series held, by words in its name, family, country or product."""
        return self._get("/v1/series", q=q, family=family, country=country, product=product, per_page=per_page,
                         page=page, cursor=cursor)

    def get(self, series: str, *, date_from: Optional[Day] = None, date_to: Optional[Day] = None,
            currency: Optional[str] = None, real: Optional[str] = None, limit: Optional[int] = None,
            page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/series/{series}``: one series, point by point."""
        return self._get("/v1/series/{series}", series=series, date_from=date_from, date_to=date_to,
                         currency=currency, real=real, limit=limit, page=page, cursor=cursor)


class Fx(_Resource[R]):
    """Exchange rates."""

    def rates(self, currency: str, *, date_from: Optional[Day] = None, date_to: Optional[Day] = None,
              limit: Optional[int] = None, page: Optional[int] = None, cursor: Optional[str] = None) -> R:
        """``GET /v1/fx``: units of a currency per US dollar, day by day."""
        return self._get("/v1/fx", currency=currency, date_from=date_from, date_to=date_to, limit=limit, page=page,
                         cursor=cursor)


class Account(_Resource[R]):
    """Your key."""

    def usage(self) -> R:
        """``GET /v1/usage``: the plan, the calls used and left, and how far back it reads. Not counted as a
        call."""
        return self._get("/v1/usage")
