# superadmin — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`.  
All endpoints require `require_roles("superadmin")`.

## Moderation

### `GET /superadmin/moderation`
Paginated queue of pending moderation requests.

**Query params:** `page`, `page_size`, `status` (`pending | approved | rejected | blacklisted`).

**Response data** (TBD by BE-2): `{ items: [{ id, user_id, email, created_at, status }], total }`.

---

### `POST /superadmin/moderation/{id}/approve`
Approve a registration request → sets user status to `active`.

**Request body** (TBD by BE-2): `{ reason?: string }`.

**Response data** (TBD by BE-2): `{ ok: true }`.

---

### `POST /superadmin/moderation/{id}/reject`
Reject a registration request.

**Request body** (TBD by BE-2): `{ reason: string }`.

**Response data** (TBD by BE-2): `{ ok: true }`.

---

### `POST /superadmin/moderation/{id}/blacklist`
Blacklist a user.

**Request body** (TBD by BE-2): `{ reason: string }`.

**Response data** (TBD by BE-2): `{ ok: true }`.

## User management

### `GET /superadmin/users`
Paginated user table with filters and sort.

**Query params:** `page`, `page_size`, `status`, `search` (email/name), `sort_by`.

**Response data** (TBD by BE-2): `{ items: [...], total }`.

---

### `GET /superadmin/users/{id}`
Full user card: status, activity, applications count.

**Response data** (TBD by BE-2): TBD.

---

### `POST /superadmin/users/{id}/block`
Block a user (set status to `blocked`).

**Request body** (TBD by BE-2): `{ reason: string }`.

**Response data** (TBD by BE-2): `{ ok: true }`.

---

### `POST /superadmin/users/{id}/unblock`
Restore a blocked user to `active`.

**Response data** (TBD by BE-2): `{ ok: true }`.

## Audit log

### `GET /superadmin/audit`
Paginated audit log.

**Query params:** `page`, `page_size`, `actor_id`, `action`, `target_type`, `from`, `to`.

**Response data** (TBD by BE-2): `{ items: [{ id, actor_id, action, target_type, target_id, ip, created_at }], total }`.

## Data tables (read-only)

### `GET /superadmin/tables/{entity}`
Generic table view for `users | applications | vacancies | credentials | audit_log`.

**Query params:** `page`, `page_size`, `search`, `sort_by`, `sort_dir`.

**Response data** (TBD by BE-2): `{ items: [...], total, columns: [] }`.
