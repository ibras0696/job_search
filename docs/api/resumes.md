# resumes — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.
Canonical data is structured JSON in DB; files (PDFs) live in MinIO.

## Endpoints

### `POST /resumes`
Upload a resume file (PDF/DOCX). Creates a Resume record; parse is triggered separately.

**Request:** multipart/form-data with file.

**Response data** (TBD by BE-2): `{ id, title, version, created_at }`.

---

### `GET /resumes`
List all resumes for the current user.

**Response data** (TBD by BE-2): `[{ id, title, version, is_active, ats_score, template, created_at }]`.

---

### `GET /resumes/{id}`
Full resume detail including parsed structure.

**Response data** (TBD by BE-2): `{ id, title, version, parsed, ats_score, ats_issues, template, theme, is_active }`.

---

### `PATCH /resumes/{id}`
Update resume fields (title, parsed structure, is_active, etc.).

**Request body** (TBD by BE-2): partial resume fields.

**Response data** (TBD by BE-2): updated resume object.

---

### `DELETE /resumes/{id}`
Soft-delete a resume.

**Response data** (TBD by BE-2): `{ ok: true }`.

---

### `POST /resumes/{id}/parse`
Extract structured data from the uploaded file (PDF/DOCX → JSON).

**Response data** (TBD by BE-2): `{ parsed: { contacts, skills, experience, positions, education } }`.

---

### `GET /resumes/templates`
Return available resume templates and themes (gallery).

**Response data** (TBD by BE-2): `[{ id, name, preview_url, themes: [] }]`.

---

### `PATCH /resumes/{id}/template`
Set the active template and/or theme for a resume.

**Request body** (TBD by BE-2): `{ template: string, theme?: object }`.

**Response data** (TBD by BE-2): updated resume summary.

---

### `GET /resumes/{id}/page`
Render data for the profile/sharing page (human-facing, pretty template).

**Response data** (TBD by BE-2): structured resume data formatted for the profile view.

---

### `POST /resumes/{id}/export-pdf`
Export resume as PDF in the chosen mode; stores in MinIO and returns a download URL.

**Request body** (TBD by BE-2): `{ mode: "pretty" | "ats" }`.

**Response data** (TBD by BE-2): `{ url: string, expires_at: string }`.

---

### `POST /resumes/{id}/ats-check`
Run ATS compatibility scoring and return recommendations.

**Response data** (TBD by BE-2): `{ ats_score: 0..100, issues: [{ field, severity, recommendation }] }`.
