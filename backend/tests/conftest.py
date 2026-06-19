"""Test fixtures live in the rootdir ``conftest.py`` (TZ §18, CONVENTIONS §5).

This module intentionally defines nothing: the root conftest is loaded for every
test (under ``tests/`` and ``src/``), so a single definition avoids the duplicate
session-scoped engine two conftests would create.
"""

from __future__ import annotations
