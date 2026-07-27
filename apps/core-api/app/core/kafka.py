import logging

from confluent_kafka import Producer

from app.core.config import settings

logger = logging.getLogger(__name__)

_producer: Producer | None = None


def get_producer() -> Producer:
    global _producer
    if _producer is None:
        _producer = Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})
    return _producer


def _delivery_report(err, msg) -> None:
    if err is not None:
        logger.error("Kafka delivery failed for %s: %s", msg.key(), err)


def publish(topic: str, key: str, value: bytes, headers: dict[str, str] | None = None) -> None:
    producer = get_producer()
    kafka_headers = [(k, v.encode("utf-8")) for k, v in (headers or {}).items()]
    producer.produce(topic, key=key, value=value, headers=kafka_headers, callback=_delivery_report)
    producer.poll(0)


def flush(timeout: float = 5.0) -> None:
    get_producer().flush(timeout)
