"""Karel agent definition: shared Czech instructions + version -> tools ladder.

All five versions use the same instructions and chat model; they differ only by tools.
Tool payloads for v1+ come from the connection stages (later tickets) and are passed in
as ``tool_specs`` keyed by the ladder names below; nothing is invented here.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from miq_demo.config import ConfigError, Settings
from miq_demo.scenario import Scenario, load_scenario

INSTRUCTIONS_FILE = Path(__file__).with_name("karel_instructions.cs.md")

AGENT_VERSIONS = ("v0", "v1", "v2", "v3", "v4")
_LADDER = ("fabric", "foundry_iq", "web", "work_iq")
VERSION_TOOLS: dict[str, tuple[str, ...]] = {v: _LADDER[:i] for i, v in enumerate(AGENT_VERSIONS)}


def agent_name(version: str) -> str:
    return f"karel-{version}"


def instructions(scenario: Scenario | None = None) -> str:
    company = (scenario or load_scenario()).data["company"]
    return INSTRUCTIONS_FILE.read_text(encoding="utf-8").format(**company).strip()


def build_agent_definition(
    version: str,
    settings: Settings,
    tool_specs: Mapping[str, dict[str, Any]] | None = None,
    scenario: Scenario | None = None,
) -> dict[str, Any]:
    if version not in VERSION_TOOLS:
        raise ConfigError(f"unknown agent version {version!r}; known: {', '.join(AGENT_VERSIONS)}")
    tool_specs = tool_specs or {}
    missing = [t for t in VERSION_TOOLS[version] if t not in tool_specs]
    if missing:
        raise ConfigError(
            f"{agent_name(version)} needs tool(s) {', '.join(missing)}; "
            "run the connections stage first (no tool payload is assumed)"
        )
    return {
        "kind": "prompt",
        "model": settings.chat_model,
        "instructions": instructions(scenario),
        "tools": [tool_specs[t] for t in VERSION_TOOLS[version]],
    }
