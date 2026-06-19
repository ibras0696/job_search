"""LLM adapter layer (TZ §7, §24, CONVENTIONS §4).

One file per provider adapter. New providers are added as a new adapter file +
one registration line in `registry.py` — the core is never touched (OCP).
"""
