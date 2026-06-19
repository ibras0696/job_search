"""Celery base task class with shared defaults (retries, logging hooks)."""

from __future__ import annotations

from celery import Task


class BaseTask(Task):
    """Project base task — extend for shared retry/observability behaviour."""

    autoretry_for = (Exception,)
    retry_backoff = True
    retry_backoff_max = 60
    max_retries = 3
    acks_late = True
