"""Celery base task class with shared defaults (retries, logging hooks)."""

from __future__ import annotations

from asyncpg.exceptions import PostgresConnectionError, TooManyConnectionsError
from celery import Task
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError


class BaseTask(Task):
    """Project base task — extend for shared retry/observability behaviour."""

    # Retry only failures that can recover without changing application code.
    # In particular, programming errors such as an event-loop mismatch must fail
    # once and remain visible instead of creating an immediate retry storm.
    autoretry_for = (
        OperationalError,
        PostgresConnectionError,
        SQLAlchemyTimeoutError,
        TooManyConnectionsError,
    )
    retry_backoff = 15
    retry_backoff_max = 60
    retry_jitter = False
    max_retries = 3
    acks_late = True
