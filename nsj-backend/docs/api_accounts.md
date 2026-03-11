# NSJ Backend API Guide

This document captures the endpoints your Next.js frontend will consume when building the Accounts dashboard. All APIs use cookie-based session authentication and exchange JSON payloads. For overall architecture details, see `docs/architecture.md`. Contribution and setup guidelines live in `README.md` and `CONTRIBUTING.md`.

## Conventions

- **Base URL**: `http://localhost:8000`
- **Authentication**: Django session cookie (`sessionid`). Obtain it via the login endpoint below. Send requests with `credentials: 'include'` in fetch/Axios, and ensure the browser allows third-party cookies when working across ports.
- **Headers**:
  - `Content-Type: application/json`
  - `X-CSRFToken` when issuing `POST`, `PATCH`, or `DELETE` from the browser. (CSRF is disabled for the auth/login route but is enforced elsewhere. Use `/api/auth/csrf` to prime the CSRF cookie.)
- **Pagination**: Accounts listing defaults to 50 per page and returns `count`, `next`, `previous`, `results`. Provide `?page=2&page_size=25` to paginate.
- **UUIDs**: All IDs are strings. Send them as-is in payloads.

## Authentication

### `POST /api/auth/login`

Body can contain either `email` or `username` with `password`:

```json
{
  "email": "user@example.com",
  "password": "secret123"
}
```

Successful response sets the session cookie and returns the authenticated user:

```json
{
  "message": "logged in",
  "user": {
    "id": "60d9c6ac-0e72-4b3f-97ae-2a6dffad01eb",
    "email": "user@example.com"
  }
}
```

### `POST /api/auth/refresh`

Use when rehydrating a session after reload. Responds with the current user or `401` if unauthenticated.

### `POST /api/auth/logout`

Clears the session. Send an empty body.

### `GET /api/auth/csrf`

Fetch once to set the `csrftoken` cookie. Then include `X-CSRFToken` header with the same value for state-changing requests.

## Accounts Masters

### `GET /api/accounts/masters/`

Returns read-only master datasets used to populate dropdowns. Query params:

- `state`, `state_id`, or `stateId`: limit `cities` to a specific state.

Response:

```json
{
  "branches": [
    { "id": "1cae5d9c-0c0d-420e-87d5-b0a4f839d511", "name": "HQ", "code": "001" }
  ],
  "locations": [
    { "id": "00ed77c7-1452-4f09-969c-6a7802eb7d87", "name": "Main" }
  ],
  "states": [
    { "id": "6d6fe2f9-873d-4705-a8f9-4dc7294ac332", "name": "Gujarat", "code": "GJ", "country_id": "7f2a2c40-9c72-4f2e-94d6-3c88e67f2a67" }
  ],
  "cities": [
    { "id": "e1ed2a5a-48a9-412f-af91-659a51998c3b", "name": "Ahmedabad", "code": "AMD", "state_id": "6d6fe2f9-873d-4705-a8f9-4dc7294ac332", "country_id": "7f2a2c40-9c72-4f2e-94d6-3c88e67f2a67" }
  ],
  "countries": [
    { "id": "7f2a2c40-9c72-4f2e-94d6-3c88e67f2a67", "name": "India", "code": "IN" }
  ]
}
```

Use `branches` and `locations` filtered to the authenticated user’s company; `states`, `cities`, `countries` are global.

## Accounts Collection

### `GET /api/accounts/`

Query params:

- `group`: filter by account group (one of `CUSTOMER`, `SUPPLIER`, `AGENT`, `STAFF`).
- `status`: filter by `ACTIVE` / `INACTIVE`.
- `search`: substring match on `account_name` or `account_no`.
- `page`, `page_size`: pagination controls.

