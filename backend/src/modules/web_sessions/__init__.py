"""Generic web-session onboarding across sources (hh_web / superjob).

Thin dispatch layer so the frontend has one place - ``/web-sessions/{source}`` -
to connect any cookie-session source, instead of a per-source page. The real
logic lives in each source module's service (``hh_web`` / ``sj_web``).
"""
