"""Send one image through the user's official ant CLI. Never export its credentials."""

import asyncio
import json
import os
import shutil
import subprocess

from freefall.providers.anthropic import build_payload

MODEL = "claude-haiku-5-5"
BASE_URL = "https://api.anthropic.com"


def environment():
    # Active ant profile only. Do not inherit API keys, custom endpoints, auth headers or debug flags.
    keep = {
        "PATH",
        "HOME",
        "USER",
        "LANG",
        "TMPDIR",
        "LOGNAME",
        "XDG_CONFIG_HOME",
        "ANTHROPIC_CONFIG_DIR",
        "ANTHROPIC_PROFILE",
    }
    return {k: v for k, v in os.environ.items() if k in keep}


def executable():
    binary = shutil.which("ant")
    if not binary:
        raise RuntimeError("Install Anthropic's ant CLI. On macOS run brew install anthropics/tap/ant.")
    # Apache Ant has the same executable name and must never receive a screenshot.
    try:
        version = subprocess.run(
            [binary, "--version"],
            env=environment(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError("Cannot start Anthropic's ant CLI. Check ant --version.") from None
    if not version.stdout.startswith(b"ant version "):
        raise RuntimeError("Expected Anthropic's ant CLI. Check ant --version and your PATH.")
    return binary


def require_profile():
    binary = executable()
    try:
        result = subprocess.run(
            [binary, "auth", "status", "--format", "json"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env=environment(),
            timeout=8,
            check=True,
        )
        status = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise RuntimeError("Cannot verify the Claude Console profile. Check ant auth status.") from None
    if not isinstance(status, dict) or status.get("credential") != "profile":
        raise RuntimeError("Sign in with ant auth login, then run ./helper provider anthropic.")
    return binary


def login():
    # Only a terminal owner can initiate the interactive flow.
    if not os.isatty(0):
        raise RuntimeError("Run ant auth login in your terminal to sign in.")
    result = subprocess.run(
        [executable(), "auth", "login", "--base-url", BASE_URL], env=environment(), check=False
    )
    if result.returncode:
        raise RuntimeError("Claude Console sign-in did not complete.")


def read_response(raw):
    try:
        response = json.loads(raw)
        blocks = response["content"]
        if response.get("stop_reason") == "end_turn" and isinstance(blocks, list) and len(blocks) == 1:
            item = blocks[0]
            if item["type"] == "text" and isinstance(item["text"], str):
                return item["text"].strip()
    except (ValueError, TypeError, KeyError):
        pass
    raise RuntimeError("Anthropic did not return one complete text response. No input sent.")


async def suggest(messages, image):
    binary = require_profile()
    payload = build_payload(MODEL, messages, [image], max_tokens=50)
    # Reserve the short output budget for the action itself.
    payload["thinking"] = {"type": "disabled"}
    payload.pop("stream")
    # ant expands strings beginning with @ as file references, even in JSON on stdin.
    goal = payload["messages"][-1]["content"][-1]
    goal["text"] = "Goal: " + goal["text"]
    try:
        proc = await asyncio.create_subprocess_exec(
            binary,
            "messages",
            "create",
            "--format",
            "json",
            "--base-url",
            BASE_URL,
            env=environment(),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(json.dumps(payload).encode()), 22)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
    except (OSError, TimeoutError):
        raise RuntimeError("Anthropic request interrupted. Check usage before retrying.") from None
    if proc.returncode:
        raise RuntimeError("Anthropic request failed. Check ant auth status, model access and credits.")
    return read_response(stdout)
