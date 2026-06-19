# docs/api/ — FE ↔ BE API contract

This directory is the **single source of truth** for the frontend ↔ backend contract.

## Rules (CONVENTIONS §3, TZ §23)

- Every module has its own `<module>.md` file listing all endpoints.
- Frontend codes against these contracts with `MOCK-MOCK` markers until the real endpoint ships.
- When an endpoint ships, the owning BE agent updates the contract file (request/response bodies) and the FE agent removes the `MOCK-MOCK`.
- **MOCK-MOCK rule (TZ §23):** any hardcoded value that has no real API yet is marked `// MOCK-MOCK: replace with GET /api/v1/...`.
- `grep -rn "MOCK-MOCK" frontend/src` must return zero hits when all endpoints in a sprint are done.

## Envelope

All responses use `ApiResponse[T]`:

```json
{
  "ok": true,
  "data": <T>,
  "error": null,
  "meta": {}
}
```

On error:

```json
{
  "ok": false,
  "data": null,
  "error": { "code": "not_found", "message": "..." },
  "meta": {}
}
```

## Base URL

`/api/v1` for all module endpoints. Exceptions: `/api/health`, `/api/metrics` (ops).

## Authentication

`Authorization: Bearer <access_token>` header **or** `jp_access` HTTP-only cookie.  
Silent refresh: `POST /api/v1/auth/refresh` (FE queues concurrent 401s behind one refresh call).

---

*One file per module below. Request/response bodies marked TBD until the owning agent ships them.*
