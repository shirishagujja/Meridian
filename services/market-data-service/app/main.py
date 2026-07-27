import logging
import signal
import sys
import time
from datetime import datetime, timezone

from confluent_kafka import Producer
from prometheus_client import Counter, start_http_server

from app.config import settings
from app.db import get_tracked_symbols, update_price
from app.market_data_client import fetch_prices
from libs.events.schemas import PricesUpdated, Topics

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("market-data-service")

_running = True

prices_updated_total = Counter("meridian_market_data_prices_updated_total", "Prices updated per poll cycle")


def _handle_shutdown(signum, frame) -> None:
    global _running
    logger.info("Received signal %s, shutting down", signum)
    _running = False


def _poll_once(producer: Producer) -> None:
    tracked = get_tracked_symbols()
    if not tracked:
        logger.info("No holdings or watchlist items tracked yet; nothing to price")
        return

    if not settings.market_data_api_key:
        logger.info(
            "MARKET_DATA_API_KEY not set; skipping price fetch for %d tracked symbol(s). "
            "Free key: https://twelvedata.com/pricing",
            len(tracked),
        )
        return

    prices = fetch_prices(list(tracked.keys()))
    for symbol, price in prices.items():
        security_id = tracked[symbol]
        price_minor = round(price * 100)
        update_price(security_id, price_minor)

        event = PricesUpdated(
            security_id=security_id, symbol=symbol, price_minor=price_minor, as_of=datetime.now(timezone.utc)
        )
        producer.produce(Topics.PRICES_UPDATED, key=symbol, value=event.model_dump_json().encode("utf-8"))
        prices_updated_total.inc()
        logger.info("Updated %s: $%.2f", symbol, price)

    producer.flush(timeout=5.0)


def main() -> None:
    signal.signal(signal.SIGTERM, _handle_shutdown)
    signal.signal(signal.SIGINT, _handle_shutdown)

    start_http_server(settings.metrics_port)
    logger.info("Metrics exposed on :%d/metrics", settings.metrics_port)

    producer = Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})
    logger.info("market-data-service polling every %ss", settings.poll_interval_seconds)

    while _running:
        try:
            _poll_once(producer)
        except Exception:
            logger.exception("Poll cycle failed; will retry next interval")

        for _ in range(settings.poll_interval_seconds):
            if not _running:
                break
            time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
