"""Freefall validation, screenshot mapping and drivers for virtual mobile devices."""

from __future__ import annotations

import asyncio
import io
import json
import os
import re
import select
import subprocess
import sys
import tempfile
from contextlib import ExitStack, contextmanager
from pathlib import Path

from freefall import instant
from freefall.act.mapping import Mapping
from freefall.capture import downscale, fit_size
from freefall.commands import Command, parse_line
from freefall.safety import SafetyGate
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
AXE = ROOT / ".tools/axe-2.3.0/axe"
EDGE = 1024


def adb_path():
    sdk = os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT")
    if not sdk:
        sdk = Path.home() / ("Library/Android/sdk" if sys.platform == "darwin" else "Android/Sdk")
    path = Path(sdk) / "platform-tools/adb"
    if not path.is_absolute() or not path.is_file():
        raise RuntimeError("Android SDK platform-tools missing. Set ANDROID_HOME and connect its disk.")
    return path


def tool_env():
    return {
        k: v
        for k, v in os.environ.items()
        if k
        in {
            "PATH",
            "HOME",
            "USER",
            "LOGNAME",
            "LANG",
            "TMPDIR",
            "DEVELOPER_DIR",
            "ANDROID_HOME",
            "ANDROID_SDK_ROOT",
        }
    }


def ios_list():
    devices = json.loads(run("/usr/bin/xcrun", "simctl", "list", "devices", "available", "-j"))["devices"]
    return [
        (d["udid"], d["name"])
        for runtime, group in devices.items()
        if ".iOS-" in runtime
        for d in group
        if d["state"] == "Booted"
    ]


def android_list():
    listing = run(adb_path(), "-H", "127.0.0.1", "-P", "5037", "devices", "-l").decode()
    return re.findall(
        r"^(emulator-[0-9]{4,5})[ \t]+device[ \t]+.*?\btransport_id:([0-9]+)\b", listing, re.MULTILINE
    )


def run(*args):
    # Suppress tool output on failure. It could include typed text.
    result = subprocess.run(args, check=False, capture_output=True, timeout=15, env=tool_env())
    if result.returncode:
        raise RuntimeError(f"{Path(args[0]).name} failed. Check device state and target ID.")
    return result.stdout


def android_transport(serial):
    if not re.fullmatch(r"emulator-[0-9]{4,5}", serial):
        raise ValueError("Use an explicit local emulator serial.")
    ids = [tid for name, tid in android_list() if name == serial]
    if len(ids) != 1:
        raise ValueError("Expected one online emulator with this serial.")
    return ids[0]


class Android:
    def __init__(self, serial):
        self.serial = serial
        self.transport = android_transport(serial)
        self.identity = self.check_identity()
        # Learn the display size from the first requested frame, never a throwaway one.
        self.native = self.units = None

    def check_identity(self):
        if self.transport != android_transport(self.serial):
            raise RuntimeError("Emulator changed. Pair it again.")
        if self.adb("shell", "getprop", "ro.kernel.qemu").strip() != b"1":
            raise ValueError("Target is not a verified Android emulator.")
        boot = self.adb("shell", "cat", "/proc/sys/kernel/random/boot_id").decode().strip()
        if not re.fullmatch(r"[0-9a-f-]{36}", boot):
            raise RuntimeError("Unable to confirm emulator boot ID.")
        return f"{self.transport}/{boot}"

    def adb(self, *args):
        # A local ADB restart can reuse transport numbers. Never redirect an existing session.
        if args[0] == "exec-out" or args[:2] == ("shell", "input"):
            if self.check_identity() != self.identity:
                raise RuntimeError("Emulator restarted. Pair it again.")
        return run(adb_path(), "-H", "127.0.0.1", "-P", "5037", "-t", self.transport, *args)

    def capture(self):
        image = Image.open(io.BytesIO(self.adb("exec-out", "screencap", "-p")), formats=["PNG"])
        if self.native is None:
            self.native = self.units = image.size
        return image

    def tap(self, x, y):
        self.adb("shell", "input", "tap", str(x), str(y))

    def swipe(self, x, y, u, v):
        self.adb("shell", "input", "swipe", *map(str, (x, y, u, v)), "250")

    def type_text(self, text):
        self.adb("shell", "input", "text", text.replace(" ", "%s"))

    def key(self, key):
        self.adb("shell", "input", "keyevent", {"escape": "4", "tab": "61"}[key])


def require_simulator(udid):
    if not re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}", udid):
        raise ValueError("Use an explicit simulator UDID.")
    if udid not in dict(ios_list()):
        raise ValueError("Expected a booted iOS simulator with this UDID.")


