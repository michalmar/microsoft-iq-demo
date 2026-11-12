"""Post-failure READ-ONLY diagnostic recovery (coordinator-authorized): GET the same stored response id with the
web-sources include at >=60 s intervals until a terminal status or the ORIGINAL run deadline (start + 900 s).
Stops on any GET failure. No POST, rerun or cancel. Each GET is saved to recover-<n>.json; log to recover-log.jsonl."""
import json, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from miq_demo.config import load_environment, load_settings
from miq_demo.foundry import FoundryClient, az_cli_token
from miq_demo.smoke import WEB_INCLUDE
out = Path(sys.argv[3]); rid = sys.argv[2]
START = datetime(2026, 11, 12, 9, 39, 7, tzinfo=timezone.utc); DEADLINE = START + timedelta(seconds=900)
LAST_READ = datetime(2026, 11, 12, 9, 42, 20, tzinfo=timezone.utc)
s = load_settings(load_environment(Path.cwd()))
c = FoundryClient(s.project_endpoint, az_cli_token(sys.argv[1]))
log = open(out / "recover-log.jsonl", "a")
def now(): return datetime.now(timezone.utc)
nxt = LAST_READ + timedelta(seconds=60); n = 0
expired_at_start = now() >= DEADLINE
while True:
    wait = (nxt - now()).total_seconds()
    if wait > 0: time.sleep(wait)
    t = now()
    if t >= DEADLINE and not (expired_at_start and n == 0): 
        log.write(json.dumps({"event": "deadline", "at": t.isoformat(), "deadline": DEADLINE.isoformat()}) + "\n"); break
    n += 1
    rec = {"n": n, "at": t.isoformat(), "start": START.isoformat(), "deadline": DEADLINE.isoformat(),
           "remaining_s": round((DEADLINE - t).total_seconds(), 1)}
    try:
        r = c.get_response("karel-v4", rid, timeout=min(120, max(10, (DEADLINE - t).total_seconds())), include=WEB_INCLUDE)
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"; log.write(json.dumps(rec) + "\n"); break
    (out / f"recover-{n}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    rec.update(status=r.get("status"), id=r.get("id"), outputs=len(r.get("output") or []))
    log.write(json.dumps(rec) + "\n"); log.flush()
    if r.get("status") in ("completed", "failed", "incomplete", "cancelled") or expired_at_start: break
    nxt = t + timedelta(seconds=60)
