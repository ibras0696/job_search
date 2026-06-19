# sources — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`. Requires `active` user.

## Endpoints

### `GET /sources`
Return the registry of all available sources with their capabilities and onboarding info.
Also indicates whether the current user has a connected credential for each source.

**Response data** (TBD by BE-1):
```json
[
  {
    "id": "hh",
    "name": "hh.ru",
    "capabilities": {
      "can_read": true,
      "can_apply": true,
      "requires_oauth": true
    },
    "connected": false,
    "auth_type": "oauth2",
    "setup_url": "https://dev.hh.ru/admin/applications",
    "docs_url": "https://api.hh.ru/openapi/redoc",
    "required_fields": ["client_id", "client_secret"],
    "onboarding_steps": ["Step 1...", "Step 2..."]
  }
]
```
