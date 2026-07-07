# Tasks

| ID | Owner | Status | Task | Write Scope |
|---|---|---|---|---|
| A1 | coordinator | completed | Define contract, split work, integrate results | `.agents/orchestration/*`, final integration |
| B1 | backend-worker Curie | completed | Implement backend autopilot settings/run API and tests | `backend/src/modules/autopilot/**`, router aggregation, alembic if needed, backend tests, `frontend/API_CONTRACT.md` autopilot section |
| F1 | frontend-worker Lorentz | completed | Wire Autopilot page to backend API without design changes | `frontend/src/lib/api/autopilot.ts`, `frontend/src/lib/hooks/useAutopilot.ts`, `frontend/src/pages/AutopilotPage.tsx` |
| V1 | coordinator | completed | Run verification, review diffs, update progress/evidence | repo verification commands |
| A2 | coordinator + explorers | completed | Audit AI credentials, JSON subscription fit, source catalog, and remaining mocks | read-only: backend/src, frontend/src, docs/api, frontend/API_CONTRACT.md |
| A3 | coordinator | pending | Implement agreed credential/source fixes after user confirmation | TBD after agreement |
| AN-BE | backend-worker | completed | Add source column to Application + timeseries + by-platform analytics endpoints + tests | migration 0013, analytics domain/repo/service/routes, apply_service |
| AN-FE | frontend-worker | completed | Wire AnalyticsPage to new endpoints, remove all 3 MOCK-MOCK blocks | analytics.ts, useAnalytics.ts, AnalyticsPage.tsx |

## Notes

- Backend and frontend workers must not edit each other's assigned files.
- If backend contract changes, frontend worker should follow the contract described in its assignment and coordinator will reconcile.
