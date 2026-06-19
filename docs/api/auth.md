# auth — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`.

## Endpoints

### `POST /auth/register`
Register a new user (status starts as `pending`, awaiting moderation).

**Request body** (TBD by BE-1):
```json
{
  "email": "string",
  "password": "string",
  "consent_version": "string"
}
```

**Response data** (TBD by BE-1): created user summary.

---

### `POST /auth/login`
Authenticate and receive access + refresh tokens.

**Request body** (TBD by BE-1):
```json
{
  "email": "string",
  "password": "string",
  "remember": false
}
```

`remember=true` → long-lived refresh (30d persistent cookie); `remember=false` → 1d session cookie.

**Response data** (TBD by BE-1): `{ access_token, token_type }`. Refresh token in HTTP-only cookie.

**Errors:** `pending`/`blocked` → `403` with machine-readable code.

---

### `POST /auth/refresh`
Exchange refresh token for a new access token.

**Request:** no body; refresh token read from HTTP-only cookie or `Authorization: Bearer`.

**Response data** (TBD by BE-1): `{ access_token, token_type }`.

---

### `POST /auth/logout`
Invalidate refresh token and clear auth cookie.

**Response data** (TBD by BE-1): `{ ok: true }`.

---

### `GET /auth/me`
Return the current authenticated user.

**Response data** (TBD by BE-1): `{ id, email, role, status, display_name, last_login_at }`.
