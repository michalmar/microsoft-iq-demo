"""Read-only: latest version id and definition sha256 of karel-v0..v4 (no secrets printed)."""
import hashlib, json, sys
from pathlib import Path
from miq_demo.config import load_environment, load_settings
from miq_demo.foundry import FoundryClient, az_cli_token
s = load_settings(load_environment(Path.cwd()))
c = FoundryClient(s.project_endpoint, az_cli_token(s.azure_config_dir))
out = {}
for v in ["v0", "v1", "v2", "v3", "v4"]:
    a = c.get_agent(f"karel-{v}") or {}
    latest = (a.get("versions") or {}).get("latest") or {}
    d = latest.get("definition") or {}
    out[f"karel-{v}"] = {"version": latest.get("version"), "id": latest.get("id"), "created_at": latest.get("created_at"),
                         "definition_sha256": hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest(),
                         "tools": [t.get("server_label") or t.get("type") for t in d.get("tools", [])]}
print(json.dumps(out, indent=1))
