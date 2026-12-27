from __future__ import annotations

import pytest

from oilapi import QuotaExceededError


@pytest.mark.asyncio
async def test_pages_and_filters(aoil, q):
    q.page([1], next_cursor="c_2")
    q.page([2], next_cursor=None)
    page = await aoil.taxes.list(country="gb")
    assert [m async for m in page.items()] == [1, 2]
    assert q.query() == {"country": "gb", "cursor": "c_2"}


@pytest.mark.asyncio
async def test_items_stop_at_max_without_fetching_more(aoil, q):
    q.page([1, 2, 3], next_cursor="c_2")
    page = await aoil.benchmarks.list()
    assert [m async for m in page.items(max=2)] == [1, 2] and len(q.requests) == 1
    assert page.has_more


@pytest.mark.asyncio
async def test_waits_out_the_minute_but_not_the_quota(aoil, q, slept):
    q.error(429, "rate_limited", {"retry-after": "2"})
    q.page({"name": "8 Rue Bailleul"})
    assert (await aoil.stations.get("st_gtydfc3d"))["name"] == "8 Rue Bailleul"
    q.error(429, "quota_exceeded", {"retry-after": "2"})
    with pytest.raises(QuotaExceededError):
        await aoil.stations.get("st_gtydfc3d")
    assert slept == [2.0]
