# users — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires authenticated `active` user.

## Endpoints

### `GET /users/me`
Return the current user's full profile.

**Response data** (TBD by BE-1): `{ id, email, role, status, display_name, last_login_at, created_at }`.

---

### `PATCH /users/me`
Update the current user's profile fields.

**Request body** (TBD by BE-1): partial user fields (e.g. `display_name`).

**Response data** (TBD by BE-1): updated user object.

---

### `GET /users/me/status`
Return only the user's current status and role (lightweight polling endpoint).

**Response data** (TBD by BE-1): `{ status, role }`.
