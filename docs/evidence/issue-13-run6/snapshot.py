"""Read-only: account deployments, gpt-6.1-sol/gpt-5.5 quota, and latest karel-v0..v4 definitions (no secrets)."""
import hashlib, json, os, subprocess
from pathlib import Path
from miq_demo.config import RESOURCE_GROUP, SUBSCRIPTION_ID, load_environment, load_settings
from miq_demo.foundry import FoundryClient, az_cli_token
s = load_settings(load_environment(Path.cwd()))
acct = s.project_endpoint.split("//")[1].split(".")[0]
def az(*a):
    return json.loads(subprocess.run(["az", *a, "-o", "json"], check=True, capture_output=True, text=True).stdout)
deps = az("cognitiveservices", "account", "deployment", "list", "-g", RESOURCE_GROUP, "-n", acct, "--subscription", SUBSCRIPTION_ID)
usage = az("cognitiveservices", "usage", "list", "-l", s.location, "--subscription", SUBSCRIPTION_ID)
c = FoundryClient(s.project_endpoint, az_cli_token(s.azure_config_dir))
agents = {}
for v in ["v0", "v1", "v2", "v3", "v4"]:
    latest = ((c.get_agent(f"karel-{v}") or {}).get("versions") or {}).get("latest") or {}
    d = latest.get("definition") or {}
    agents[f"karel-{v}"] = {"version": latest.get("version"), "id": latest.get("id"), "created_at": latest.get("created_at"),
                            "model": d.get("model"),
                            "definition_sha256": hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest(),
                            "tools": [t.get("server_label") or t.get("type") for t in d.get("tools", [])],
                            "definition": d}
print(json.dumps({
    "account": acct,
    "deployments": [{"name": d["name"], "model": d["properties"]["model"], "sku": d["sku"],
                     "provisioningState": d["properties"].get("provisioningState"),
                     "rateLimits": d["properties"].get("rateLimits")} for d in deps],
    "quota": [{"name": u["name"]["value"], "current": u["currentValue"], "limit": u["limit"]} for u in usage
              if u["name"]["value"] in ("OpenAI.GlobalStandard.gpt-6.1-sol", "OpenAI.GlobalStandard.gpt-5.5")],
    "agents": agents}, indent=1, sort_keys=True))
