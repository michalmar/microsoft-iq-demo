"""Read-only: one GET of the given agent response id as Jana (owner), with the GET include (sources + results). No repost/retry/cancel."""
import json, sys
from pathlib import Path
from miq_demo.config import load_environment, load_settings
from miq_demo.foundry import FoundryClient, az_cli_token
from miq_demo.smoke import WEB_GET_INCLUDE
s = load_settings(load_environment(Path.cwd()))
c = FoundryClient(s.project_endpoint, az_cli_token(sys.argv[1]))
print(json.dumps(c.get_response(sys.argv[2], sys.argv[3], timeout=120, include=WEB_GET_INCLUDE), ensure_ascii=False, indent=1))
