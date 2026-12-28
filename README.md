# Vue + Spring Boot · Requirement Change — Task Package

A complete, self-contained software task: an existing user-management app
(login + CRUD) must gain **CSV bulk import with an admin-only permission
check**, without breaking what already works. See `TASK.md` for the exact
contract given to the solver.

## File map

| Path | What it is |
|------|------------|
| `TASK.md` | Task statement: existing app, requirement change, API contract, acceptance rules |
| `workspace/backend/` | Initial Spring Boot backend — login + CRUD working, **no import endpoint** |
| `workspace/frontend/` | Initial Vue 3 frontend — login + user list/CRUD, no import panel |
| `reference/backend/` | Reference solution backend — same project plus `POST /api/users/import` |
| `reference/frontend/` | Reference frontend — same app plus the admin import panel |
| `verifier/verify.py` | Independent verifier (Python 3 stdlib only), 25 cases |
| `verifier/README.md` | How to run the verifier |
| `LICENSE-SOURCE.md` | Source & authorization statement, dependency licenses |
| `EVIDENCE.md` | Commands actually run to build/verify this package, with raw outputs |

The only differences between `workspace/` and `reference/` are the import
endpoint in `ApiController.java`, the `importCsv` call in `frontend/src/api.js`,
and the import panel in `frontend/src/App.vue`. Everything else is identical,
so the requirement change is exactly the delta.

## Prerequisites

- JDK 17 and Maven 3.9+ (backend)
- Node.js 18+ and npm (frontend)
- Python 3.8+ (verifier; stdlib only, nothing to install)

## Run the backend (initial or reference)

```bash
cd workspace/backend          # or reference/backend
mvn -DskipTests package
java -jar target/user-management-1.0.0.jar            # port 8080
# or: PORT=18080 java -jar target/user-management-1.0.0.jar
# or: java -jar target/user-management-1.0.0.jar --server.port=18080
curl http://127.0.0.1:8080/api/health                 # {"status":"UP"}
```

Demo accounts: `admin / Admin123!` (ADMIN), `alice / Alice123!` (USER),
`bob / Bob12345!` (USER). Data is in-memory and resets on restart.

## Run the frontend

```bash
cd workspace/frontend         # or reference/frontend
npm install
npm run dev                   # http://localhost:5173, proxies /api to :8080
npm run build                 # production build into dist/
```

Start the matching backend first (the Vite dev server proxies `/api` to
`http://localhost:8080`).

## Run the verifier

Against the reference solution (must pass all cases):

```bash
python3 verifier/verify.py \
  --jar reference/backend/target/user-management-1.0.0.jar --port 18080
```

Against the initial workspace (must fail the import cases — the endpoint does
not exist yet, which is the point of the task):

```bash
python3 verifier/verify.py \
  --jar workspace/backend/target/user-management-1.0.0.jar --port 18081
```

Or against any already-running backend: `python3 verifier/verify.py
--base-url http://127.0.0.1:8080`. See `verifier/README.md`.

## Design notes

- In-memory store with seeded demo users; no external database, so the
  environment reproduces anywhere a JDK runs.
- Bearer-token auth issued at login; reads need any authenticated user,
  mutations (including import) need `ADMIN`.
- Import distinguishes structural CSV errors (`400`, nothing imported) from
  per-row semantic errors (`200` report, valid rows imported).
