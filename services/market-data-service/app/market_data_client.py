import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


def fetch_prices(symbols: list[str]) -> dict[str, float]:
    """Twelve Data's free tier is rate-limited (8 req/min) — batching every
    tracked symbol into one comma-separated request instead of one call per
    symbol is what keeps this usable at more than a handful of holdings."""
    if not settings.market_data_api_key or not symbols:
        return {}

    try:
        response = httpx.get(
            f"{settings.market_data_base_url}/price",
            params={"symbol": ",".join(symbols), "apikey": settings.market_data_api_key},
            timeout=10.0,
        )
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError:
        logger.exception("Market data request failed for symbols=%s", symbols)
        return {}

    # Twelve Data returns a flat {"price": "..."} for a single symbol, or
    # {"SYMBOL": {"price": "..."}, ...} for multiple.
    if len(symbols) == 1 and "price" in data:
        data = {symbols[0]: data}

    prices: dict[str, float] = {}
    for symbol in symbols:
        entry = data.get(symbol)
        if isinstance(entry, dict) and "price" in entry:
            try:
                prices[symbol] = float(entry["price"])
            except (TypeError, ValueError):
                logger.warning("Unparseable price for %s: %r", symbol, entry.get("price"))
    return prices
