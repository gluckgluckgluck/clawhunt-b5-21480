# Evidence — build & verification runs

All outputs below are copied verbatim from commands actually run on
2026-12-28 (UTC times as shown) while assembling this package. Nothing here
is simulated. Build artifacts (`target/`, `node_modules/`, `dist/`) were
removed after verification to keep the package source-only; the commands
below rebuild them.

## Environment

The build machine had no Java/Maven preinstalled, so official tarballs were
downloaded (zero cost) into a local toolchain directory outside this package:

- Eclipse Temurin JDK: `openjdk version "17.0.21.1" 2026-11-17`
  (from `https://api.adoptium.net/v3/binary/latest/17/ga/linux/x64/jdk/hotspot/normal/eclipse`)
- `Apache Maven 3.9.9 (8e8579a9e76f7d015ee5ec7bfcdc97d260186937)`
  (from `https://archive.apache.org/dist/maven/maven-3/3.9.9/binaries/apache-maven-3.9.9-bin.tar.gz`)
- `Python 3.12.3`, Node `v24.22.1`, npm `10.9.4`

Note on dependency fetching in this sandbox: Maven's own HTTPS transport
could not traverse the sandbox egress proxy (`Unsupported or unrecognized
SSL message` / `ClientProtocolException` against repo.maven.apache.org), so
the local Maven repository was seeded by downloading the exact artifacts
Maven reported missing from `https://repo1.maven.org/maven2/` with curl,
then building offline (`mvn -o`). This is a sandbox-network workaround only;
on a normal network `mvn -DskipTests package` fetches the same artifacts
itself. No dependency versions were changed.

## Backend builds

Reference backend (`reference/backend`):

```
$ mvn -o -DskipTests package        # MAVEN_OPTS=-Xmx512m
[INFO] Replacing main artifact .../reference/backend/target/user-management-1.0.0.jar with repackaged archive, adding nested dependencies in BOOT-INF/.
[INFO] BUILD SUCCESS
[INFO] Total time:  4.189 s
[INFO] Finished at: 2026-12-28T12:19:52Z
-rw-rw---- 1 root nogroup 20M Dec 28 12:19 target/user-management-1.0.0.jar
```

Initial workspace backend (`workspace/backend`):

```
$ mvn -o -DskipTests package
[INFO] BUILD SUCCESS
[INFO] Total time:  5.763 s
-rw-rw---- 1 root nogroup 20M Dec 28 12:20 target/user-management-1.0.0.jar
```

## Verifier against reference solution (must pass all)

Command:
`python3 verifier/verify.py --jar reference/backend/target/user-management-1.0.0.jar --java <jdk17>/bin/java --port 18080`
Exit code: 0. Raw output:

```
PASS  health endpoint  (status=200 body={'status': 'UP'})
PASS  admin login  (status=200)
PASS  normal user login  (status=200)
PASS  wrong password rejected 401  (status=401)
PASS  unauthenticated list 401  (status=401)
PASS  list seeded users, no passwords leaked  (status=200 users=['admin', 'alice', 'bob'])
PASS  admin creates user 201  (status=201)
PASS  duplicate create 409  (status=409)
PASS  non-admin create forbidden 403  (status=403)
PASS  admin updates user (blank password keeps old)  (status=200)
PASS  updated user can still log in  (status=200)
PASS  admin deletes user 204  (status=204)
PASS  deleted user gone from list
PASS  import happy path (incl. quoted comma field)  (status=200 report={'total': 2, 'imported': 2, 'failed': 0, 'errors': []})
PASS  imported user can log in  (status=200)
PASS  import duplicates reported per-row, valid row kept  (status=200 report={'total': 3, 'imported': 1, 'failed': 2, 'errors': [{'row': 3, 'reason': 'duplicate username', 'username': 'dup7aab5a02'}, {'row': 4, 'reason': 'duplicate username', 'username': 'admin'}]})
PASS  import invalid rows reported, valid row imported  (status=200 report={'total': 5, 'imported': 1, 'failed': 4, 'errors': [{'row': 3, 'reason': 'email is invalid', 'username': 'badmail7aab5a02'}, {'row': 4, 'reason': 'password must be at least 6 characters', 'username': 'shortpw7aab5a02'}, {'row': 5, 'reason': 'role must be ADMIN or USER', 'username': 'badrole7aab5a02'}, {'row': 6, 'reason': 'displayName is required', 'username': 'noname7aab5a02'}]})
PASS  non-admin import forbidden 403  (status=403)
PASS  unauthenticated import 401  (status=401)
PASS  empty CSV 400  (status=400)
PASS  header-only CSV 400  (status=400)
PASS  wrong header 400  (status=400)
PASS  malformed CSV (wrong column count) 400  (status=400)
PASS  malformed CSV (unclosed quote) 400  (status=400)
PASS  CRUD/list still work after imports, imported users present  (status=200 users=7)

25/25 cases passed
```

