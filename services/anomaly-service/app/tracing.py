from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.propagate import extract, inject
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.config import settings

_tracer: trace.Tracer | None = None


def setup_tracing() -> None:
    global _tracer
    if not settings.otel_exporter_otlp_endpoint:
        _tracer = trace.get_tracer(__name__)
        return

    provider = TracerProvider(resource=Resource.create({"service.name": "anomaly-service"}))
    exporter = OTLPSpanExporter(endpoint=f"{settings.otel_exporter_otlp_endpoint}/v1/traces")
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    _tracer = trace.get_tracer(__name__)


@contextmanager
def continue_trace(name: str, headers: dict[str, str]):
    ctx = extract(headers)
    tracer = _tracer or trace.get_tracer(__name__)
    with tracer.start_as_current_span(name, context=ctx) as span:
        yield span


def inject_trace_headers() -> dict[str, str]:
    carrier: dict[str, str] = {}
    inject(carrier)
    return carrier
