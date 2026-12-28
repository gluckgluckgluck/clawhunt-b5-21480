# Task: Vue + Spring Boot — Requirement Change (CSV Bulk Import + Permission Check)

## Background

You are given a working user-management application in `workspace/`:

- **Backend** (`workspace/backend/`): Java 17, Spring Boot 3.3.5, Maven,
  in-memory store (no external database), seeded demo users.
- **Frontend** (`workspace/frontend/`): Vue 3 + Vite single-page app with a
  login form and a user list with create / edit / delete.

Login and user CRUD already work. **Do not break them.**

Seeded demo accounts (demo only, no real data):

| username | password   | role  |
|----------|------------|-------|
| admin    | Admin123!  | ADMIN |
| alice    | Alice123!  | USER  |
| bob      | Bob12345!  | USER  |

## Existing API contract (must keep working)

All request/response bodies are JSON unless stated otherwise. Errors return
`{"error": "<message>"}` with the status codes below.

- `GET /api/health` → `200 {"status":"UP"}` (no auth)
- `POST /api/auth/login` `{"username","password"}` →
  `200 {"token","username","role"}`; bad credentials `401`; missing fields `400`.
  Send the token as `Authorization: Bearer <token>` on later calls.
- `GET /api/users` (any authenticated user) →
  `200 [{"id","username","displayName","email","role"}, ...]`
  Passwords must never appear in any response.
- `POST /api/users` (ADMIN only) `{"username","displayName","email","role","password"}`
  → `201` created user; duplicate username/email `409`; invalid field `400`;
  non-admin `403`; unauthenticated `401`.
- `PUT /api/users/{id}` (ADMIN only) → `200` updated user; unknown id `404`;
  duplicate `409`; invalid `400`; blank/absent `password` keeps the current one.
- `DELETE /api/users/{id}` (ADMIN only) → `204`; unknown id `404`;
  deleting your own account `400`.

Field validation (applies to create, update, and import rows alike):

- `username`: 3–32 chars, letters/digits/`_`/`.`/`-` only
- `displayName`: non-empty
- `email`: `something@something.something` shape, unique (case-insensitive)
- `role`: `ADMIN` or `USER` (case-insensitive input, stored upper-case)
- `password`: at least 6 characters (required on create/import)

The backend port is configurable: `PORT` environment variable or
`--server.port=<n>` (default 8080).

## The requirement change (what you must add)

### 1. Backend: admin-only CSV bulk import

Add `POST /api/users/import`:

- **Permission check**: unauthenticated → `401`; authenticated non-admin →
  `403`; only `ADMIN` may import.
- **Request**: raw CSV body, `Content-Type: text/csv`. First line is the
  header and must be exactly (case-insensitive, surrounding spaces tolerated):
  `username,displayName,email,role,password`
- **CSV format**: comma-separated, fields may be double-quoted (a quoted field
  may contain commas; `""` inside quotes is an escaped quote), LF or CRLF
  line endings, optional UTF-8 BOM. Blank lines are ignored.
- **Structural errors → `400`, nothing is imported**: empty body, wrong
  header, header with no data rows, a data row whose column count is not 5,
  or an unclosed quote.
- **Per-row semantic errors → row fails, other rows still import**: any field
  failing the validation rules above, or a duplicate username/email — either
  against existing users or against an earlier row in the same file.
- **Success response** (`200`, even when some rows failed):
  ```json
  {
    "total": 3,
    "imported": 1,
    "failed": 2,
    "errors": [
      {"row": 3, "username": "dup", "reason": "duplicate username"},
      {"row": 4, "username": "admin", "reason": "duplicate username"}
    ]
  }
  ```
  `row` is the 1-based line number in the file (header is row 1, first data
  row is row 2). `reason` is a human-readable explanation.
- Imported users are real users: they appear in `GET /api/users` and can log
  in with the password from the CSV.

### 2. Frontend: import panel

In the Vue app, signed-in admins see a bulk-import panel that:

- lets the admin pick a `.csv` file **or** paste CSV text,
- sends it to `POST /api/users/import` as `text/csv` with the auth token,
- displays the report (total / imported / failed and each failed row with its
  reason),
- refreshes the user list after a successful import.

Non-admin users must not see the import panel (and the backend must reject
them anyway — hiding UI is not the permission check).

## Constraints

- Keep the existing login flow and CRUD behavior exactly as specified above;
  the verifier runs regression cases against them.
- No external database or paid service; the in-memory store stays.
- No real personal data, no real credentials — demo seed accounts only.
- Do not weaken validation or special-case the verifier's inputs; different
  correct implementations must pass, incomplete or test-evading ones must not.

## Acceptance

An independent verifier (`verifier/verify.py`, see `verifier/README.md`) is
run against your backend. It covers: health, admin/user login, wrong
password, unauthenticated access, seeded list without password leakage, CRUD
regression (create/duplicate/update/delete, non-admin create `403`), import
happy path (including a quoted field containing a comma), imported-user
login, duplicate rows, invalid rows with partial success, non-admin import
`403`, unauthenticated import `401`, empty/header-only/wrong-header/malformed
CSV `400`, and list/CRUD still working after imports. All cases must pass.
