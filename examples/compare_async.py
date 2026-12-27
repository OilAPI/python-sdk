"""Two benchmarks month by month, read at the same time.

Run: OIL_API_KEY=... python examples/compare_async.py brent wti
"""

import asyncio
import sys

from oilapi import AsyncClient


async def main():
    codes = sys.argv[1:3] if len(sys.argv) > 2 else ["brent", "wti"]
    async with AsyncClient() as oil:
        both = await asyncio.gather(*(oil.benchmarks.get(code, "month", limit=12) for code in codes))
    held = [{x["period"]: x["average"] for x in one["values"]} for one in both]
    print(f"{'':<10}" + "".join(f"{one['name'][:24]:>26}" for one in both))
    for period in sorted(set(held[0]) & set(held[1])):
        print(f"{period:<10}" + "".join(f"{h[period]:>26.2f}" for h in held))


asyncio.run(main())