Response example:

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "5d1c3038-6024-4b79-a650-3f5c651b616c",
      "company": "d7a68a9f-a3a7-49c9-acc0-f7d040271f0a",
      "branch": { "id": "1cae5d9c-0c0d-420e-87d5-b0a4f839d511", "name": "HQ", "code": "001" },
      "account_no": "A-001",
      "account_name": "Alpha Traders",
      "group_code": "CUSTOMER",
      "location": { "id": "00ed77c7-1452-4f09-969c-6a7802eb7d87", "name": "Main" },
      "remarks": "Preferred partner",
      "status": "ACTIVE",
      "created_by": "60d9c6ac-0e72-4b3f-97ae-2a6dffad01eb",
      "created_at": "2025-11-05T10:00:00Z",
      "updated_at": "2025-11-05T10:00:00Z",
      "contact": {
        "address_line": "Street 1",
        "city": { "id": "e1ed2a5a-48a9-412f-af91-659a51998c3b", "name": "Ahmedabad", "code": "AMD" },
        "state": { "id": "6d6fe2f9-873d-4705-a8f9-4dc7294ac332", "name": "Gujarat", "code": "GJ" },
        "country": { "id": "7f2a2c40-9c72-4f2e-94d6-3c88e67f2a67", "name": "India", "code": "IN" },
        "pin_code": null,
        "phone": "123456",
        "mobile_ccode": null,
        "mobile": null,
        "email": null
      },
      "bank": {
        "bank_name": "SBI",
        "branch": null,
        "ifsc": null,
        "account_number": "98765",
        "upi_id": null
      },
      "tax": {
        "gstin": "GST123",
        "pan": "PAN123",
        "tan": null,
        "tcs": "0.00",
        "tds": "0.00",
        "hm_no": null,
        "cst_no": null
      },
      "opening_balance": {
        "balance_date": null,
        "gold_fine": "0.000",
        "gold_drcr": null,
        "silver_fine": "0.000",
        "silver_drcr": null,
        "amount": "1000.00",
        "amount_drcr": "Dr",
        "profit_pct": "0.00"
      }
    }
  ]
}
```

### `POST /api/accounts/`

Create a new account. Send only the fields the user edits; omitted nested objects are treated as `null`. The backend accepts several alias formats and extracts the `id` automatically.

```json
{
  "account_no": "A-002",
  "account_name": "Beta Supplies",
  "group_code": "SUPPLIER",
  "branch": { "id": "1cae5d9c-0c0d-420e-87d5-b0a4f839d511" },
  "locationId": "00ed77c7-1452-4f09-969c-6a7802eb7d87",
  "status": "ACTIVE",
  "remarks": "New supplier",
  "contact": {
    "address_line": "Road 2",
    "city": { "id": "e1ed2a5a-48a9-412f-af91-659a51998c3b" },
    "stateId": "6d6fe2f9-873d-4705-a8f9-4dc7294ac332",
    "country_id": "7f2a2c40-9c72-4f2e-94d6-3c88e67f2a67",
    "phone": "789012",
    "email": "contact@beta.com"
  },
  "bank": {
    "bank_name": "HDFC",
    "account_number": "111222333",
    "ifsc": "HDFC0001"
  },
  "tax": {
    "gstin": "GST456",
    "pan": "PAN456"
  },
  "opening_balance": {
    "amount": "500.00",
    "amount_drcr": "Cr"
  }
}
```

Response mirrors the `GET` payload and includes serialized master objects. Server-controlled fields (`company`, `created_by`, timestamps) are populated automatically.

### Validation Errors

On invalid input, you receive `400` with the serializer errors, keyed by field:

```json
{
  "errors": {
    "account_no": ["This field is required."],
    "contact": {
      "address_line": ["This field may not be blank."]
    }
  }
}
```

## Account Detail

### `GET /api/accounts/<account_id>/`

Returns the same structure as a single item in the list response.

### `PATCH /api/accounts/<account_id>/`

Apply partial updates. Example toggling status and updating nested contact fields:

```json
{
  "status": "INACTIVE",
  "contact": {
    "phone": "999000",
    "city": { "id": "e1ed2a5a-48a9-412f-af91-659a51998c3b" }
  }
}
```

The backend performs an atomic update and upserts nested records. Fields omitted in nested structures remain unchanged.

### `DELETE /api/accounts/<account_id>/`

Removes the account and cascades to contact/bank/tax/opening_balance. Returns `204 No Content`.

## Error Handling

- `401 Unauthorized`: session missing or expired.
- `404 Not Found`: invalid account ID or records outside the user’s company.
- `400 Bad Request`: payload failed validation or malformed JSON.

## Typical Client Flow

1. `GET /api/auth/csrf` to seed CSRF cookie (if required by deployment).
2. `POST /api/auth/login` with email/password.
3. `GET /api/accounts/masters/` to populate dropdowns.
4. `GET /api/accounts/?page=1` to load grid data.
5. `POST /api/accounts/` for new records or `PATCH /api/accounts/<id>/` for edits.
6. Refresh the list on success. Use `DELETE` for removals.
7. Periodically call `POST /api/auth/refresh` to keep the session alive, e.g. on app boot.

Keep `credentials: 'include'` on every fetch to send/receive the session cookie. Handle `401` responses by redirecting to the login flow.
