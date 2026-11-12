"""Read-only: planned karel-v0..v3 definitions (WEB_PROVIDER=webiq, MIQ_CHAT_MODEL=gpt-6.1-sol) vs live latest."""
import hashlib, json, os
from pathlib import Path
from miq_demo.agent_definition import build_agent_definition
from miq_demo.agents import tool_specs
from miq_demo.config import load_environment, load_settings
from miq_demo.connections import arm_connections
from miq_demo.foundry import FoundryClient, az_cli_token
assert os.environ.get("WEB_PROVIDER") == "webiq" and os.environ.get("MIQ_CHAT_MODEL") == "gpt-6.1-sol"
s = load_settings(load_environment(Path.cwd()))
assert s.web_provider == "webiq" and s.chat_model == "gpt-6.1-sol"
vs = ["v0", "v1", "v2", "v3"]
arm = arm_connections(s)
specs = tool_specs(vs, lambda: arm, "webiq")
c = FoundryClient(s.project_endpoint, az_cli_token(s.azure_config_dir))
h = lambda d: hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()
out = {}
for v in vs:
    planned = build_agent_definition(v, s, specs)
    live = ((c.get_agent(f"karel-{v}") or {}).get("versions") or {}).get("latest") or {}
    ld = live.get("definition") or {}
    lt, pt = ld.get("tools", []), planned.get("tools", [])
    out[f"karel-{v}"] = {
        "live_version": live.get("version"), "live_sha256": h(ld), "planned_sha256": h(planned),
        "model": [ld.get("model"), planned.get("model")],
        "instructions_changed": ld.get("instructions") != planned.get("instructions"),
        "instructions_sha256": [hashlib.sha256((ld.get("instructions") or "").encode()).hexdigest(),
                                hashlib.sha256((planned.get("instructions") or "").encode()).hexdigest()],
        "non_tool_diff_keys": sorted(k for k in set(ld) | set(planned) if k != "tools" and ld.get(k) != planned.get(k)),
        "tool_count": [len(lt), len(pt)],
        "tool_diff": [{"index": i, "live": a, "planned": b} for i, (a, b) in
                      enumerate(zip(lt + [None] * (len(pt) - len(lt)), pt + [None] * (len(lt) - len(pt)))) if a != b],
        "live_definition": ld, "planned_definition": planned}
print(json.dumps(out, indent=1, sort_keys=True))
