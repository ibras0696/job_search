# Status

## 2026-06-22

- Analysis found that `AutopilotPage` uses real `GET /sources`, `GET /resumes`, `POST /search`, `GET /applications`, and `GET /applications/funnel`, but stores settings/toggle/follow-up in localStorage and has no server-run endpoint.
- Live backend contract has no `/autopilot` or `/applications/auto` endpoint.
- Work started to add a minimal real backend-backed autopilot slice.

## Current Focus

- Completed backend API and frontend wiring without design changes.

## Result

- Added persisted autopilot settings and run API.
- Wired Autopilot page to backend settings/run endpoints.
- Preserved existing layout and styles.

## 2026-06-22 Follow-Up Audit

- Completed read-only audit of AI credentials, JSON subscription support, vacancy sources, and frontend mocks.
- Current backend source catalog is registry-only and contains only `hh`, so `/sources` returns one platform.
- Credentials CRUD is real and encrypted, but credential tests and LLM calls are still mostly adapter stubs.
- Frontend AI/source screens are partly real, with contract mismatches around `gemini`, source OAuth, and source payload fields.
- No implementation started yet for JSON subscription credentials or additional source connectors; this needs agreement on the target contract first.

## 2026-06-23 Continuation

- Confirmed the current branch already contains real OpenAI-compatible and Anthropic adapters, Timeweb agent/gateway meta normalization, OpenAI JSON import, platform-wide AI providers, and AI usage analytics.
- Wired frontend settings to user OpenAI JSON import and real post-create credential testing.
- Wired superadmin analytics AI tab to real platform AI provider CRUD/test and AI usage analytics.
- Propagated credential model overrides through chat/interview call-sites when a provider requires an explicit model.
