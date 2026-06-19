# credentials — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.

Secret values are **never returned** — only a masked suffix (`••••last4`) + validity flag.

## Endpoints

### `GET /credentials`
List all credentials for the current user (no secret payload, only mask + meta).

**Response data** (TBD by BE-1): `[{ id, kind, provider, last4, is_valid, meta, created_at }]`.

---

### `POST /credentials`
Create a new credential (encrypted AES-256-GCM at rest).

**Request body** (TBD by BE-1):
```json
{
  "kind": "source | llm",
  "provider": "hh | superjob | openai | anthropic | deepseek | timeweb | custom",
  "payload": { "api_key": "...", "base_url": "...", "model": "..." }
}
```

**Response data** (TBD by BE-1): created credential (masked).

---

### `PATCH /credentials/{id}`
Update an existing credential's payload.

**Request body** (TBD by BE-1): partial payload fields.

**Response data** (TBD by BE-1): updated credential (masked).

---

### `DELETE /credentials/{id}`
Delete a credential.

**Response data** (TBD by BE-1): `{ ok: true }`.

---

### `POST /credentials/{id}/test`
Validate a credential by making a test call to the provider/platform.

**Response data** (TBD by BE-1): `{ is_valid: bool, error?: string }`.

---

### `GET /credentials/oauth/{provider}/start`
Begin OAuth2 flow for a platform (e.g. `hh`). Returns redirect URL.

**Response data** (TBD by BE-1): `{ auth_url: string }`.

---

### `GET /credentials/oauth/{provider}/callback`
OAuth callback — saves encrypted access + refresh tokens. Redirects to frontend after save.
