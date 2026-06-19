# search — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.

## Endpoints

### `POST /search`
Trigger a vacancy search across the specified sources. Runs async (Celery); deduplication applied.

**Request body** (TBD by BE-1):
```json
{
  "query": {
    "role": "string",
    "stack": ["string"],
    "salary_from": 0,
    "location": "string",
    "remote": true
  },
  "source_ids": ["hh", "superjob"]
}
```

**Response data** (TBD by BE-1): `{ task_id: string }`.

---

### `GET /search/results`
Paginated list of vacancies from previous searches, sortable by AI match score.

**Query params:** `page`, `page_size`, `sort_by` (`score|date`), `source`, `remote` (bool), `salary_from`.

**Response data** (TBD by BE-1):
```json
{
  "items": [{ "id", "title", "company", "salary_from", "salary_to", "currency",
              "source", "is_remote", "url", "match_score", "created_at" }],
  "total": 0,
  "page": 1,
  "page_size": 20
}
```

---

### `GET /vacancies/{id}`
Full vacancy card, including AI analysis if available.

**Response data** (TBD by BE-1): `{ id, title, company, stack, salary_from, salary_to, currency, location, is_remote, url, analysis, raw }`.
