"""Mode 3 (``ai_tailored_resume``) collaborator: before each send, rewrite the
owner's ONE hh resume to fit the vacancy, and produce a tailored cover letter.

Design (chosen with the user): keep a single hh resume and REWRITE its fields per
vacancy via the partial-edit endpoint (``hh_push`` update path, already working) -
this avoids hh's resume-count limit and the publish step that a "new resume per
vacancy" approach needs. Sends are sequential + paced, so each apply uses the
resume freshly tailored for that vacancy.

Best-effort and injected (DIP): resolves the owner's LLM + hh credentials, tailors
the resume (``resume_tailor``), rewrites the hh resume by hash, and writes the
letter (``cover_letter``). Any failure returns ``None`` so the send falls back to
the base resume + the normal AI letter rather than aborting the run.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.infrastructure.uow import UnitOfWork
from src.modules.ai.cover_letter import generate_cover_letter
from src.modules.ai.usage import TASK_RESUME_TAILOR, track_ai_usage
from src.modules.resumes.domain import rules
from src.modules.resumes.llm_credential import resolve_llm_credential
from src.modules.resumes.platforms.hh_push import push_resume
from src.modules.resumes.resume_tailor import tailor_resume
from src.modules.sources.source_credential import resolve_source_credential

if TYPE_CHECKING:
    import uuid

logger = logging.getLogger(__name__)

_HH_SOURCE = "hh_web"


class TailoredResumeApplier:
    """Tailor + rewrite the owner's hh resume per vacancy, return a tailored letter."""

    async def prepare_for(
        self,
        owner_id: uuid.UUID,
        *,
        base_resume: str,
        title: str,
        vacancy_title: str,
        vacancy_text: str,
        resume_hash: str | None = None,
    ) -> str | None:
        """Rewrite the hh resume to fit the vacancy; return a tailored cover letter.

        ``resume_hash`` MUST be the SAME hh resume the apply will go out with (the
        selected resume's own hash) - otherwise we'd tailor one resume and apply
        with another. Falls back to the session's default resume id. Returns
        ``None`` (leaving the resume as-is) if there's no hh resume to rewrite or
        any AI/hh step fails - the caller then applies with the base resume.
        """
        try:
            async with UnitOfWork() as uow:
                llm = await resolve_llm_credential(uow.session, owner_id)
                source = await resolve_source_credential(uow.session, owner_id, _HH_SOURCE)
            target_hash = (resume_hash or "").strip() or str(
                (getattr(source, "meta", {}) or {}).get("hh_resume_id") or ""
            ).strip()
            if source is None or not target_hash:
                return None  # nothing to rewrite - fall back to base resume

            tailored = await self._tailor(owner_id, llm, base_resume, vacancy_title, vacancy_text)
            meta = rules.normalize_meta(tailored.fields)
            tailored_text = rules.render_raw_text(title, meta)

            # Rewrite the SAME hh resume the apply will use, to the tailored version.
            await push_resume(
                credential=source, title=title, meta=meta, resume_hash=target_hash
            )

            letter = await generate_cover_letter(
                resume_content=tailored_text,
                vacancy_title=vacancy_title,
                vacancy_text=vacancy_text,
                provider=llm.provider,
                api_key=llm.api_key,
                base_url=llm.base_url,
                model=llm.model,
                account_id=llm.account_id,
                session_token=llm.session_token,
            )
            return letter.text
        except Exception:  # Mode 3 must degrade gracefully, never abort the run
            logger.exception("tailored-resume prepare failed for owner %s", owner_id)
            return None

    @staticmethod
    async def _tailor(owner_id, llm, base_resume, vacancy_title, vacancy_text):
        async with track_ai_usage(
            user_id=owner_id,
            task=TASK_RESUME_TAILOR,
            provider=llm.provider,
            model=llm.model or llm.provider,
            input_chars=len(base_resume) + len(vacancy_text),
            used_platform_key=llm.is_platform,
        ) as usage:
            result = await tailor_resume(
                base_resume=base_resume,
                vacancy_title=vacancy_title,
                vacancy_text=vacancy_text,
                provider=llm.provider,
                api_key=llm.api_key,
                base_url=llm.base_url,
                model=llm.model,
                account_id=llm.account_id,
                session_token=llm.session_token,
            )
            usage["output_chars"] = len(str(result.fields))
            usage["model"] = result.model
        return result
