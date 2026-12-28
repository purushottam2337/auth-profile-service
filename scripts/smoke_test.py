"""End-to-end check against a running server.

Terminal 1:  python run.py
Terminal 2:  python scripts/smoke_test.py
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"
# Talk to the server directly, ignoring any system proxy.
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
failures = 0


def call(label, method, path, expected, body=None, token=None):
    global failures
    request = urllib.request.Request(BASE + path, method=method)
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with opener.open(request, data=data, timeout=10) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    ok = status == expected
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {status}  {method:5} {path:22} {label}")
    return json.loads(raw) if raw else {}


creds = {"email": f"smoke{int(time.time())}@example.com", "password": "Secret123"}
auth, profile = "/api/v1/auth", "/api/v1/profile"

call("health check", "GET", "/health", 200)
call("register", "POST", f"{auth}/register", 201, creds)
call("duplicate email", "POST", f"{auth}/register", 409, creds)
call("wrong password", "POST", f"{auth}/login", 401, {**creds, "password": "Wrong1234"})
token = call("login", "POST", f"{auth}/login", 200, creds).get("access_token")
call("no token", "GET", profile, 401)
call("current user", "GET", f"{auth}/me", 200, token=token)
call("create profile", "POST", profile, 201, {"full_name": "Asha Rao"}, token)
call("get profile", "GET", profile, 200, token=token)
call("update profile", "PATCH", profile, 200, {"bio": "Developer"}, token)
call("invalid update", "PATCH", profile, 422, {"phone": "abc"}, token)
call("logout", "POST", f"{auth}/logout", 204, token=token)
call("token after logout", "GET", profile, 401, token=token)

print("\nAll checks passed." if not failures else f"\n{failures} check(s) failed.")
sys.exit(1 if failures else 0)
