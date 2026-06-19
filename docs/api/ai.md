# ai — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.
Uses the user's configured LLM credential (from `credentials` module).

## Endpoints

### `POST /ai/resume/analyze`
Run deep AI analysis of a resume (strengths, weaknesses, skill gaps).

**Request body** (TBD by BE-1): `{ resume_id: uuid }`.

**Response data** (TBD by BE-1): `{ strengths: string[], weaknesses: string[], recommendations: string[], raw: string }`.

---

### `POST /ai/vacancy/analyze`
Analyze a vacancy (requirements, red flags, culture signals).

**Request body** (TBD by BE-1): `{ vacancy_id: uuid }`.

**Response data** (TBD by BE-1): `{ requirements: string[], red_flags: string[], summary: string, raw: string }`.

---

### `POST /ai/match`
Score resume ↔ vacancy match with explanation.

**Request body** (TBD by BE-1): `{ resume_id: uuid, vacancy_id: uuid }`.

**Response data** (TBD by BE-1): `{ score: 0..100, explanation: { pros: string[], cons: string[] }, model_used: string }`.

---

### `POST /ai/cover-letter`
Generate a personalized cover letter.

**Request body** (TBD by BE-1): `{ resume_id: uuid, vacancy_id: uuid, tone?: string }`.

**Response data** (TBD by BE-1): `{ text: string, model_used: string }`.

---

### `POST /ai/score-batch`
Bulk match-score a resume against multiple vacancies (async Celery task).

**Request body** (TBD by BE-1): `{ resume_id: uuid, vacancy_ids: uuid[] }`.

**Response data** (TBD by BE-1): `{ task_id: string }` — poll or wait for WS `ai.task_done` event.
