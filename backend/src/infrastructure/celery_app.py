"""Celery application factory (worker + beat share this instance).

Broker = RabbitMQ, result backend = Redis. Task modules are auto-discovered from
the domain modules as they add ``tasks.py`` files.
"""

from __future__ import annotations

from celery import Celery

from src.config import settings
from src.infrastructure.celery_base import BaseTask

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

# Domain modules expose Celery tasks under `src.modules.<name>.tasks`.
celery_app.autodiscover_tasks(["src.modules"])
