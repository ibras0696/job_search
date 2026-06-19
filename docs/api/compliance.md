# compliance — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user (or superadmin).

## Endpoints

### `GET /compliance/policy`
Return the current privacy policy version and text.

**Response data** (TBD by BE-2): `{ version: string, effective_date: string, text_url: string }`.

---

### `POST /compliance/consent`
Record the user's explicit consent to a policy version.

**Request body** (TBD by BE-2): `{ type: "pdn_processing | privacy_policy", policy_version: string }`.

**Response data** (TBD by BE-2): `{ granted_at: string }`.

---

### `POST /compliance/export`
Export all personal data for the current user (152-FZ right to data portability).
Triggers async job; user is notified via in-app notification when ready.

**Response data** (TBD by BE-2): `{ task_id: string }`.

---

### `POST /compliance/erase`
Anonymize / delete personal data for the current user (152-FZ right to erasure).
Writes to audit log. Irreversible.

**Request body** (TBD by BE-2): `{ confirm: true }`.

**Response data** (TBD by BE-2): `{ erased_at: string }`.
