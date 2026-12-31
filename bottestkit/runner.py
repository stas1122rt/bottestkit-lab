"""Run an ordered scenario against a local test endpoint or callable."""
import http.client
import json
from urllib.parse import urlsplit
from dataclasses import dataclass
from time import monotonic

MAX_RESPONSE = 1_048_576

@dataclass(frozen=True)
class Response:
    status: int
    body: object

def require_local_url(url):
    p = urlsplit(url)
    if (p.scheme != "http" or p.hostname not in ("127.0.0.1", "::1", "localhost")
            or p.username or p.password or p.fragment or p.query):
        raise ValueError("Only loopback http://localhost, 127.0.0.1, or [::1] URLs without credentials, queries or fragments are allowed")
    # Validate port before running any requests.
    _ = p.port
    return p

def send_local(url, payload, timeout=3.0):
    p = require_local_url(url)
    # Force localhost to loopback; never use environment proxies or follow redirects.
    host = "127.0.0.1" if p.hostname == "localhost" else p.hostname
    conn = http.client.HTTPConnection(host, p.port or 80, timeout=timeout)
    try:
        conn.request("POST", p.path or "/", json.dumps(payload).encode(),
                     {"Content-Type": "application/json", "X-BotTestKit": "synthetic"})
        response = conn.getresponse()
        data = response.read(MAX_RESPONSE + 1)
        if len(data) > MAX_RESPONSE:
            raise ValueError("Response exceeds one MiB")
        try:
            body = json.loads(data)
        except (ValueError, UnicodeError):
            body = None
        return Response(response.status, body)
    finally:
        conn.close()

def validate_scenario(doc):
    if not isinstance(doc, dict) or doc.get("version") != 1:
        raise ValueError("Expected scenario object with version 1")
    if doc.get("platform") not in ("telegram", "max", "custom"):
        raise ValueError("Expected platform telegram, max or custom")
    steps = doc.get("steps")
    if not isinstance(steps, list) or not steps or len(steps) > 1000:
        raise ValueError("Expected 1–1000 steps")
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get("name"), str) or not step["name"].strip():
            raise ValueError("Each step needs a non-empty name")
        if not isinstance(step.get("payload"), dict):
            raise ValueError("Each step needs an object payload")
        exp = step.get("expect", {})
        if not isinstance(exp, dict) or set(exp) - {"status", "json"}:
            raise ValueError("expect supports status and json only")
        status = exp.get("status", 200)
        if type(status) is not int or not 100 <= status <= 599:
            raise ValueError("Expected integer HTTP status 100–599")
        if not isinstance(exp.get("json", {}), dict):
            raise ValueError("expect.json must be an object with dotted paths")
    return steps

def resolve(value, path):
    for key in path.split("."):
        if isinstance(value, dict):
            value = value[key]
        elif isinstance(value, list) and key.isdecimal():
            value = value[int(key)]
        else:
            raise KeyError(key)
    return value

def equal_json(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal_json(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equal_json(x, y) for x, y in zip(a, b))
    return a == b

def run(doc, transport):
    steps = validate_scenario(doc)
    rows = []
    for step in steps:
        expected = step.get("expect", {})
        started = monotonic()
        failures = []
        status = None
        try:
            result = transport(step["payload"])
            status = result.status
            want = expected.get("status", 200)
            if status != want:
                failures.append(f"HTTP {status}, expected {want}")
            for path, target in expected.get("json", {}).items():
                try:
                    value = resolve(result.body, path)
                    if not equal_json(value, target):
                        failures.append(f"{path}: value differs from expectation")
                except (KeyError, IndexError, TypeError):
                    failures.append(f"{path}: missing")
        except (OSError, ValueError, http.client.HTTPException) as exc:
            # Do not log request/response secrets or an exception's potentially sensitive text.
            failures.append(f"Transport failed: {type(exc).__name__}")
        rows.append({"name": step["name"], "passed": not failures, "status": status,
                     "duration_ms": round((monotonic() - started)*1000, 1), "failures": failures})
    return {"platform": doc["platform"], "passed": sum(x["passed"] for x in rows),
            "failed": sum(not x["passed"] for x in rows), "steps": rows}
