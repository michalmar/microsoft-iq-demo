"""Extension launch/configuration checks, isolated from the original application."""

import os
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import azure.ai.agentserver.activity
except ModuleNotFoundError as error:
    raise unittest.SkipTest("Install extensions/hlidac/requirements.txt in an isolated venv") from error


ROOT = Path(__file__).resolve().parents[1]


class HostedPackageTest(unittest.TestCase):
    def test_isolated_container_context_imports_without_original_demo_and_config_cannot_deploy_it(self):
        import yaml

        extension = ROOT / "extensions" / "hlidac"
        dockerfile = (extension / "Dockerfile").read_text()
        included = set(
            line[1:] for line in (extension / ".dockerignore").read_text().splitlines()
            if line.startswith("!")
        )
        with tempfile.TemporaryDirectory(prefix=".hlidac-package-", dir=ROOT) as folder:
            for line in dockerfile.splitlines():
                if not line.startswith("COPY "):
                    continue
                *sources, destination = shlex.split(line)[1:]
                target = Path(folder) / destination
                target.mkdir(parents=True, exist_ok=True)
                for source in sources:
                    self.assertIn(source, included, "required source excluded from Docker context")
                    self.assertTrue((extension / source).is_file())
                    shutil.copy2(extension / source, target / source)
            result = subprocess.run(
                [sys.executable, "-I", "-c",
                 "import sys; sys.path.insert(0, '.'); import extensions.hlidac.main; "
                 "assert not any(k.startswith('miq_demo') for k in sys.modules); print('isolated-import-ok')"],
                cwd=folder, capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("isolated-import-ok", result.stdout)
        config = yaml.safe_load((extension / "azure.yaml").read_text())
        self.assertNotIn("infra", config)
        self.assertNotIn("hooks", config)
        self.assertEqual(set(config["services"]), {"ai-project", "karel-hlidac-dodavek"})
        project = config["services"]["ai-project"]
        self.assertEqual(project["endpoint"], "${AZURE_AI_PROJECT_ENDPOINT}")
        self.assertNotIn("deployments", project)
        service = config["services"]["karel-hlidac-dodavek"]
        self.assertEqual((extension / service["project"]).resolve(), extension)
        self.assertEqual(service["agentEndpoint"]["authorizationSchemes"], [{"type": "BotServiceRbac"}])
        self.assertNotIn("tools", service)
        self.assertNotIn("model", service)
        self.assertFalse(any(key.startswith(("FOUNDRY_", "AGENT_")) for key in service["env"]))
        publish = json.loads((extension / "deployment" / "publish.template.json").read_text())
        self.assertTrue(publish["publishAsAutopilot"])
        self.assertTrue(publish["useAgenticUserTemplate"])
        self.assertEqual(publish["publishScope"], "Tenant")
        self.assertEqual(publish["agenticUserTemplate"]["CommunicationProtocol"], "activityProtocol")

    def test_full_sdk_error_pipeline_never_sends_error_replies_or_prints_exception_details(self):
        source = """
import asyncio, os
from extensions.hlidac.main import build_host
from tests import test_hlidac_hosted as h
from microsoft_agents.hosting.core import TurnContext
from microsoft_agents.hosting.core.connector import ConnectorClientBase
from microsoft_agents.hosting.core.connector.teams import TeamsConnectorClient
from tests.test_hlidac_transport import AcceptThenTimeoutHTTP
os.environ.update({
    "FOUNDRY_HOSTING_ENVIRONMENT": "synthetic",
    "FOUNDRY_AGENT_TENANT_ID": h.TENANT,
    "FOUNDRY_AGENT_BLUEPRINT_CLIENT_ID": "33333333-3333-4333-8333-333333333333",
    "IDENTITY_ENDPOINT": "http://127.0.0.1:1/identity",
    "IDENTITY_HEADER": "synthetic-never-used",
})
class BrokenStore:
    def create_entity(self, entity):
        raise OSError("fake-secret-message fake-secret-token")
host = build_host(h.ActivityBoundaryTest().settings(), table_client=BrokenStore())
async def check():
    http = AcceptThenTimeoutHTTP()
    connector = TeamsConnectorClient(endpoint="https://synthetic.invalid", token="", session=http)
    context = TurnContext(host.agent_app.adapter, h.sdk_activity())
    context.services.set(ConnectorClientBase, connector)
    try:
        await host.agent_app.adapter.run_pipeline(context, host.agent_app.on_turn)
    except RuntimeError as error:
        assert str(error) == "hlidac operation_failed; automatic retry disabled"
    else:
        raise AssertionError("operational failure was swallowed")
    assert http.attempts == 0, "SDK sent a forbidden error/trace reply"
asyncio.run(check())
print("full-sdk-error-no-reply")
"""
        result = subprocess.run(
            [sys.executable, "-c", source], cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("fake-secret", result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stdout + result.stderr)
        self.assertIn("full-sdk-error-no-reply", result.stdout)

    def test_native_host_requires_platform_identity_and_discards_sdk_conversation_state(self):
        source = """
import asyncio, logging, os
from extensions.hlidac.main import build_host, NoConversationStorage
from extensions.hlidac.hosted import Settings
from tests.test_hlidac_hosted import CHAT, TENANT, TableService
settings = Settings(CHAT, TENANT, "synthetic", "https://synthetic.table.core.windows.net", "claims")
try:
    build_host(settings, table_client=TableService().client())
except RuntimeError as error:
    assert str(error) == "hlidac Foundry authenticated hosting required"
else:
    raise AssertionError("an unauthenticated local webhook was allowed")
os.environ.update({
    "FOUNDRY_HOSTING_ENVIRONMENT": "synthetic",
    "FOUNDRY_AGENT_TENANT_ID": TENANT,
    "FOUNDRY_AGENT_BLUEPRINT_CLIENT_ID": "33333333-3333-4333-8333-333333333333",
    "IDENTITY_ENDPOINT": "http://127.0.0.1:1/identity",
    "IDENTITY_HEADER": "synthetic-never-used",
})
host = build_host(settings, table_client=TableService().client())
assert host.agent_app is not None
async def check():
    storage = NoConversationStorage()
    await storage.write({"message": {"text": "fake-secret-message", "token": "fake-secret-token"}})
    assert await storage.read(["message"], target_cls=dict) == {}
    await storage.delete(["message"])
asyncio.run(check())
logging.critical("fake-secret-message must never appear")
print("native-host-built-no-network; SDK-state-discarded")
"""
        env = {key: value for key, value in os.environ.items()
               if not key.startswith(("FOUNDRY_", "IDENTITY_", "OTEL_"))}
        result = subprocess.run(
            [sys.executable, "-c", source], cwd=ROOT, env=env,
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("fake-secret", result.stdout + result.stderr)
        self.assertIn("native-host-built-no-network; SDK-state-discarded", result.stdout)


if __name__ == "__main__":
    unittest.main()
