# OilAPI: Python client

The official Python client for [OilAPI](https://oilapi.net): what petrol, diesel and other fuels cost at the pump in more than 190 countries, in single states and at single stations, with the taxes in the price, the prices governments set, Brent and WTI crude, and history since 1979.

[Website](https://oilapi.net) · [Documentation](https://oilapi.net/documentation) · [Get a free key](https://oilapi.net/signup) · [Plans](https://oilapi.net/pricing) · [Support](https://oilapi.net/support)

```python
from oilapi import Client

oil = Client("your key")

for row in oil.prices.latest("diesel", region="europe", currency="usd").items():
    print(row["name"], row["price"], "dollars a", row["unit"], "on", row["date"])
```

That runs on the free key.

## Contents

- [What the data covers](#what-the-data-covers)
- [Install](#install)
- [Quick start](#quick-start)
- [What the free key opens](#what-the-free-key-opens)
- [Recipes](#recipes): [a country's prices](#a-countrys-prices) · [prices over time](#prices-over-time) · [compare countries](#compare-countries) · [a state or province](#a-state-or-province) · [cheap fuel nearby](#cheap-fuel-nearby) · [set prices](#prices-set-by-a-government) · [Brent and WTI](#brent-and-wti) · [fuel taxes](#fuel-taxes) · [what a litre is made of](#what-a-litre-is-made-of) · [from crude to the pump](#from-crude-to-the-pump) · [any series](#any-series) · [pandas](#prices-into-pandas)
- [Every endpoint](#every-endpoint)
- [Paging](#paging)
- [Async](#async)
- [Errors](#errors)
- [Limits and retries](#limits-and-retries)
- [Settings](#settings)
- [Questions](#questions)

## What the data covers

| | |
|---|---|
| **Pump prices** | More than 190 countries, by fuel, since 1979 where the record allows |
| **Regions** | States, provinces and cities where a country publishes them |
| **Stations** | More than 75,000 filling stations, each price with the time it changed and was last confirmed |
| **Set prices** | What a government has fixed, with the day each level began and ended |
| **Benchmarks** | Daily crude since 1986, and products such as petrol and heating oil |
| **Taxes** | Excise, VAT, carbon and other levies, as each level took effect |
| **What a price is made of** | Taxes, crude, refining and distribution, and how crude reaches the pump |
| **Exchange rates** | Day by day, and any price in any of these currencies |

What a country holds differs. `oil.countries.get("fr")` lists its fuels and every series.

## Install

```bash
pip install git+https://github.com/OilAPI/python-sdk
```

Python 3.9 or newer. The only dependency is [httpx](https://www.python-httpx.org).

## Quick start

1. Get a [free key](https://oilapi.net/signup). No card is needed.
2. Set it as `OIL_API_KEY`, or pass it to `Client("your key")`.
3. Ask for something:

```python
from oilapi import Client

with Client() as oil:
    for x in oil.benchmarks.list().items():
        print(x["name"], x["price"], x["currency"], "a", x["unit"], "on", x["date"])
```

An answer behaves like the data inside it, and also tells you about the call:

```python
diesel = oil.prices.retail("fr", "diesel", limit=10)
diesel["currency"], diesel["unit"]               # ('EUR', 'litre')
diesel["values"][-1]["price"]                    # the newest price
diesel.data                                      # the plain dict
diesel.meta                                      # paging, and notes on the answer
diesel.rate_limit.quota_remaining                # calls left today
```

There are more ready-to-run scripts in [`examples/`](examples).

## What the free key opens

Every call, at 50 calls a day and 10 a minute, for prices up to the end of yesterday and 30 days back. The [plans](https://oilapi.net/pricing) add today's prices and reach further back.

A date your plan does not reach raises `UpgradeRequiredError`, and its message names what opens it.

## Recipes

### A country's prices

```python
for x in oil.prices.retail("it").items():
    print(x["fuel"], x["price"], x["currency"], "a", x["unit"], "on", x["date"])

oil.prices.retail("it", fuel_group="petrol")             # the everyday petrol, whatever its code there
```

A fuel that is no longer published keeps its last price, so look at the `date`.

### Prices over time

```python
for x in oil.prices.retail("fr", "diesel", date_from="2026-12-01").items():
    print(x["date"], x["price"])

oil.prices.retail("fr", "diesel", real="latest")         # in today's money
oil.prices.retail("fr", "diesel", currency="usd")        # each day at its own rate
```

### Compare countries

```python
for x in oil.prices.latest("gasoline_95", region="europe", compare="month").items():
    print(x["name"], x["price"], x["currency"], "change", x["change"])

for block in oil.prices.retail("fr,de,es", "diesel", limit=5).items():
    print(block["country"], block["values"][-1]["price"], block["currency"])
```

`latest` puts every country in US dollars, or in the `currency` you name, and keeps the original price beside it. `price` is `None` where no exchange rate is held for the day.

### A state or province

```python
perth = oil.prices.retail("au", fuel_group="petrol", region="wa", limit=7)
for x in perth["values"]:
    print(x["date"], x["price"])
```

`meta["available_regions"]` lists the regions a country has.

### Cheap fuel nearby

```python
for station in oil.stations.list("48.8566,2.3522", "diesel", radius_km=5, sort="price").items(max=10):
    price = station["prices"][0]
    print(price["price"], price["currency"], station["brand"] or station["address"], station["city"], station["distance_km"], "km")

for x in oil.stations.history("st_gtydfc3d", "diesel").items(max=10):
    print(x["changed_at"], x["price"])
```

### Prices set by a government

```python
for x in oil.prices.set("ca", "diesel").items():
    print(x["region"], x["price"], x["currency"], "since", x["effective_from"], "before that", x["previous"])

oil.prices.set("za", date_from="2026-01-01")             # every level this year
```

### Brent and WTI

```python
for month in oil.benchmarks.get("brent", "month", date_from="2026-01-01").items():
    print(month["period"], month["average"], month["low"], "to", month["high"])

oil.benchmarks.get("wti", limit=30)                      # the last 30 days
```

### Fuel taxes

```python
for x in oil.taxes.list("gb", "diesel").items():
    level = f"{x['rate']}%" if x["amount_per_litre"] is None else f"{x['amount_per_litre']} {x['currency']} a litre"
    print(x["component"], level, "since", x["effective_from"])
```

### What a litre is made of

```python
de = oil.taxes.breakdown("de", "diesel")
for part in ("taxes", "crude", "refining", "distribution"):
    print(part, de["parts"][part], de["currency"], f"{de['shares'][part]:.0%}")
```

### From crude to the pump

```python
fr = oil.taxes.pass_through("fr", "diesel", fit="weekly")
fit = fr["weekly"]["all"]
print(f"{fit['pass_through']:.0%} of a change in crude reaches the pump, half of it by week {fit['lag50_weeks']}")
```

### Any series

```python
for x in oil.series.list("brent").items():
    print(x["series"], x["name"], x["first_date"], "to", x["last_date"], x["points"], "points")

for x in oil.series.get("crude.brent.europe", limit=10)["values"]:
    print(x["date"], x["value"])
```

### Prices into pandas

```python
import pandas as pd

df = pd.DataFrame(oil.prices.retail("fr", "diesel", date_from="2026-01-01").items())
df.set_index("date")["price"].plot()
```

## Every endpoint

The 17 endpoints here each link to their page in the documentation, with every parameter.

### Pump prices

| Call | Endpoint | What it gives |
|---|---|---|
| `prices.retail()` | [`GET /v1/prices/retail`](https://oilapi.net/documentation/prices-retail) | Pump prices of a country: every fuel now, or one `fuel` over time |
| `prices.latest()` | [`GET /v1/prices/latest`](https://oilapi.net/documentation/prices-latest) | The newest price of one fuel in every country, cheapest first, with the change over a week, a month or a year |
| `prices.set()` | [`GET /v1/prices/set`](https://oilapi.net/documentation/prices-set) | Prices a government has fixed: those in force on a day, or every level over a range, with when each began and ended |

### Stations

| Call | Endpoint | What it gives |
|---|---|---|
| `stations.list()` | [`GET /v1/stations`](https://oilapi.net/documentation/stations) | Stations near a point, in a map view, a country, town or brand, or by id, with each price and when it was last confirmed |
| `stations.get()` | [`GET /v1/stations/{id}`](https://oilapi.net/documentation/station) | One station and every price it shows |
| `stations.history()` | [`GET /v1/stations/{id}/history`](https://oilapi.net/documentation/station-history) | Every price change at a station |

### Benchmarks

| Call | Endpoint | What it gives |
|---|---|---|
| `benchmarks.list()` | [`GET /v1/benchmarks`](https://oilapi.net/documentation/benchmarks) | Every benchmark, such as Brent and WTI, with its latest price |
| `benchmarks.get()` | [`GET /v1/benchmarks/{benchmark}`](https://oilapi.net/documentation/benchmark) | One benchmark day by day, or averaged by week, month or year |

### Taxes and what a price is made of

| Call | Endpoint | What it gives |
|---|---|---|
| `taxes.list()` | [`GET /v1/taxes`](https://oilapi.net/documentation/taxes) | Fuel taxes by part: excise, VAT, carbon and other levies, as each level took effect |
| `taxes.breakdown()` | [`GET /v1/breakdown`](https://oilapi.net/documentation/breakdown) | What a litre is made of: taxes, crude, refining and distribution |
| `taxes.pass_through()` | [`GET /v1/passthrough`](https://oilapi.net/documentation/passthrough) | How much of a change in crude reaches the pump in a place, and how fast |

### Countries

| Call | Endpoint | What it gives |
|---|---|---|
| `countries.list()` | [`GET /v1/countries`](https://oilapi.net/documentation/countries) | Every country priced, what is held for it and since when |
| `countries.get()` | [`GET /v1/countries/{country}`](https://oilapi.net/documentation/country) | One country: its fuels, its stations and every series held for it |

### Series

| Call | Endpoint | What it gives |
|---|---|---|
| `series.list()` | [`GET /v1/series`](https://oilapi.net/documentation/series) | Every series held, by words in its name, family, country or product |
| `series.get()` | [`GET /v1/series/{series}`](https://oilapi.net/documentation/series-values) | One series, point by point |

### Exchange rates

| Call | Endpoint | What it gives |
|---|---|---|
| `fx.rates()` | [`GET /v1/fx`](https://oilapi.net/documentation/fx) | Units of a currency per US dollar, day by day |

### Your key

| Call | Endpoint | What it gives |
|---|---|---|
| `account.usage()` | [`GET /v1/usage`](https://oilapi.net/documentation/usage) | The plan, the calls used and left, and how far back it reads |

## Paging

Long lists come 50 rows a page. `items()` walks all of them, fetching as it goes:

```python
for x in oil.prices.retail("fr", "diesel", date_from="2024-01-01").items():   # every day
    ...
for x in oil.stations.history("st_gtydfc3d").items(max=20):                  # 20 of its changes
    ...
for page in oil.prices.latest("diesel").pages():
    print(page.meta["count"])
```

Each page is one call. With `limit` and no `date_from` you get the newest points.

## Async

`AsyncClient` has the same resources and calls:

```python
import asyncio
from oilapi import AsyncClient

async def main():
    async with AsyncClient() as oil:
        a, b = await asyncio.gather(oil.prices.retail("fr", "diesel"), oil.benchmarks.get("brent"))
        print(a["currency"], b["currency"])
        page = await oil.prices.latest("diesel")
        async for row in page.items():
            print(row["name"], row["price"], row["currency"])

asyncio.run(main())
```

## Errors

Every error extends `OilAPIError`. Those the API sends also carry `status`, `code` and `docs`, a link that explains it.

| Exception | When |
|---|---|
| `AuthenticationError` | No key, or one the API does not know |
| `UpgradeRequiredError` | The dates are further back, or newer, than your plan reads |
| `NotFoundError` | Nothing has that id or code |
| `ValidationError` | A parameter is missing, malformed or unknown; the message names it |
| `RateLimitError` | Too many calls this minute, and the retries ran out |
| `QuotaExceededError` | The day's calls are spent. They start again at 00:00 UTC |
| `ServerError` | Something went wrong on the API's side |
| `ConnectionError` | No answer came back |

```python
from oilapi import NotFoundError, UpgradeRequiredError

try:
    price = oil.prices.retail("fr", "diesel")
except NotFoundError:
    print("Not held for that country")
except UpgradeRequiredError as e:
    print(e, e.plan_needed)
```

The API's own list is on the [errors page](https://oilapi.net/documentation/errors).

## Limits and retries

- Over the minute's limit, the client waits as long as the API asks, then tries again.
- Server errors and lost connections are tried twice more, with a growing wait.
- A spent quota, a bad request or a missing plan is raised at once.
- `oil.last_rate_limit` holds the limits from the last answer, and `oil.account.usage()` reads them in full without counting as a call.

The limits for each plan are on the [plans page](https://oilapi.net/documentation/plans).

## Settings

```python
Client(
    api_key=None,          # or OIL_API_KEY
    timeout=30.0,          # seconds for one call
    max_retries=2,
    max_retry_delay=60.0,  # a longer wait is raised instead
    http_client=None,      # your own httpx.Client, for a proxy
)
```

Any path can also be asked for directly: `oil.get("/v1/stations/{id}/history", {"id": "st_gtydfc3d"})`.

## Questions

**Is there a free oil price API?** Yes. A [free key](https://oilapi.net/signup) reads crude benchmarks, pump prices and taxes up to yesterday, with no card.

**Does it have gas prices for US states?** Ask for `region`, as in `oil.prices.retail("us", region="ca")`. `meta["available_regions"]` lists what is held for a country.

**Can I find the cheapest petrol station near a place?** Yes, in the countries that publish their stations. See [cheap fuel nearby](#cheap-fuel-nearby).

**Which currency are prices in?** The country's own, or any you name with `currency`. Each price is turned at the rate of its own day.

**Does it have live oil prices?** It has daily closing prices of Brent, WTI and refined products. It is not a trading feed.

**Can an AI assistant use it?** Yes. The API has its own [MCP server](https://oilapi.net/mcp) for Claude and other assistants.

**Something is wrong or missing.** For the data or your account, use the [support page](https://oilapi.net/support). For this client, open an [issue](https://github.com/OilAPI/python-sdk/issues).

## Licence

The code is MIT licensed, see [LICENSE](LICENSE). The data is under the [API's terms](https://oilapi.net/terms).
