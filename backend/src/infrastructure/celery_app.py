"""Celery application factory (worker + beat share this instance).

Broker = RabbitMQ, result backend = Redis. Task modules are auto-discovered from
the domain modules as they add ``tasks.py`` files.
"""

from __future__ import annotations

import importlib.util
import pkgutil

from celery import Celery

# Load every ORM model so the worker/beat process has complete SQLAlchemy
# metadata (FK targets resolvable). Unlike the API, these processes never import
# main.py, so without this a send that touches e.g. AiUsageEvent would fail with
# NoReferencedTableError because `users` was never registered.
import src.infrastructure.models_registry  # noqa: F401
from src.config import settings
from src.infrastructure.celery_base import BaseTask


def _task_packages() -> list[str]:
    """Every ``src.modules.<name>`` package that ships a ``tasks.py``.

    Celery's ``autodiscover_tasks`` imports ``<package>.tasks`` for each package
    it is handed - it does NOT recurse into sub-packages. Passing the parent
    ``"src.modules"`` therefore looked for a non-existent ``src.modules.tasks``
    and silently registered nothing, so beat's ``autopilot.scan`` reached a
    worker that had never imported the task (``KeyError: 'autopilot.scan'``).
    Enumerating the sub-packages that actually define tasks keeps discovery
    automatic while giving Celery the concrete package list it expects.
    """
    import src.modules as modules_pkg

    packages: list[str] = []
    for module in pkgutil.iter_modules(modules_pkg.__path__):
        if not module.ispkg:
            continue
        name = f"src.modules.{module.name}"
        if importlib.util.find_spec(f"{name}.tasks") is not None:
            packages.append(name)
    return packages

celery_app = Celery(
    "jobpilot",
    broker=settings.rabbitmq_url,
    backend=settings.redis_url,
    task_cls=BaseTask,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)

# Intervals are config-driven (settings / .env), so cadence can be tuned per
# environment without editing code - only a beat restart is needed to pick it up.
celery_app.conf.beat_schedule = {
    "autopilot-scan": {  # авто-отклик: обходит всех с включённым автопилотом
        "task": "autopilot.scan",
        "schedule": float(settings.autopilot_scan_interval_seconds),
    },
    "applications-sync-statuses": {  # синхронизация статусов откликов (read-only, дешевле)
        "task": "applications.sync_statuses",
        "schedule": float(settings.status_sync_interval_seconds),
    },
}

# Domain modules expose Celery tasks under `src.modules.<name>.tasks`.
celery_app.autodiscover_tasks(_task_packages())