## Verifier against initial workspace (import cases must fail)

Command:
`python3 verifier/verify.py --jar workspace/backend/target/user-management-1.0.0.jar --java <jdk17>/bin/java --port 18081`
Exit code: 1. Raw output (13 regression/auth cases pass; all 12
import-related cases fail with 405 because the endpoint does not exist yet):

```
PASS  health endpoint  (status=200 body={'status': 'UP'})
PASS  admin login  (status=200)
PASS  normal user login  (status=200)
PASS  wrong password rejected 401  (status=401)
PASS  unauthenticated list 401  (status=401)
PASS  list seeded users, no passwords leaked  (status=200 users=['admin', 'alice', 'bob'])
PASS  admin creates user 201  (status=201)
PASS  duplicate create 409  (status=409)
PASS  non-admin create forbidden 403  (status=403)
PASS  admin updates user (blank password keeps old)  (status=200)
PASS  updated user can still log in  (status=200)
PASS  admin deletes user 204  (status=204)
PASS  deleted user gone from list
FAIL  import happy path (incl. quoted comma field)  (status=405 report={'timestamp': '2026-12-28T12:20:32.104+00:00', 'status': 405, 'error': 'Method Not Allowed', 'path': '/api/users/import'})
FAIL  imported user can log in  (status=401)
FAIL  import duplicates reported per-row, valid row kept  (status=405 report={'timestamp': '2026-12-28T12:20:32.118+00:00', 'status': 405, 'error': 'Method Not Allowed', 'path': '/api/users/import'})
FAIL  import invalid rows reported, valid row imported  (status=405 report={'timestamp': '2026-12-28T12:20:32.123+00:00', 'status': 405, 'error': 'Method Not Allowed', 'path': '/api/users/import'})
FAIL  non-admin import forbidden 403  (status=405)
FAIL  unauthenticated import 401  (status=405)
FAIL  empty CSV 400  (status=405)
FAIL  header-only CSV 400  (status=405)
FAIL  wrong header 400  (status=405)
FAIL  malformed CSV (wrong column count) 400  (status=405)
FAIL  malformed CSV (unclosed quote) 400  (status=405)
FAIL  CRUD/list still work after imports, imported users present  (status=200 users=3)

13/25 cases passed
```

## Frontend builds

Reference frontend (`reference/frontend`, `npm install` added 30 packages):

```
$ npm run build
vite v5.4.21 building for production...
✓ 11 modules transformed.
dist/index.html                  0.31 kB │ gzip:  0.23 kB
dist/assets/index-DBj4knUf.css   0.45 kB │ gzip:  0.28 kB
dist/assets/index-DdTSFmpd.js   75.40 kB │ gzip: 29.48 kB
✓ built in 1.32s
```

Initial workspace frontend (`workspace/frontend`, `npm install` added 30 packages):

```
$ npm run build
vite v5.4.21 building for production...
✓ 11 modules transformed.
dist/index.html                  0.31 kB │ gzip:  0.23 kB
dist/assets/index-DBj4knUf.css   0.45 kB │ gzip:  0.28 kB
dist/assets/index-BVPCL67o.js   74.08 kB │ gzip: 29.04 kB
✓ built in 1.27s
```

## Workspace vs reference delta

`diff -rq workspace reference` (excluding build artifacts) shows exactly
three differing files — the requirement change and nothing else:

```
Files workspace/backend/src/main/java/com/example/usermgmt/ApiController.java and reference/backend/src/main/java/com/example/usermgmt/ApiController.java differ
Files workspace/frontend/src/App.vue and reference/frontend/src/App.vue differ
Files workspace/frontend/src/api.js and reference/frontend/src/api.js differ
```

## Cleanup

Servers started by the verifier were stopped by the verifier itself;
`target/`, `node_modules/`, and `dist/` were deleted afterwards. Final
package: 32 files, 232K.
