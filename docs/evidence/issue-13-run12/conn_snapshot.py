"""Read-only: the project's Fabric/KB/Web IQ/Work IQ connections, non-secret fields only (never credentials)."""
import json
from pathlib import Path
from miq_demo.config import load_environment, load_settings
from miq_demo.connections import (FABRIC_CONNECTION, KB_CONNECTION, WEBIQ_CONNECTION, WORKIQ_CONNECTION,
                                  arm_connections)
arm = arm_connections(load_settings(load_environment(Path.cwd())))
out = {}
for name in (FABRIC_CONNECTION, KB_CONNECTION, WEBIQ_CONNECTION, WORKIQ_CONNECTION):
    c = arm.get(name)
    p = (c or {}).get("properties") or {}
    out[name] = None if c is None else {k: p.get(k) for k in ("authType", "category", "group", "target", "audience",
                                                               "metadata", "isSharedToAll")} | {
        "credentials_present_in_GET": "credentials" in p}
print(json.dumps(out, indent=1, sort_keys=True))
