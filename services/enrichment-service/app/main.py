import json
import logging
import signal
import sys

from confluent_kafka import Consumer, KafkaError, Producer
from prometheus_client import Counter, start_http_server

from app.categorizer import categorize_with_ai_fallback
from app.config import settings
from app.db import count_prior_occurrences, get_category_id_by_name, set_transaction_category
from app.tracing import continue_trace, inject_trace_headers, setup_tracing
from libs.events.schemas import Topics, TransactionEnriched, TransactionIngested

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("enrichment-service")

_running = True

processed_total = Counter("meridian_enrichment_processed_total", "Transactions enrichment-service has processed")
errors_total = Counter("meridian_enrichment_errors_total", "Messages enrichment-service failed to process")


def _handle_shutdown(signum, frame) -> None:
    global _running
    logger.info("Received signal %s, shutting down after current message", signum)
    _running = False


def _headers_to_dict(msg) -> dict[str, str]:
    return {k: v.decode("utf-8") for k, v in (msg.headers() or [])}


def _process(ingested: TransactionIngested, producer: Producer) -> None:
    category_name = categorize_with_ai_fallback(ingested.merchant_name)
    category_id = get_category_id_by_name(category_name) if category_name else None

    if category_id is not None:
        set_transaction_category(ingested.transaction_id, category_id)

    is_recurring = (
        count_prior_occurrences(ingested.account_id, ingested.merchant_name, ingested.txn_date) >= 2
    )

    enriched = TransactionEnriched(
        transaction_id=ingested.transaction_id,
        account_id=ingested.account_id,
        user_id=ingested.user_id,
        merchant_name=ingested.merchant_name,
        amount_minor=ingested.amount_minor,
        currency=ingested.currency,
        txn_date=ingested.txn_date,
        category_id=category_id,
        category_name=category_name,
        is_recurring=is_recurring,
    )
    producer.produce(
        Topics.TRANSACTIONS_ENRICHED,
        key=str(ingested.user_id),
        value=enriched.model_dump_json().encode("utf-8"),
        headers=[(k, v.encode("utf-8")) for k, v in inject_trace_headers().items()],
    )
    producer.flush(timeout=5.0)
    processed_total.inc()
    logger.info(
        "Enriched transaction %s: category=%s recurring=%s",
        ingested.transaction_id,
        category_name,
        is_recurring,
    )


def main() -> None:
    signal.signal(signal.SIGTERM, _handle_shutdown)
    signal.signal(signal.SIGINT, _handle_shutdown)

    setup_tracing()
    start_http_server(settings.metrics_port)
    logger.info("Metrics exposed on :%d/metrics", settings.metrics_port)

    consumer = Consumer(
        {
            "bootstrap.servers": settings.kafka_bootstrap_servers,
            "group.id": settings.consumer_group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    producer = Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})
    consumer.subscribe([Topics.TRANSACTIONS_INGESTED])
    logger.info("enrichment-service consuming from %s", Topics.TRANSACTIONS_INGESTED)

    while _running:
        msg = consumer.poll(timeout=1.0)
        if msg is None:
            continue
        if msg.error():
            if msg.error().code() == KafkaError._PARTITION_EOF:
                continue
            logger.error("Kafka consumer error: %s", msg.error())
            continue

        try:
            payload = json.loads(msg.value())
            ingested = TransactionIngested.model_validate(payload)
            with continue_trace("enrichment-service.process", _headers_to_dict(msg)):
                _process(ingested, producer)
            consumer.commit(msg)
        except Exception:
            # A single malformed/unprocessable message should not wedge the
            # consumer forever. Logged for follow-up; committed so the
            # partition keeps moving (documented tradeoff — no DLQ yet).
            errors_total.inc()
            logger.exception("Failed to process message at offset %s; committing anyway", msg.offset())
            consumer.commit(msg)

    consumer.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
