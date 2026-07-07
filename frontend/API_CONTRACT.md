# API_CONTRACT.md — ground truth (captured from the LIVE backend OpenAPI)

This is the **authoritative** request/response contract, captured from the running
backend (`GET /api/openapi.json`). The prior frontend wave was written against an
imagined `docs/api/*.md` spec that DIVERGED from what the backend actually ships
(wrong URLs like `/analytics/me/overview`, wrong field names, camelCase). When
wiring a page, trust THIS file, not the old `lib/api/*.ts` types.

## Universal rules
- Every response is the envelope `{ ok, data, error, meta }`. **All payload fields are snake_case.**
- axios `client` (`@/lib/api/core/client`) has `baseURL: '/api/v1'` and `withCredentials`. So call `client.get('/resumes')`, NOT `/api/v1/resumes`.
- A hook's `queryFn` does `.then((r) => r.data)`, so the hook's `data` IS the envelope. The real payload is at `hookResult.data?.data`. **`tsc` will NOT catch a wrong `.data` depth — `npm run build` WILL. Always run `npm run build`.**
- Empty DB is expected: most list endpoints return `data: []`. Render real EMPTY STATES, do not fall back to mock arrays.
- Keep a `MOCK-MOCK` block ONLY where NO endpoint exists (see "No endpoint" list). Mark it and add a one-line reason.

## Endpoints (METHOD path → REQ / RES.data shape)

### auth / users
- `GET /auth/me` → `{ id, email, role:'seeker'|'superadmin', status:'pending'|'active'|'blocked', display_name }`
- `GET /users/me` → same as /auth/me
- `PATCH /users/me` REQ `{ display_name }` → user
- `GET /users/me/status` → `{ status }`

### analytics
- `GET /analytics/overview` → `{ total_applications, responses, response_rate, active_searches }`
- `GET /analytics/funnel` → `{ total, stages:[{ stage, count, conversion_rate }], sent_to_replied, replied_to_invited }`

### applications
- `GET /applications` → `[{ id, resume_id, vacancy_ref, cover_letter, stage, external_ref }]` (stage enum: draft|sent|viewed|replied|invited|rejected|failed)
- `POST /applications` REQ `{ resume_id, vacancy_ref, cover_letter? }` → application
- `GET /applications/{app_id}` → application
- `POST /applications/{app_id}/transition` REQ `{ target: <stage> }` → application
- `POST /applications/apply` REQ `{ resume_id, source, vacancy_id, vacancy_title, vacancy_text, cover_letter?, auto_apply }` → application
- `GET /applications/funnel` → `{ counts: { draft, sent, viewed, replied, invited, rejected, failed }, total }`

### autopilot
- `GET /autopilot/settings` → `{ enabled, resume_id, role, salary_from, stack, remote_only, daily_limit, cover_tone:'business'|'friendly'|'brief', sources, followup_enabled, followup_days, followup_max_attempts, followup_mode:'suggest'|'auto' }`
- `PATCH /autopilot/settings` REQ partial same fields → settings
- `POST /autopilot/run` REQ `{ mode:'preview'|'draft'|'send', limit? }` → `{ mode, resume_id, daily_limit, sent_today, candidates:[{ source, external_id, title, company, url, score, reasons }], applications:[{ source, external_id, vacancy_ref, action, application_id, stage }], skipped:[{ source, external_id, vacancy_ref, reason }] }`

### resumes
- `GET /resumes` → `[{ id, title, source_kind:'upload'|'text', file_ref, raw_text, meta, is_default }]`
- `POST /resumes` REQ `{ title, source_kind, file_ref?, raw_text?, meta, is_default }` → resume
- `GET /resumes/{id}` → resume
- `PATCH /resumes/{id}` REQ `{ title?, raw_text?, file_ref?, meta?, is_default? }` → resume
- `DELETE /resumes/{id}` → `{}`
- `POST /resumes/{id}/analyze` → `{ id, model, fields }` (AI; needs an llm credential)

### credentials  (source platform keys AND llm keys — filter by `kind`)
- `GET /credentials` → `[{ id, kind:'source'|'llm', provider, masked, is_valid, meta }]`
- `POST /credentials` REQ `{ kind, provider, payload:{...secret...}, meta }` → credential (secret never returned; `masked` is `••••last4`)
- `POST /credentials/import-openai` REQ `{ raw }` → OpenAI llm credential parsed from JSON (`api_key`/`key`/`token`, optional `base_url`, `model`, `organization`)
- `PATCH /credentials/{id}` REQ `{ payload?, meta? }` → credential
- `DELETE /credentials/{id}` → `{}`
- `POST /credentials/{id}/test` → `{ id, is_valid, detail }`

