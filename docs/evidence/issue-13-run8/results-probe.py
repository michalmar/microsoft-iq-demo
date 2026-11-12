"""ONE coordinator-authorized READ-ONLY GET of the stored run 8 response with include[] =
web_search_call.action.sources + web_search_call.results (OpenAI SDK ResponseIncludable candidate).
No POST, model inference, tool call, cancel or deploy; 60 s request timeout; no retry.
Usage (ops dir): python3 results-probe.py <jana-az-config-dir> <response-id> <evidence-dir>"""
import hashlib, json, sys, time
from datetime import datetime, timezone
from pathlib import Path
from miq_demo.config import load_environment, load_settings
from miq_demo.foundry import API_VERSION, FoundryClient, FoundryError, az_cli_token, urllib_transport

cfg, rid, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
include = ["web_search_call.action.sources", "web_search_call.results"]
s = load_settings(load_environment(Path.cwd()))
c = FoundryClient(s.project_endpoint, az_cli_token(cfg), lambda m, u, h, b, timeout=60: urllib_transport(m, u, h, b, timeout=60))
req = {"method": "GET", "path": f"/agents/karel-v4/endpoint/protocols/openai/responses/{rid}", "api_version": API_VERSION,
       "include": include, "timeout_s": 60, "retry": False,
       "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}
(out / "results-probe-request.json").write_text(json.dumps(req, indent=2) + "\n")
t0 = time.monotonic()
try:
    body, status, err = c.get_response("karel-v4", rid, timeout=60, include=include), 200, None
except FoundryError as e:
    body, status, err = e.payload, e.status, str(e)[:2000]
except OSError as e:
    body, status, err = None, None, f"{type(e).__name__}: {e}"
raw = json.dumps(body, ensure_ascii=False, indent=2) + "\n"
(out / "results-probe-response.json").write_text(raw, encoding="utf-8")
meta = {"finished": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seconds": round(time.monotonic() - t0, 1),
        "http_status": status, "error": err, "sha256": hashlib.sha256(raw.encode()).hexdigest()}
(out / "results-probe-status.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
print(json.dumps(meta, ensure_ascii=False))
