# interview — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.
AI-powered interview preparation trainer; uses the user's configured LLM credential.

## Endpoints

### `POST /interview/sessions`
Start a new interview session. AI generates a set of questions based on vacancy + resume.

**Request body** (TBD by BE-1):
```json
{
  "vacancy_id": "uuid (optional)",
  "application_id": "uuid (optional)",
  "role": "string (if no vacancy_id)",
  "stack": ["string"],
  "mode": "list | dialog"
}
```
At least one of `vacancy_id`, `application_id`, or `role+stack` must be provided.

**Response data** (TBD by BE-1): `{ id, status, questions: [{ id, kind, question, order }] }`.

---

### `GET /interview/sessions`
List all interview sessions for the current user.

**Response data** (TBD by BE-1): `[{ id, role, stack, mode, status, created_at }]`.

---

### `GET /interview/sessions/{id}`
Full session detail: questions and answers with feedback.

**Response data** (TBD by BE-1):
```json
{
  "id", "role", "stack", "mode", "status",
  "qa": [{ "id", "order", "kind", "question", "answer", "feedback", "parent_id" }]
}
```

---

### `POST /interview/sessions/{id}/answer`
Submit an answer to a question; receive AI feedback (streaming SSE).
May include a follow-up question in the response.

**Request body** (TBD by BE-1): `{ question_id: uuid, answer: string }`.

**Response:** SSE stream — `{ delta: string }` chunks, then `{ done: true, feedback: { what_good, improve, reference }, followup?: { question } }`.

---

### `GET /interview/sessions/{id}/summary`
Final session summary: strengths, weaknesses, topics to study, skill-gap links.

**Response data** (TBD by BE-1): `{ strengths: [], weaknesses: [], study_topics: [], skill_gap: [] }`.
