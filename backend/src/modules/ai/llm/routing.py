"""Task → model-class routing config (TZ §24.3).

Data, not hardcoded per call site: each AI task maps to a *model class*
(strong / medium / cheap), so heavy work runs on a strong model and bulk work on
a cheap one. The concrete model id is resolved per provider from the class, and a
user may override it (TZ §24.3). Adding a task = one entry here (OCP).
"""

from __future__ import annotations

import enum


class ModelClass(enum.StrEnum):
    """Cost/capability tier a task is routed to (TZ §24.3)."""

    STRONG = "strong"  # deep analysis (Opus / gpt-4o)
    MEDIUM = "medium"  # matching, vacancy analysis, reports
    CHEAP = "cheap"  # bulk scoring (Haiku)


class AiTask(enum.StrEnum):
    """The AI use-cases routed by model class (TZ §24.3)."""

    COVER_LETTER = "cover_letter"
    RESUME_ANALYZE = "resume_analyze"
    RESUME_STRUCTURE = "resume_structure"
    RESUME_TAILOR = "resume_tailor"
    VACANCY_ANALYZE = "vacancy_analyze"
    VACANCY_SCREENING = "vacancy_screening"
    MATCH = "match"
    SCORE_BATCH = "score_batch"
    FUNNEL_INSIGHTS = "funnel_insights"
    INTERVIEW_PREP = "interview_prep"
    CHAT_ASSISTANT = "chat_assistant"


# Default model class per task (TZ §24.3 table). User overrides applied upstream.
TASK_MODEL_CLASS: dict[AiTask, ModelClass] = {
    AiTask.COVER_LETTER: ModelClass.STRONG,
    AiTask.RESUME_ANALYZE: ModelClass.STRONG,
    AiTask.RESUME_STRUCTURE: ModelClass.STRONG,
    # Rewriting the resume tailored to one vacancy is high-stakes prose - strong.
    AiTask.RESUME_TAILOR: ModelClass.STRONG,
    AiTask.VACANCY_ANALYZE: ModelClass.MEDIUM,
    # Batch judgement over ~10 short vacancy briefs vs. the resume - reasoning
    # matters (understand role/seniority/domain) but not a top-tier model.
    AiTask.VACANCY_SCREENING: ModelClass.MEDIUM,
    AiTask.MATCH: ModelClass.MEDIUM,
    AiTask.SCORE_BATCH: ModelClass.CHEAP,
    AiTask.FUNNEL_INSIGHTS: ModelClass.MEDIUM,
    AiTask.INTERVIEW_PREP: ModelClass.STRONG,
    AiTask.CHAT_ASSISTANT: ModelClass.MEDIUM,
}

# Per-provider default model id for each class. New provider = one row (OCP).
# Concrete ids are configurable; a user-supplied model on the Credential wins.
PROVIDER_MODEL_BY_CLASS: dict[str, dict[ModelClass, str]] = {
    "anthropic": {
        ModelClass.STRONG: "claude-opus-4-8",
        ModelClass.MEDIUM: "claude-sonnet-4-5",
        ModelClass.CHEAP: "claude-haiku-4-5",
    },
    "openai": {
        ModelClass.STRONG: "gpt-4o",
        ModelClass.MEDIUM: "gpt-4o-mini",
        ModelClass.CHEAP: "gpt-4o-mini",
    },
    "openai_codex": {
        ModelClass.STRONG: "gpt-5.1-codex",
        ModelClass.MEDIUM: "gpt-5.1-codex",
        ModelClass.CHEAP: "gpt-5.1-codex",
    },
    "deepseek": {
        ModelClass.STRONG: "deepseek-reasoner",
        ModelClass.MEDIUM: "deepseek-chat",
        ModelClass.CHEAP: "deepseek-chat",
    },
    # Timeweb ignores the model field (the agent's own model is always used), so
    # these ids are placeholders just to satisfy resolution. `custom` is omitted
    # on purpose: a local/self-hosted server must supply its model on the cred.
    "timeweb": {
        ModelClass.STRONG: "timeweb-agent",
        ModelClass.MEDIUM: "timeweb-agent",
        ModelClass.CHEAP: "timeweb-agent",
    },
}


def model_class_for(task: AiTask) -> ModelClass:
    """Return the default model class for an AI task."""
    return TASK_MODEL_CLASS[task]


def resolve_model(provider: str, task: AiTask, *, override: str | None = None) -> str:
    """Resolve the concrete model id for a (provider, task), honouring overrides.

    A user-supplied model id always wins (TZ §24.3). Otherwise we map the task to
    its model class, then to the provider's default model for that class.
    """
    if override:
        return override
    cls = model_class_for(task)
    provider_map = PROVIDER_MODEL_BY_CLASS.get(provider)
    if provider_map is None or cls not in provider_map:
        from src.common.exceptions import BadRequestError

        raise BadRequestError(
            f"No default model for provider {provider!r} class {cls.value!r}; "
            "supply a model on the credential.",
            code="model_unresolved",
        )
    return provider_map[cls]
