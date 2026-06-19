# analytics — API contract

All responses: `ApiResponse[T]`. Prefix: `/api/v1`.

Two access tiers: **user** (own data only) and **admin** (`require_roles("superadmin")`).

## User analytics

### `GET /analytics/me/overview`
KPI summary cards: sent, replied, conversion rate, avg match score.

**Query params:** `period` (`day | week | month | custom&from=&to=`).

**Response data** (TBD by BE-2): `{ sent, viewed, replied, invited, rejected, conversion_sent_replied, avg_match_score }`.

---

### `GET /analytics/me/funnel`
Funnel breakdown by stage.

**Query params:** `period`.

**Response data** (TBD by BE-2): `[{ stage, count, conversion_from_prev }]`.

---

### `GET /analytics/me/by-platform`
Applications and response rates broken down by source.

**Query params:** `period`.

**Response data** (TBD by BE-2): `[{ source, sent, replied, response_rate }]`.

---

### `GET /analytics/me/leads`
List of active leads (replied/invited vacancies).

**Query params:** `status` (`replied | invited`).

**Response data** (TBD by BE-2): `[{ application_id, vacancy_title, company, status, last_event_at }]`.

---

### `GET /analytics/me/timeseries`
Time-series data for a specific metric.

**Query params:** `metric` (`sent | replied | searches | ai_calls`), `period`.

**Response data** (TBD by BE-2): `[{ date, value }]`.

## Admin analytics (superadmin only)

### `GET /admin/analytics/overview`
Global KPIs across all users.

**Query params:** `period`.

**Response data** (TBD by BE-2): global aggregates.

---

### `GET /admin/analytics/users`
User activity, growth, DAU/WAU/MAU, cohorts.

**Query params:** `period`.

**Response data** (TBD by BE-2): TBD.

---

### `GET /admin/analytics/leads`
Global funnel + conversion rates.

**Query params:** `period`.

**Response data** (TBD by BE-2): TBD.

---

### `GET /admin/analytics/platforms`
Per-source metrics: vacancies collected, applications, response rate, errors, AI usage.

**Query params:** `period`.

**Response data** (TBD by BE-2): TBD.

---

### `GET /admin/analytics/users/{id}`
Drill-down analytics for a specific user.

**Response data** (TBD by BE-2): TBD.

---

### `GET /admin/analytics/platforms/{source}`
Drill-down for a specific platform.

**Response data** (TBD by BE-2): TBD.

---

### `GET /admin/analytics/export`
Export any analytics slice as CSV.

**Query params:** `report`, `period`.

**Response:** `text/csv` file download.
