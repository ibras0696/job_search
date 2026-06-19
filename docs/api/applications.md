# applications — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.

## Endpoints

### `POST /applications`
Submit a manual application for a vacancy.

**Request body** (TBD by BE-2): `{ vacancy_id: uuid, resume_id: uuid, cover_letter?: string }`.

**Response data** (TBD by BE-2): `{ id, status, sent_at }`.

---

### `POST /applications/auto`
Start an auto-apply Celery task with filters and per-day limits.

**Request body** (TBD by BE-2):
```json
{
  "filter": { "role": "string", "stack": [], "salary_from": 0, "remote": true },
  "limit_per_day": 10,
  "cover_tone": "formal | friendly"
}
```

**Response data** (TBD by BE-2): `{ task_id: string }`.

---

### `GET /applications`
Paginated list of all applications with current funnel status.

**Query params:** `page`, `page_size`, `status` (filter), `source`.

**Response data** (TBD by BE-2): `{ items: [...], total, page, page_size }`.

---

### `GET /applications/{id}`
Full application detail: cover letter, funnel events, message thread.

**Response data** (TBD by BE-2): `{ id, vacancy, status, cover_letter, events: [], messages: [], sent_at }`.

---

### `GET /applications/followup-settings`
Return the current user's follow-up automation settings.

**Response data** (TBD by BE-2): `{ enabled, delay_days, max_followups, mode, tone }`.

---

### `PATCH /applications/followup-settings`
Update follow-up automation settings.

**Request body** (TBD by BE-2): partial settings object.

**Response data** (TBD by BE-2): updated settings.

---

### `POST /applications/{id}/followup`
Manually trigger a follow-up for an application (generates draft or sends immediately).

**Response data** (TBD by BE-2): `{ attempt_id, status, message_draft?: string }`.

---

### `POST /applications/{id}/followup/{attempt}/confirm`
Confirm and send a drafted follow-up (used in `suggest` mode).

**Response data** (TBD by BE-2): `{ sent_at, status }`.
