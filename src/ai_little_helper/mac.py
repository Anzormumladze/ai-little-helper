"""Opt-in, window-specific macOS preview. No desktop-wide fallback."""

import io
import json
import re
import subprocess
import sys

from PIL import Image

from .devices import ROOT, tool_env


def invoke(*args):
    binary = ROOT / ".tools" / "WindowHelper"
    if sys.platform != "darwin" or not binary.is_file():
        raise RuntimeError("Run ./setup --mac on macOS 14+ with Swift 6 first.")
    result = subprocess.run([binary, *args], capture_output=True, timeout=12, env=tool_env(), check=False)
    if result.returncode == 2:
        raise RuntimeError("Screen Recording permission required. See ./helper permissions.")
    if result.returncode == 4:
        raise RuntimeError("Need Accessibility and an unambiguous standard control in the paired window.")
    if result.returncode:
        raise RuntimeError("Window unavailable or changed. Check ./helper windows and pair again.")
    return result.stdout


def windows():
    for row in json.loads(invoke("list")):
        print(f"{int(row['id'])}  {ascii(row['app'])}  {ascii(row['title'])}")


class MacWindow:
    mobile = False
    verbs = {"click", "wait"}
    limit = 1

    def __init__(self, target):
        if not re.fullmatch(r"[1-9][0-9]{0,9}", target):
            raise ValueError("Select an explicit numeric window ID from ./helper windows.")
        self.window = target
        details = json.loads(invoke("info", target))
        self.identity = details["identity"]
        self.native = self.units = (details["width"], details["height"])

    def capture(self):
        return Image.open(io.BytesIO(invoke("capture", self.window, self.identity)), formats=["PNG"])

    def tap(self, x, y):
        invoke("press", self.window, self.identity, str(x), str(y))
