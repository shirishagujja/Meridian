import json
import logging
import signal
import sys
import uuid

from confluent_kafka import Consumer, KafkaError, Producer
from prometheus_client import Counter, start_http_server

from app.config import settings
from app.db import create_alert
from app.rules import detect_anomalies
from app.tracing import continue_trace, inject_trace_headers, setup_tracing
from libs.events.schemas import Topics, TransactionEnriched

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("anomaly-service")

_running = True

processed_total = Counter("meridian_anomaly_processed_total", "Enriched transactions anomaly-service has scanned")
alerts_raised_total = Counter(
    "meridian_anomaly_alerts_raised_total", "Alerts raised by anomaly-service", ["alert_type"]
)
errors_total = Counter("meridian_anomaly_errors_total", "Messages anomaly-service failed to process")


def _handle_shutdown(signum, frame) -> None:
    global _running
    logger.info("Received signal %s, shutting down after current message", signum)
    _running = False


def _headers_to_dict(msg) -> dict[str, str]:
    return {k: v.decode("utf-8") for k, v in (msg.headers() or [])}


def _process(enriched: TransactionEnriched, producer: Producer) -> None:
    alerts = detect_anomalies(enriched)
    for alert in alerts:
        alert_id = uuid.uuid4()
        create_alert(
            alert_id=alert_id,
            user_id=alert.user_id,
            alert_type=alert.alert_type,
            severity=alert.severity,
            title=alert.title,
            detail=alert.detail,
            related_transaction_id=alert.related_transaction_id,
        )
        producer.produce(
            Topics.ALERTS_RAISED,
            key=str(alert.user_id),
            value=alert.model_dump_json().encode("utf-8"),
            headers=[(k, v.encode("utf-8")) for k, v in inject_trace_headers().items()],
        )
        alerts_raised_total.labels(alert_type=alert.alert_type).inc()
        logger.info("Raised alert %s (%s) for user %s", alert_id, alert.alert_type, alert.user_id)
    producer.flush(timeout=5.0)
    processed_total.inc()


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
    consumer.subscribe([Topics.TRANSACTIONS_ENRICHED])
    logger.info("anomaly-service consuming from %s", Topics.TRANSACTIONS_ENRICHED)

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
            enriched = TransactionEnriched.model_validate(payload)
            with continue_trace("anomaly-service.process", _headers_to_dict(msg)):
                _process(enriched, producer)
            consumer.commit(msg)
        except Exception:
            errors_total.inc()
            logger.exception("Failed to process message at offset %s; committing anyway", msg.offset())
            consumer.commit(msg)

    consumer.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
