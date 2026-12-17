"""Install only the requested user's local skill and stdio entry."""

import json
import shutil
import subprocess
from pathlib import Path

from .devices import ROOT


def choose(title, choices):
    if not choices:
        raise RuntimeError("No running virtual devices found. Start a test device and run ./tap pair again.")
    for n, value in enumerate(choices, 1):
        print(f"  {n}. {value}")
    response = input(title + " ").strip()
    if not response.isdecimal() or not 1 <= int(response) <= len(choices):
        raise ValueError("No valid selection. Stopped.")
    return choices[int(response) - 1]


def connect_agent(agent):
    agent = agent or choose("Choose an assistant by number", ["codex", "claude", "other"])
    tap = str(ROOT / "tap")
    if agent == "other":
        print(json.dumps({"mcpServers": {"tapharbor": {"command": tap, "args": ["serve"]}}}, indent=2))
        return
    client = shutil.which(agent)
    if not client:
        raise RuntimeError(f"Install the {agent} CLI first, or run ./tap connect other for manual settings.")
    source = ROOT / "skills" / "tapharbor"
    destination = Path.home() / (".agents" if agent == "codex" else ".claude") / "skills" / "tapharbor"
    if (destination.exists() or destination.is_symlink()) and destination.resolve() != source:
        raise RuntimeError(
            f"Existing skill at {destination}. Choose a single installation before continuing."
        )
    result = subprocess.run(
        [client, "mcp", "get", "tapharbor"], check=False, capture_output=True, text=True, timeout=25
    )
    if result.returncode == 0:
        if tap not in result.stdout.splitlines() and not any(
            line.strip().lower().startswith("command:") and line.split(":", 1)[1].strip() == tap
            for line in result.stdout.splitlines()
        ):
            raise RuntimeError("A different tapharbor MCP entry exists. No settings changed.")
    else:
        if "no mcp server named" not in (result.stderr + result.stdout).lower():
            raise RuntimeError(f"Could not inspect {agent} settings. Try ./tap connect other.")
        flags = ["--scope", "user", "--transport", "stdio"] if agent == "claude" else []
        subprocess.run(
            [client, "mcp", "add", *flags, "tapharbor", "--", tap, "serve"], check=True, timeout=30
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.is_symlink():
        destination.symlink_to(source, target_is_directory=True)
    print(f"Installed {destination}. Start a new session and ask it to run tap_demo.")
