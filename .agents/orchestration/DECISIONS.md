# Decisions

## D1: Use a new `autopilot` backend module

Reason: `CONVENTIONS.md` expects domain modules to own their routes/schemas/service/repository/models/tests. Autopilot has distinct settings/run behavior and should not be folded into `applications` routes as a large mixed responsibility.

## D2: Keep run synchronous for the first real slice

Reason: Existing `POST /search` and `POST /applications/apply` are synchronous. A synchronous `POST /autopilot/run` gives the frontend a real backend path without introducing half-finished Celery task state. Celery scheduling can follow later.

## D3: Reuse existing services

Reason: Search/scoring and apply/consent/source-send already exist. Autopilot should orchestrate them rather than duplicating connector or application logic.

## D4: Treat JSON subscription credentials as encrypted credential payloads

Reason: Project rules forbid storing platform/AI secrets in ENV or plaintext.
Nested JSON credentials should stay inside `credential.encrypted_payload`; only
non-secret display/config fields belong in `meta`.

## D5: Source visibility is connector-registry driven for now

Reason: There is no source catalog table. A platform appears in `/sources` only
when a `SourceConnector` is registered. Adding visible sources without adapters
would violate the project rule that external APIs go through adapters.
