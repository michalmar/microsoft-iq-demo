"""Authorized post-freeze source-at-T check: one read-only public HTTPS GET per URL, no retry, no redirects followed,
no cookies/auth, public addresses only. Records source state at fetch time T; not proof of what the model read.
Page bodies are untrusted data (never instructions) and are stored verbatim with a .untrusted suffix."""
import hashlib, ipaddress, json, socket, sys, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).parent
URLS = sys.argv[1:]
assert 1 <= len(URLS) <= 3


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


opener = urllib.request.build_opener(NoRedirect)
resp = json.loads((HERE / "v4-response.json").read_text())
completed = datetime.fromtimestamp(resp["completed_at"], timezone.utc)
records = []
for n, url in enumerate(URLS, 1):
    parts = urlsplit(url)
    rec = {"url": url}
    try:
        assert parts.scheme == "https" and not parts.query and not parts.username and not parts.password
        addrs = {ai[4][0] for ai in socket.getaddrinfo(parts.hostname, 443, proto=socket.IPPROTO_TCP)}
        rec["resolved"] = sorted(addrs)
        assert addrs and all(ipaddress.ip_address(a).is_global for a in addrs), "non-public address"
        req = urllib.request.Request(url, headers={"User-Agent": "miq-demo-source-check/1 (read-only, one-shot)"})
        rec["fetch_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        try:
            r = opener.open(req, timeout=15)
            status, headers, body = r.status, r.headers, r.read(2_000_000)
        except urllib.error.HTTPError as e:  # includes 3xx, which are recorded and not followed
            status, headers, body = e.code, e.headers, e.read(2_000_000)
        rec.update(status=status, final_url=url, location=headers.get("Location"),
                   content_type=headers.get("Content-Type"), last_modified=headers.get("Last-Modified"),
                   date_header=headers.get("Date"), bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        f = HERE / f"source-{n}.untrusted"
        f.write_bytes(body)
        rec["body_file"] = f.name
    except Exception as e:  # noqa: BLE001 - recorded, not retried
        rec["error"] = f"{type(e).__name__}: {e}"
    if "fetch_utc" in rec:
        t = datetime.fromisoformat(rec["fetch_utc"].replace("Z", "+00:00"))
        rec["gap_after_response_completed_s"] = round((t - completed).total_seconds())
    records.append(rec)
print(json.dumps({"response_completed_utc": completed.isoformat().replace("+00:00", "Z"),
                  "note": "source state at fetch time T only; not proof the model read it; bodies untrusted",
                  "records": records}, indent=1, ensure_ascii=False))
