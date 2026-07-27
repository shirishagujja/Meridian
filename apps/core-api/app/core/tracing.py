from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.propagate import inject
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from sqlalchemy import Engine

from app.core.config import settings


def setup_tracing(app: FastAPI, engine: Engine) -> None:
    """Tracing is opt-in via OTEL_EXPORTER_OTLP_ENDPOINT — unset in a plain
    `pytest` run or a laptop without the observability stack running, so
    this is a no-op rather than a hard dependency."""
    if not settings.otel_exporter_otlp_endpoint:
        return

    provider = TracerProvider(resource=Resource.create({"service.name": settings.otel_service_name}))
    exporter = OTLPSpanExporter(endpoint=f"{settings.otel_exporter_otlp_endpoint}/v1/traces")
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)

    FastAPIInstrumentor.instrument_app(app)
    SQLAlchemyInstrumentor().instrument(engine=engine)


def capture_trace_headers() -> dict[str, str]:
    """Kafka has no built-in trace propagation the way HTTP middleware does
    — the W3C traceparent has to be carried in message headers by hand so a
    consumer can continue the same trace. See docs/adr/0009."""
    carrier: dict[str, str] = {}
    inject(carrier)
    return carrier
