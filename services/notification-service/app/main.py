import json
import logging
import signal
import sys

import redis
from confluent_kafka import Consumer, KafkaError
from prometheus_client import Counter, start_http_server

from app.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("notification-service")

_running = True

_TOPIC_TO_NOTIFICATION_TYPE = {
    "alerts.raised": "alert",
    "insights.generated": "insight",
}

forwarded_total = Counter("meridian_notification_forwarded_total", "Notifications forwarded to Redis", ["type"])
errors_total = Counter("meridian_notification_errors_total", "Messages notification-service failed to forward")


def _handle_shutdown(signum, frame) -> None:
    global _running
    logger.info("Received signal %s, shutting down after current message", signum)
    _running = False


def main() -> None:
    signal.signal(signal.SIGTERM, _handle_shutdown)
    signal.signal(signal.SIGINT, _handle_shutdown)

    start_http_server(settings.metrics_port)
    logger.info("Metrics exposed on :%d/metrics", settings.metrics_port)

    redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    consumer = Consumer(
        {
            "bootstrap.servers": settings.kafka_bootstrap_servers,
            "group.id": settings.consumer_group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe(list(_TOPIC_TO_NOTIFICATION_TYPE.keys()))
    logger.info("notification-service consuming from %s", list(_TOPIC_TO_NOTIFICATION_TYPE.keys()))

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
            user_id = payload["user_id"]
            notification_type = _TOPIC_TO_NOTIFICATION_TYPE[msg.topic()]
            channel = f"notifications:{user_id}"
            redis_client.publish(channel, json.dumps({"type": notification_type, "data": payload}))
            forwarded_total.labels(type=notification_type).inc()
            logger.info("Forwarded %s to %s", notification_type, channel)
            consumer.commit(msg)
        except Exception:
            errors_total.inc()
            logger.exception("Failed to forward message at offset %s; committing anyway", msg.offset())
            consumer.commit(msg)

    consumer.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
