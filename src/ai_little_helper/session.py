"""The terminal owns pairing. Local MCP clients can use an active pairing, never create one."""

import asyncio
import hashlib
import io
import json
import os
import secrets
import tempfile
import time
from contextlib import ExitStack
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from .devices import ROOT, Surface, connect

STATE = ROOT / ".state"
TTL = 30 * 60


def prepare(directory=None):
    directory = directory or STATE
    directory.mkdir(mode=0o700, exist_ok=True)
    if directory.is_symlink() or directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077:
        raise RuntimeError("Expected a private .state directory owned by the current user.")


def read(*, allow_expired=False):
    path = STATE / "pair.json"
    if not path.exists():
        raise RuntimeError("No target paired. Use ./helper web, or ./helper pair for a phone or Mac window.")
    prepare()
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise RuntimeError("Unsafe pairing file. Run ./helper unpair.")
    data = json.loads(path.read_text())
    if not allow_expired and not 0 < data["expires"] - time.time() <= TTL:
        raise RuntimeError("Session expired. Pair the target again.")
    return data


def status():
    try:
        data = read()
    except RuntimeError as exc:
        return str(exc)
    mode = "control" if data["control"] else "inspect only"
    return f"{data['platform']} {data['target']} · {mode} · {int(data['expires'] - time.time())} seconds remaining"


def pair(platform, target, control):
    prepare()
    with connect(platform, target) as session:
        data = dict(
            platform=platform,
            target=target,
            control=control,
            identity=session.device.identity,
            expires=time.time() + TTL,
            nonce=secrets.token_hex(16),
        )
    save_pair(data)
    return status()


def save_pair(data):
    prepare()
    with tempfile.NamedTemporaryFile("w", dir=STATE, delete=False) as out:
        json.dump(data, out)
    os.replace(out.name, STATE / "pair.json")
    (STATE / "latest.png").unlink(missing_ok=True)


def unpair():
    prepare()
    (STATE / "pair.json").unlink(missing_ok=True)
    (STATE / "latest.png").unlink(missing_ok=True)


@dataclass
class Screen:
    png: bytes
    frame: str
    width: int
    height: int

    def describe(self):
        return f"Frame {self.frame} · {self.width} x {self.height} pixels"


def capture(mobile, nonce):
    im = mobile.capture()
    width, height = im.size
    # Hide common status bar and gesture regions. This cannot redact the app's own content.
    if getattr(type(mobile.device), "mobile", True):
        im.paste("white", (0, 0, width, round(height * 0.045)))
        im.paste("white", (0, round(height * 0.975), width, height))
    out = io.BytesIO()
    im.save(out, format="PNG", compress_level=2)
    png = out.getvalue()
    digest = hashlib.sha256(nonce.encode() + png).hexdigest()[:24]
    return Screen(png, digest, width, height)


class Session:
    """Keep the AXe process warm while the client stays connected."""

    def __init__(self):
        self.stack = ExitStack()
        self.lock = asyncio.Lock()
        self.nonce = None

    def close(self):
        self.stack.close()
        self.nonce = None

    def attach(self, data):
        if self.nonce != data["nonce"]:
            self.close()
            if data["platform"] == "web":
                from .web import Browser

                m = Surface(Browser(data))
            else:
                m = self.stack.enter_context(connect(data["platform"], data["target"]))
            if m.device.identity != data["identity"]:
                self.close()
                raise RuntimeError("Target changed. Pair it again.")
            self.mobile = m
            self.nonce = data["nonce"]
        return self.mobile

    async def use(self, commands=None, frame=None):
        async with self.lock:
            try:
                data = read()
                if commands is not None and data["control"] is not True:
                    raise RuntimeError("Read-only session. The owner must enable control from the terminal.")
                m = self.attach(data)

                def guard():
                    if read() != data:
                        raise RuntimeError("Pairing changed. Request a fresh screen.")

                guard()
                if commands is not None:
                    if not frame or frame != capture(m, data["nonce"]).frame:
                        raise RuntimeError("Screen changed. Look again before acting.")
                    await m.execute(commands, guard)
                    await asyncio.sleep(0.05 if data["platform"] == "web" else 0.18)
                guard()
                screen = capture(m, data["nonce"])
                guard()
                return screen
            except Exception:
                self.close()
                raise


class Demo:
    """A deterministic test device, with no connection to the OS or a network."""

    native = units = (420, 540)

    def __init__(self):
        self.step = 0

    def capture(self):
        im = Image.new("RGB", self.native, "#f2f6fc")
        draw = ImageDraw.Draw(im)
        draw.text((30, 56), "AI Little Helper", font=ImageFont.load_default(32), fill="#132c46")
        draw.text(
            (30, 108),
            ["Ready", "Selected", "Added", "Cart - 1 item"][self.step],
            font=ImageFont.load_default(23),
            fill="#00735a",
        )
        for i, name in enumerate(["Select item", "Add to cart", "View cart"]):
            y = 200 + 110 * i
            draw.rounded_rectangle(
                (30, y - 38, 390, y + 38), 13, fill="#006b58" if self.step == i else "#435473"
            )
            draw.text((210, y), name, anchor="mm", font=ImageFont.load_default(24), fill="white")
        return im

    def tap(self, x, y):
        if self.step < 3 and 30 < x < 390 and abs(y - (200 + self.step * 110)) < 38:
            self.step += 1


async def demo():
    device = Demo()
    m = Surface(device)
    await m.execute(["click 210 200", "click 210 310", "click 210 420"])
    if device.step != 3:
        raise RuntimeError("Demo failed. Check the pinned version of Freefall.")
    return capture(m, "demo")
