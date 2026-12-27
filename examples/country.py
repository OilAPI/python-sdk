"""Every fuel of a country, and the newest day by day prices of its everyday petrol.

Run: OIL_API_KEY=... python examples/country.py fr
"""

import sys
from datetime import date, timedelta

from oilapi import APIError, Client

country = sys.argv[1] if len(sys.argv) > 1 else "fr"
with Client() as oil:
    try:
        now = oil.prices.retail(country)
        petrol = oil.prices.retail(country, fuel_group="petrol", limit=14)
    except APIError as e:
        sys.exit(str(e))
    recent = (date.today() - timedelta(days=60)).isoformat()
    for x in now.items():
        # A fuel that is no longer published keeps its last price, however old.
        if x["date"] >= recent:
            print(f"{x['fuel']:<24} {x['price']:>9} {x['currency']} a {x['unit']}, {x['date']}")
    print(f"\nPetrol, {petrol['currency']} a {petrol['unit']}")
    for x in petrol["values"]:
        print(f"  {x['date']}  {x['price']}")
