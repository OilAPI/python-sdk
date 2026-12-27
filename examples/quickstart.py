"""What crude oil costs, and where diesel is cheapest and dearest. Works on the free key.

Run: OIL_API_KEY=... python examples/quickstart.py
"""

from oilapi import Client

with Client() as oil:
    for x in oil.benchmarks.list().items():
        print(f"{x['name']:<50} {x['price']:>9} {x['currency']} a {x['unit']}, {x['date']}")

    # A price is empty where no exchange rate is held for its day.
    rows = [x for x in oil.prices.latest("diesel").items() if x["price"] is not None]
    print(f"\nDiesel in {len(rows)} countries, in US dollars")
    for title, some in (("Cheapest", rows[:5]), ("Dearest", rows[-5:])):
        print(f"\n{title}")
        for x in some:
            print(f"  {x['name']:<28} {x['price']:>8.3f} a {x['unit']}, {x['date']}")
