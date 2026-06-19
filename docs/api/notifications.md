# notifications — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.

## WebSocket

### `WS /api/v1/ws/`
Real-time event stream for the current user. Connect with access token in header or cookie.

**Event types pushed by server:**
- `moderation.new` — new registration pending (superadmin only).
- `moderation.decided` — moderation result for the current user.
- `application.status_changed` — funnel status update.
- `ai.task_done` — background AI/search task completed.
- `system.alert` — platform-wide alert.

Each event payload: `{ type, data: { ... } }`.

## REST Endpoints

### `GET /notifications`
Paginated in-app notification feed.

**Query params:** `page`, `page_size`, `unread_only` (bool).

**Response data** (TBD by BE-2): `{ items: [{ id, type, title, body, is_read, link, created_at }], total, unread_count }`.

---

### `POST /notifications/{id}/read`
Mark a notification as read.

**Response data** (TBD by BE-2): `{ ok: true }`.
