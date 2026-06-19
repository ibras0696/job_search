# chat — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.
AI chat assistant with tool-calling; uses the user's configured LLM credential.
Streaming responses via SSE.

## Endpoints

### `POST /chat/sessions`
Create a new chat session with context (selected sources + active resume).

**Request body** (TBD by BE-1):
```json
{
  "source_ids": ["hh"],
  "resume_id": "uuid"
}
```

**Response data** (TBD by BE-1): `{ id, title, context, created_at }`.

---

### `GET /chat/sessions`
List all chat sessions for the current user.

**Response data** (TBD by BE-1): `[{ id, title, created_at, last_message_at }]`.

---

### `GET /chat/sessions/{id}`
Full session detail including message history.

**Response data** (TBD by BE-1): `{ id, title, context, messages: [{ role, content, tool_calls, tool_result, created_at }] }`.

---

### `DELETE /chat/sessions/{id}`
Delete a chat session and its messages.

**Response data** (TBD by BE-1): `{ ok: true }`.

---

### `POST /chat/sessions/{id}/messages`
Send a user message; receive streaming assistant response (SSE).

**Request body** (TBD by BE-1): `{ content: string }`.

**Response:** SSE stream — each event is a chunk `{ delta: string }` or `{ tool_call: ... }` or `{ done: true }`.

**Available assistant tools (tool-calling):**
- `search_vacancies(source_ids, query)` — search connected sources.
- `get_resume()` — active resume structure.
- `match(vacancy_id)` — match score.
- `analyze_vacancy(vacancy_id)` — vacancy analysis.
- `generate_cover(vacancy_id)` — draft cover letter.
- `create_application(vacancy_id)` — create application (requires explicit user confirmation in UI before calling).
