"""Prometheus metrics registry + ASGI exposition (TZ §19).

Operational/infra metrics only (HTTP load, errors, latency, AI calls). Product
analytics (leads, funnels) live in the `analytics` module, not here (TZ §12.6).
"""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

http_requests_total = Counter(
    "jobpilot_http_requests_total",
    "Total HTTP requests.",
    labelnames=("method", "path", "status"),
)

http_request_duration_seconds = Histogram(
    "jobpilot_http_request_duration_seconds",
    "HTTP request latency in seconds.",
    labelnames=("method", "path"),
)

ai_calls_total = Counter(
    "jobpilot_ai_calls_total",
    "Total AI provider calls.",
    labelnames=("provider", "status"),
)


def render_metrics() -> tuple[bytes, str]:
    """Return the Prometheus exposition payload and its content type."""
    return generate_latest(), CONTENT_TYPE_LATEST
