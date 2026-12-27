"""The cheapest stations around a point.

Run: OIL_API_KEY=... python examples/cheapest_nearby.py 48.8566,2.3522 diesel
"""

import sys

from oilapi import APIError, Client

near = sys.argv[1] if len(sys.argv) > 1 else "48.8566,2.3522"
fuel = sys.argv[2] if len(sys.argv) > 2 else "diesel"
with Client() as oil:
    try:
        found = oil.stations.list(near, fuel, radius_km=10, sort="price", max_checked_age_hours=72)
    except APIError as e:
        sys.exit(str(e))
    for x in found.items(max=10):
        for p in x["prices"]:
            if p["fuel"] == fuel:
                where = ", ".join(v for v in (x["brand"] or x["name"], x["address"], x["city"]) if v)
                print(f"{p['price']:>8} {p['currency']}  {x['distance_km']:>5} km  {where}")
    if not len(found):
        print("No station with that fuel is held around there.")
