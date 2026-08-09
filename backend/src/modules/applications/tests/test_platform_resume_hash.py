"""Unit tests for per-resume platform identity resolution on apply.

The apply must go out with the CHOSEN resume's own platform resume id (from
``meta.platform_sync``), so two JobPilot resumes are two separate candidates on
hh (a vacancy applied to with resume A is not "alreadyApplied" for resume B)."""

from __future__ import annotations

from types import SimpleNamespace

from src.modules.applications.services.apply_service import _platform_resume_hash


def _resume(meta: dict) -> object:
    return SimpleNamespace(meta=meta)


def test_returns_synced_hash_for_matching_source():
    resume = _resume({"platform_sync": {"hh_web": {"hash": "abc123", "pulled_at": "x"}}})
    assert _platform_resume_hash(resume, "hh_web") == "abc123"


def test_none_when_source_not_synced():
    resume = _resume({"platform_sync": {"hh_web": {"hash": "abc123"}}})
    # a different source has no linked hash -> fall back to the session default
    assert _platform_resume_hash(resume, "remoteok") is None


def test_none_when_no_platform_sync():
    assert _platform_resume_hash(_resume({}), "hh_web") is None
    assert _platform_resume_hash(_resume({"platform_sync": {}}), "hh_web") is None


def test_none_when_entry_has_no_hash():
    resume = _resume({"platform_sync": {"hh_web": {"pulled_at": "x"}}})
    assert _platform_resume_hash(resume, "hh_web") is None
