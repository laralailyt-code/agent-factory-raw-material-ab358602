"""Multi-source event fetcher.

Pulls from: Google News RSS, oil price feeds, USGS quakes, geopolitical APIs.
"""
from __future__ import annotations
import httpx
from typing import TypedDict


class RawEvent(TypedDict):
    source: str          # "google_news" / "oil_price" / "usgs_quake" / ...
    headline: str
    published_at: str    # ISO
    url: str


SOURCES = {
    "geopolitics_rss":  "https://news.google.com/rss/search?q=geopolitics+oil",
    "supply_chain_rss": "https://news.google.com/rss/search?q=supply+chain+disruption",
    "usgs_quakes":      "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.geojson",
    "oil_brent":        "https://api.eia.gov/v2/petroleum/pri/spt/data/",
}


def fetch_all_events() -> list[RawEvent]:
    out: list[RawEvent] = []
    with httpx.Client(timeout=15.0) as client:
        for source, url in SOURCES.items():
            try:
                r = client.get(url)
                out.extend(_parse(source, r))
            except Exception:
                continue  # skip dead sources, retry next pulse
    return out


def _parse(source: str, response: httpx.Response) -> list[RawEvent]:
    # source-specific parsing (RSS / JSON / GeoJSON)
    # ... (parser implementations) ...
    return []
