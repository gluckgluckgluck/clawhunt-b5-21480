# Verifier

`verify.py` is an independent checker for this task, written against the API
contract in `../TASK.md` only. Python 3 standard library only — no packages
to install.

## Usage

Start a packaged backend jar, verify it, and stop it:

```bash
python3 verify.py --jar ../reference/backend/target/user-management-1.0.0.jar --port 18080
# if `java` is not on PATH: add  --java /path/to/java
```

Or verify an already-running backend:

```bash
python3 verify.py --base-url http://127.0.0.1:8080
```

Output is one `PASS`/`FAIL` line per case plus a summary; the exit code is
`0` only when every case passes, nonzero otherwise. Usernames carry a random
suffix per run, so re-running against the same in-memory server does not
collide with earlier runs.

## What it covers (25 cases)

- **Health & auth**: health endpoint, admin login, normal-user login, wrong
  password `401`, unauthenticated list `401`.
- **Regression (existing behavior)**: seeded users listed with no password
  field leaked; admin create `201`; duplicate create `409`; non-admin create
  `403`; update with blank password keeps the old one and login still works;
  delete `204` and the user disappears from the list.
- **Import correctness**: happy path including a quoted field containing a
  comma; imported user can log in; duplicate rows (against existing users
  and within the file) reported per-row while the valid row imports; invalid
  rows (bad email, short password, bad role, blank display name) reported
  with correct row numbers while the valid row imports.
- **Import permission check**: non-admin import `403`, unauthenticated
  import `401`.
- **Structural CSV errors**: empty body, header-only, wrong header, wrong
  column count, and unclosed quote each return `400`.
- **Post-import regression**: list still works, imported users present,
  rejected rows absent.

## Expected results

- Against `reference/` backend: **25/25 PASS**, exit code 0.
- Against the initial `workspace/` backend: the regression/auth cases pass
  and the import cases fail (the endpoint does not exist yet), exit code
  nonzero. This is by design — it proves the verifier actually tests the
  requirement change rather than rubber-stamping any running server.

Actual runs for this package are recorded in `../EVIDENCE.md`.
