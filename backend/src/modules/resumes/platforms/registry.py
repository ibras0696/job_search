"""Resume-platform registry: ``name -> ResumePlatform`` (mirrors sources/connectors).

Adding a platform = one registration line. Only platforms the owner has a
matching connected source credential for are actually usable at runtime.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError
from src.modules.resumes.platforms.hh import HhResumePlatform
from src.modules.resumes.platforms.superjob import SjResumePlatform

if TYPE_CHECKING:
    from src.modules.resumes.platforms.base import ResumePlatform

# A resume platform is backed by a source credential of the same provider name
# (hh_web resume <- hh_web session). ``source_provider`` is that provider key.
_REGISTRY: dict[str, ResumePlatform] = {
    "hh_web": HhResumePlatform(),
    "superjob": SjResumePlatform(),
}


def get_resume_platform(name: str) -> ResumePlatform:
    platform = _REGISTRY.get(name)
    if platform is None:
        raise BadRequestError(f"Unknown resume platform: {name}", code="unknown_resume_platform")
    return platform


def all_resume_platforms() -> list[ResumePlatform]:
    return list(_REGISTRY.values())
