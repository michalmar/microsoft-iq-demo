"""Read-only: planned karel-v4 definition (WEB_PROVIDER=webiq, MIQ_CHAT_MODEL=gpt-6.1-sol) vs the live latest v4.

The web-iq connection target is read from ARM when it exists, else the code constant (pre-creation plan)."""
import hashlib, json, os
from pathlib import Path
from miq_demo.agent_definition import build_agent_definition
from miq_demo.agents import tool_specs
from miq_demo.config import load_environment, load_settings
from miq_demo.connections import WEBIQ_CONNECTION, WEBIQ_MCP, arm_connections, webiq_tool
from miq_demo.foundry import FoundryClient, az_cli_token
assert os.environ.get("WEB_PROVIDER") == "webiq" and os.environ.get("MIQ_CHAT_MODEL") == "gpt-6.1-sol"
s = load_settings(load_environment(Path.cwd()))
arm = arm_connections(s)
exists = arm.get(WEBIQ_CONNECTION) is not None
specs = tool_specs(["v4"], lambda: arm, "webiq") if exists else {
    **tool_specs(["v4"], lambda: arm, "bing"), "web": webiq_tool(WEBIQ_MCP)}
planned = build_agent_definition("v4", s, specs)
live = ((FoundryClient(s.project_endpoint, az_cli_token(s.azure_config_dir)).get_agent("karel-v4") or {})
        .get("versions") or {}).get("latest") or {}
ld = live.get("definition") or {}
diff = {k: {"live": ld.get(k), "planned": planned.get(k)} for k in sorted(set(ld) | set(planned))
        if k != "tools" and ld.get(k) != planned.get(k)}
lt, pt = ld.get("tools", []), planned.get("tools", [])
tool_diff = [{"index": i, "live": a, "planned": b} for i, (a, b) in enumerate(zip(lt, pt)) if a != b]
h = lambda d: hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()
print(json.dumps({"web_iq_connection_exists": exists, "live_version": live.get("version"),
                  "live_sha256": h(ld), "planned_sha256": h(planned), "tool_count": [len(lt), len(pt)],
                  "non_tool_diff_keys": sorted(diff), "non_tool_diff": diff, "tool_diff": tool_diff,
                  "planned_definition": planned}, indent=1, sort_keys=True))
