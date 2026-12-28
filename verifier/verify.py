#!/usr/bin/env python3
"""Verifier for the Vue + Spring Boot requirement-change task (bulk import).

Stdlib only. Two modes:
  1. Against an already-running backend:
       python3 verify.py --base-url http://127.0.0.1:8080
  2. Start a packaged jar, verify, then stop it:
       python3 verify.py --jar ../reference/backend/target/user-management-1.0.0.jar \
           --java /path/to/java --port 18080

Prints PASS/FAIL per case and exits nonzero if any case fails.
Usernames carry a random suffix so the verifier can be re-run against the
same in-memory server without duplicate collisions.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

RESULTS = []


def check(name, condition, detail=""):
    RESULTS.append((name, bool(condition)))
    print(f"{'PASS' if condition else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))


class Client:
    def __init__(self, base):
        self.base = base.rstrip("/")

    def call(self, method, path, token=None, json_body=None, raw=None,
             content_type=None):
        data, headers = None, {}
        if json_body is not None:
            data = json.dumps(json_body).encode()
            headers["Content-Type"] = "application/json"
        elif raw is not None:
            data = raw.encode() if isinstance(raw, str) else raw
            headers["Content-Type"] = content_type or "text/csv"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(self.base + path, data=data,
                                     headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = resp.read().decode()
                return resp.status, (json.loads(body) if body else None)
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            try:
                return e.code, (json.loads(body) if body else None)
            except json.JSONDecodeError:
                return e.code, body
        except Exception as e:  # connection refused etc.
            return 0, str(e)


def run(base):
    c = Client(base)
    s = uuid.uuid4().hex[:8]  # run suffix
    hdr = "username,displayName,email,role,password\n"

    status, body = c.call("GET", "/api/health")
    check("health endpoint", status == 200 and isinstance(body, dict)
          and body.get("status") == "UP", f"status={status} body={body}")

    status, admin = c.call("POST", "/api/auth/login",
                           json_body={"username": "admin", "password": "Admin123!"})
    check("admin login", status == 200 and admin.get("role") == "ADMIN"
          and bool(admin.get("token")), f"status={status}")
    atok = admin.get("token") if isinstance(admin, dict) else None

    status, alice = c.call("POST", "/api/auth/login",
                           json_body={"username": "alice", "password": "Alice123!"})
    check("normal user login", status == 200 and alice.get("role") == "USER",
          f"status={status}")
    utok = alice.get("token") if isinstance(alice, dict) else None

    status, _ = c.call("POST", "/api/auth/login",
                       json_body={"username": "admin", "password": "wrong-password"})
    check("wrong password rejected 401", status == 401, f"status={status}")

    status, _ = c.call("GET", "/api/users")
    check("unauthenticated list 401", status == 401, f"status={status}")

    status, users = c.call("GET", "/api/users", token=atok)
    names = [u["username"] for u in users] if isinstance(users, list) else []
    check("list seeded users, no passwords leaked",
          status == 200 and {"admin", "alice", "bob"} <= set(names)
          and all("password" not in u for u in users),
          f"status={status} users={names}")

    # --- CRUD regression ---
    new_user = {"username": f"crud{s}", "displayName": "Crud Demo",
                "email": f"crud{s}@example.com", "role": "USER",
                "password": "Crud123!"}
    status, created = c.call("POST", "/api/users", token=atok, json_body=new_user)
    check("admin creates user 201", status == 201
          and created.get("username") == new_user["username"], f"status={status}")
    cid = created.get("id") if isinstance(created, dict) else None

    status, _ = c.call("POST", "/api/users", token=atok, json_body=new_user)
    check("duplicate create 409", status == 409, f"status={status}")

    status, _ = c.call("POST", "/api/users", token=utok,
                       json_body={**new_user, "username": f"nope{s}",
                                  "email": f"nope{s}@example.com"})
    check("non-admin create forbidden 403", status == 403, f"status={status}")

    status, updated = c.call("PUT", f"/api/users/{cid}", token=atok,
                             json_body={**new_user, "displayName": "Crud Renamed",
                                        "password": ""})
    check("admin updates user (blank password keeps old)",
          status == 200 and updated.get("displayName") == "Crud Renamed",
          f"status={status}")
    status, _ = c.call("POST", "/api/auth/login",
                       json_body={"username": new_user["username"],
                                  "password": "Crud123!"})
    check("updated user can still log in", status == 200, f"status={status}")

    status, _ = c.call("DELETE", f"/api/users/{cid}", token=atok)
    check("admin deletes user 204", status == 204, f"status={status}")
    status, users = c.call("GET", "/api/users", token=atok)
    check("deleted user gone from list",
          status == 200 and new_user["username"] not in [u["username"] for u in users])

    # --- Bulk import: happy path ---
    csv_ok = (hdr
              + f"imp1{s},Imported One,imp1{s}@example.com,USER,Import123!\n"
              + f"imp2{s},\"Imported, Two\",imp2{s}@example.com,ADMIN,Import123!\n")
    status, report = c.call("POST", "/api/users/import", token=atok, raw=csv_ok)
    check("import happy path (incl. quoted comma field)",
          status == 200 and report.get("total") == 2
          and report.get("imported") == 2 and report.get("failed") == 0,
          f"status={status} report={report}")
    status, _ = c.call("POST", "/api/auth/login",
                       json_body={"username": f"imp1{s}", "password": "Import123!"})
    check("imported user can log in", status == 200, f"status={status}")

    # --- Bulk import: duplicates (existing + within file) ---
    csv_dup = (hdr
               + f"dup{s},Dup One,dup{s}@example.com,USER,Import123!\n"
               + f"dup{s},Dup Again,dup2{s}@example.com,USER,Import123!\n"
               + "admin,Admin Clone,adminclone@example.com,USER,Import123!\n")
    status, report = c.call("POST", "/api/users/import", token=atok, raw=csv_dup)
    reasons = " ".join(e.get("reason", "") for e in report.get("errors", [])) \
        if isinstance(report, dict) else ""
    check("import duplicates reported per-row, valid row kept",
          status == 200 and report.get("imported") == 1
          and report.get("failed") == 2 and "duplicate" in reasons,
          f"status={status} report={report}")

    # --- Bulk import: invalid rows, partial success ---
    csv_bad = (hdr
               + f"ok{s},Okay User,ok{s}@example.com,USER,Import123!\n"
               + f"badmail{s},Bad Mail,not-an-email,USER,Import123!\n"
               + f"shortpw{s},Short Pw,shortpw{s}@example.com,USER,123\n"
               + f"badrole{s},Bad Role,badrole{s}@example.com,SUPERUSER,Import123!\n"
               + f"noname{s},,noname{s}@example.com,USER,Import123!\n")
    status, report = c.call("POST", "/api/users/import", token=atok, raw=csv_bad)
    rows_failed = sorted(e.get("row") for e in report.get("errors", [])) \
        if isinstance(report, dict) else []
    check("import invalid rows reported, valid row imported",
          status == 200 and report.get("imported") == 1
          and report.get("failed") == 4 and rows_failed == [3, 4, 5, 6],
          f"status={status} report={report}")

    # --- Bulk import: permissions ---
    status, _ = c.call("POST", "/api/users/import", token=utok, raw=csv_ok)
    check("non-admin import forbidden 403", status == 403, f"status={status}")
    status, _ = c.call("POST", "/api/users/import", raw=csv_ok)
    check("unauthenticated import 401", status == 401, f"status={status}")

    # --- Bulk import: structural errors -> 400, nothing imported ---
    status, _ = c.call("POST", "/api/users/import", token=atok, raw="")
    check("empty CSV 400", status == 400, f"status={status}")
    status, _ = c.call("POST", "/api/users/import", token=atok, raw=hdr)
    check("header-only CSV 400", status == 400, f"status={status}")
    status, _ = c.call("POST", "/api/users/import", token=atok,
                       raw="name,mail,role\nx,x@example.com,USER\n")
    check("wrong header 400", status == 400, f"status={status}")
    status, _ = c.call("POST", "/api/users/import", token=atok,
                       raw=hdr + f"only{s},Three,Cols\n")
    check("malformed CSV (wrong column count) 400", status == 400,
          f"status={status}")
    status, _ = c.call("POST", "/api/users/import", token=atok,
                       raw=hdr + f"quote{s},\"Unclosed,quote{s}@example.com,USER,Import123!\n")
    check("malformed CSV (unclosed quote) 400", status == 400, f"status={status}")

    # --- Regression after import ---
    status, users = c.call("GET", "/api/users", token=atok)
    names = [u["username"] for u in users] if isinstance(users, list) else []
    check("CRUD/list still work after imports, imported users present",
          status == 200 and f"imp1{s}" in names and f"ok{s}" in names
          and f"badmail{s}" not in names, f"status={status} users={len(names)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--jar", help="start this jar, verify, then stop it")
    ap.add_argument("--java", default="java")
    ap.add_argument("--port", type=int, default=18080)
    args = ap.parse_args()

    proc = None
    base = args.base_url
    if args.jar:
        base = f"http://127.0.0.1:{args.port}"
        proc = subprocess.Popen(
            [args.java, "-Xmx256m", "-jar", args.jar,
             f"--server.port={args.port}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 60
        c = Client(base)
        while time.time() < deadline:
            status, _ = c.call("GET", "/api/health")
            if status == 200:
                break
            if proc.poll() is not None:
                print("FAIL  backend exited during startup")
                return 1
            time.sleep(0.5)
        else:
            print("FAIL  backend did not become healthy within 60s")
            proc.terminate()
            return 1
    try:
        run(base)
    finally:
        if proc:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
    passed = sum(1 for _, ok in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} cases passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
