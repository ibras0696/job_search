# Autopilot Backend Wiring Spec

## Brief

Translate the existing Autopilot page from local/mock behavior to real backend-backed auto-search/auto-apply behavior without changing the visual design.

## Scope

- Persist autopilot settings on the backend.
- Add a real run endpoint that searches candidates with existing `SearchService` semantics and creates drafts or sends applications through the existing apply pipeline.
- Wire `AutopilotPage` to the real endpoints.
- Keep existing UI layout and styling intact.
- Follow `CONVENTIONS.md`: layered backend, `ApiResponse[T]`, typed errors, UoW, no business logic in routes, no SQL outside repositories, no frontend `any`.

## Non-Goals

- No visual redesign.
- No new source connector beyond the existing registry.
- No full Celery scheduling unless required for the minimal working slice.
- No changes to unrelated MOCK-MOCK areas.

## Acceptance Criteria

- Autopilot settings survive across sessions through backend persistence, not only localStorage.
- Toggling/saving settings calls backend.
- Running autopilot calls backend and returns real candidates plus draft/sent application results.
- Backend respects `can_apply`, daily limits, selected sources, consent rules, and duplicate prevention.
- Frontend no longer presents the Autopilot page as mock-only.
- Backend tests cover settings and run behavior.
- Frontend build passes.

## Follow-Up Brief: AI Credentials And Vacancy Sources Audit

Audit the current frontend/backend behavior around mocks, AI credentials, JSON
subscription credentials, and vacancy source visibility before implementation.

Findings must separate:

- real persisted behavior from `MOCK-MOCK` UI blocks and adapter stubs;
- frontend/backend contract mismatches;
- source catalog reasons for showing only one platform;
- safe implementation path for JSON credentials without leaking secrets.