### sources  (catalog of job platforms — static, no auth needed)
- `GET /sources` → `[{ name, capabilities:{ can_read, can_apply, requires_oauth, rate_limit_per_min }, onboarding:{ auth_type, setup_url, docs_url, required_fields:[], instructions } }]`
- `POST /sources/search` REQ `{ source, role?, stack:[], salary_from?, location?, is_remote? }` → `[{ source, external_id, title, company, url }]` (raw listing, no scoring)

### search  (AI-scored search against a resume)
- `POST /search` REQ `{ resume_id, source, role?, stack:[], salary_from?, location?, is_remote?, limit }` → `{ resume_id, source, total, items:[{ source, external_id, title, company, url, score, reasons:[] }] }`

### ai
- `GET /ai/providers` → `[{ provider, models:{} }]`
- `POST /ai/cover-letter` REQ `{ resume_id?, resume_text?, vacancy_title, vacancy_text }` → `{ text, model }`
- `POST /ai/analyze-resume` REQ `{ resume_id }` → `{ id, model, fields }`

### chat
- `GET /chat/conversations` → `[{ id, title, message_count }]`
- `POST /chat/conversations` REQ `{ title }` → `{ id, title, messages:[{ id, role, content }] }`
- `GET /chat/conversations/{id}` → `{ id, title, messages:[{ id, role, content }] }`
- `DELETE /chat/conversations/{id}` → `{}`
- `POST /chat/conversations/{id}/messages` REQ `{ content }` → `{ id, role, content }` (assistant reply)

### interview
- `GET /interview/sessions` → `[{ id, resume_id, vacancy_title, model, question_count }]`
- `POST /interview/prep` REQ `{ resume_id, vacancy_title, vacancy_text }` → `{ id, resume_id, vacancy_title, vacancy_text, model, questions:[] }`
- `GET /interview/sessions/{id}` → session with `questions:[]`
- `POST /interview/sessions/{id}/feedback` REQ `{ question, answer }` → `{ id, model, feedback }`

### notifications
- `GET /notifications` → `[{ id, type, title, body, payload, is_read, created_at }]` (type enum: moderation.new|moderation.decided|application.status_changed|ai.task_done|system.alert)
- `GET /notifications/unread-count` → `{ count }`
- `POST /notifications/{id}/read` → notification
- `POST /notifications/read-all` → `{ count }`

### compliance
- `GET /compliance/consents` → `[{ consent_type:'personal_data'|'marketing'|'auto_apply', granted, version, active, granted_at, revoked_at }]`
- `POST /compliance/consents` REQ `{ consent_type, version, granted }` → consent
- `POST /compliance/consents/{consent_type}/revoke` → consent
- `GET /compliance/audit` → `[{ id, action, entity_type, entity_id, meta, created_at }]`

### superadmin  (requires role=superadmin; the seeded test account IS superadmin)
- `GET /superadmin/overview` → `{ total_users, pending_users, active_users, blocked_users, total_applications }`
- `GET /superadmin/users` → `{ items:[{ id, email, role, status, display_name, last_login_at, created_at }], total, limit, offset }`
- `POST /superadmin/users/{id}/approve` → user
- `POST /superadmin/users/{id}/block` REQ `{ reason? }` → user
- `POST /superadmin/users/{id}/unblock` → user
- `GET /superadmin/ai-providers` → `[{ id, provider, label, masked, is_valid, enabled, is_default, meta }]`
- `POST /superadmin/ai-providers` REQ `{ provider, label, payload:{ api_key }, meta?, enabled?, is_default? }` → platform AI provider
- `POST /superadmin/ai-providers/import-openai` REQ `{ raw, label?, enabled?, is_default? }` → platform OpenAI provider parsed from JSON
- `PATCH /superadmin/ai-providers/{id}` REQ `{ label?, payload?, meta?, enabled?, is_default? }` → platform AI provider
- `DELETE /superadmin/ai-providers/{id}` → `{}`
- `POST /superadmin/ai-providers/{id}/test` → `{ id, is_valid, detail }`
- `GET /superadmin/ai-analytics/overview` → `{ total_calls, ok_calls, failed_calls, input_chars, output_chars, tokens_in, tokens_out, platform_key_calls, by_task, by_provider }`
- `GET /superadmin/ai-analytics/by-user` → `[{ user_id, email, calls, input_chars, output_chars, tokens_in, tokens_out, last_used_at }]`
- `GET /superadmin/ai-analytics/events` → `[{ id, user_id, email, task, provider, model, input_chars, output_chars, tokens_in, tokens_out, latency_ms, ok, error_code, used_platform_key, created_at }]`

## No endpoint exists (keep as documented MOCK-MOCK)
- Analytics time-series (line chart) and per-platform breakdown — no `/analytics/timeseries` or `/by-platform`. Keep mock, marked.
- Admin: arbitrary "tables" browser, "security" log — no generic endpoint. Keep mock except where `/superadmin/*` covers it.