class IOS:
    def __init__(self, udid, stack):
        require_simulator(udid)
        if not AXE.is_file():
            raise RuntimeError("Run ./setup --ios to install AXe first.")
        self.identity = udid
        self.path = Path(stack.enter_context(tempfile.TemporaryDirectory())) / "device.png"
        self.proc = subprocess.Popen(
            [AXE, "serve", "--udid", udid],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=tool_env(),
        )
        stack.callback(self.close)
        ready = self.reply("serve")
        if not ready.get("ready") or ready.get("udid") != udid:
            raise RuntimeError("AXe target mismatch.")
        display = self.send("displays --verbose")
        if display["requestedSimulatorUDID"] != udid or len(display["panels"]) != 1:
            raise RuntimeError("Only a single simulator display is supported.")
        panel = display["activePanel"]
        self.native = panel["boundsWidth"], panel["boundsHeight"]
        self.units = tuple(round(n / panel["pointScale"]) for n in self.native)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()

    def reply(self, name):
        if not select.select([self.proc.stdout], [], [], 25)[0]:
            raise RuntimeError("AXe timed out.")
        message = json.loads(self.proc.stdout.readline())
        if message.get("didError") is not False or message["command"] != name:
            raise RuntimeError(f"AXe {name} failed.")
        return message["data"].get("result")

    def send(self, line):
        if "\n" in line or "\r" in line:
            raise ValueError("Expected one AXe request.")
        self.proc.stdin.write((line + "\n").encode())
        self.proc.stdin.flush()
        return self.reply(line.split()[0])

    def capture(self):
        self.path.unlink(missing_ok=True)
        self.send(f'screenshot --output "{self.path}"')
        return Image.open(self.path, formats=["PNG"])

    def tap(self, x, y):
        self.send(f"tap -x {x} -y {y}")

    def swipe(self, x, y, u, v):
        self.send(f"swipe --start-x {x} --start-y {y} --end-x {u} --end-y {v} --duration 0.25")

    def type_text(self, text):
        self.send(f'type "{text}"')

    def key(self, key):
        self.send({"tab": "key 43"}[key])


@contextmanager
def connect(platform, target):
    with ExitStack() as stack:
        if platform == "ios":
            device = IOS(target, stack)
        elif platform == "android":
            device = Android(target)
        elif platform == "mac":
            from .mac import MacWindow

            device = MacWindow(target)
        else:
            raise ValueError("Unknown target.")
        yield Surface(device)


class Surface:
    def __init__(self, device):
        self.device = device
        self.gate = SafetyGate(live=True)
        self.mapping = None
        if device.native is not None:
            self._map_display()

    def _map_display(self):
        self.width, self.height = fit_size(*self.device.native, EDGE)
        self.mapping = Mapping(self.width, self.height, 0, 0, *self.device.units)

    def capture(self):
        with self.device.capture() as img:
            if img.size != self.device.native:
                raise RuntimeError("Display changed. Reconnect and inspect a fresh screenshot.")
            if self.mapping is None:
                self._map_display()
            return downscale(img, EDGE).convert("RGB")

    def point(self, x, y):
        return tuple(
            min(int(c), n - 1) for c, n in zip(self.mapping.to_global(x, y), self.device.units, strict=True)
        )

    def parse(self, line):
        if self.mapping is None:
            raise RuntimeError("Inspect a fresh screenshot before acting.")
        if not 1 <= len(line) <= 180 or not line.isprintable():
            raise ValueError("One printable command per argument.")
        if re.fullmatch(r"scroll (up|down|left|right)", line):
            intent = instant.match(line)
            if intent and intent.kind == "scroll":
                (line,) = instant.plan(intent, self.width, self.height)
        cmd = parse_line(line, width=self.width, height=self.height)
        if not isinstance(cmd, Command) or cmd.verb not in {
            "click",
            "drag",
            "scroll",
            "wait",
            "type",
            "press",
        }:
            raise ValueError("Unsupported or out-of-bounds device command.")
        if cmd.verb not in getattr(type(self.device), "verbs", {cmd.verb}):
            raise ValueError("This target does not support that command.")
        a = cmd.args
        if cmd.verb == "scroll" and max(abs(a["dx"]), abs(a["dy"])) > 4096:
            raise ValueError("Scroll fewer pixels.")
        if cmd.verb == "click" and (a["button"], a["count"]) != ("left", 1):
            raise ValueError("Only single taps are supported.")
        if cmd.verb == "type" and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 @._+,-]{0,127}", a["text"]):
            raise ValueError("Use simple ASCII test text only.")
        if cmd.verb == "press":
            keys = set(getattr(type(self.device), "keys", {"tab"}))
            if isinstance(self.device, Android):
                keys.add("escape")
            if len(a["keys"]) != 1 or a["keys"][0] not in keys:
                raise ValueError("Unsupported device key.")
        if cmd.verb == "wait" and not 0 <= a["ms"] <= 2000:
            raise ValueError("Wait up to 2000 ms.")
        return cmd

    async def execute(self, lines, guard=lambda: None):
        if not 1 <= len(lines) <= 5:
            raise ValueError("Use one to five commands.")
        if len(lines) > getattr(type(self.device), "limit", 5):
            raise ValueError("Use one command for this target.")
        commands = [self.parse(line) for line in lines]
        for cmd in commands:
            if (await self.gate.check(cmd)).action != "allow":
                raise ValueError(f"Freefall refused {cmd.verb}.")
        for cmd in commands:
            guard()
            a = cmd.args
            if cmd.verb == "click":
                self.device.tap(*self.point(a["x"], a["y"]))
            elif cmd.verb == "drag":
                self.device.swipe(*self.point(a["x1"], a["y1"]), *self.point(a["x2"], a["y2"]))
            elif cmd.verb == "scroll":
                x, y = a["x"], a["y"]
                if hasattr(type(self.device), "scroll"):
                    self.device.scroll(*self.point(x, y), a["dx"], a["dy"])
                else:
                    self.device.swipe(*self.point(x, y), *self.point(x - a["dx"], y - a["dy"]))
            elif cmd.verb == "type":
                self.device.type_text(a["text"])
            elif cmd.verb == "press":
                self.device.key(a["keys"][0])
            elif cmd.verb == "wait":
                await asyncio.sleep(a["ms"] / 1000)
