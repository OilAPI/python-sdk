"""What a litre costs before and after taxes, country by country.

Run: OIL_API_KEY=... python examples/litre.py diesel de fr it es
"""

import sys

from oilapi import APIError, Client

fuel, *countries = sys.argv[1:] if len(sys.argv) > 2 else ["diesel", "de", "fr", "it", "es"]
with Client() as oil:
    print(f"{'':<14} {'price':>7} {'taxes':>7} {'crude':>7} {'refining':>9} {'the rest':>9}")
    for country in countries:
        try:
            x = oil.taxes.breakdown(country, fuel)
        except APIError as e:
            print(f"{country:<14} {e}")
            continue
        p = x["parts"]
        print(f"{x['name']:<14} {x['price']:>7.3f} {p['taxes']:>7.3f} {p['crude']:>7.3f} {p['refining']:>9.3f} {p['distribution']:>9.3f}  {x['currency']}, {x['date']}")
