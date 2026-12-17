"""The owner holds the browser open. MCP and short CLI calls share its private socket."""

import contextlib
import io
import json
import secrets
import select
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

from . import session
from .devices import ROOT, tool_env


def validate_url(url):
    if not url.isascii() or not url.isprintable() or "\\" in url or " " in url:
        raise ValueError("Use a percent-encoded HTTP(S) URL.")
    address = urlsplit(url)
    if address.scheme not in {"http", "https"} or not address.hostname or "@" in address.netloc:
        raise ValueError("Enter an HTTP(S) URL without embedded credentials.")
    if address.port == 0:
        raise ValueError("Invalid port.")


def start(url, control):
    validate_url(url)
    node = shutil.which("node")
    if not node or not (ROOT / "web/node_modules/playwright-core").is_dir():
        raise RuntimeError("Run ./setup --web first. Requires Node.js 20+ and npm.")
    session.prepare()
    nonce = secrets.token_hex(16)
    expires = time.time() + session.TTL
    env = dict(tool_env(), PLAYWRIGHT_BROWSERS_PATH=str(ROOT / ".tools/browsers"))
    with tempfile.TemporaryDirectory(prefix="ailh-", dir="/tmp") as directory:
        path = str(Path(directory) / "page.sock")
        options = dict(
            url=url,
            control=control,
            socket=path,
            nonce=nonce,
            expires=expires,
            state=str(session.STATE / "pair.json"),
        )
        with subprocess.Popen(
            [node, ROOT / "web/browser.mjs"],
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
        ) as proc:
            try:
                proc.stdin.write(json.dumps(options) + "\n")
                proc.stdin.flush()
                ready = select.select([proc.stdout], [], [], 40)[0]
                if not ready or not (line := proc.stdout.readline()):
                    raise RuntimeError(
                        "Browser unavailable. Check ./setup --web, browser sandbox and site redirects."
                    )
                origin = json.loads(line)
                data = dict(
                    platform="web",
                    target=origin,
                    control=control,
                    identity=path,
                    nonce=nonce,
                    expires=expires,
                )
                session.save_pair(data)
                proc.stdin.write("paired\n")
                proc.stdin.flush()
                print(session.status(), flush=True)
                print(
                    "Browser ready. Keep this terminal open. Ctrl+C or ./helper unpair to close.", flush=True
                )
                if proc.wait():
                    raise RuntimeError("Browser stopped. Check the website and paired origin.")
            except KeyboardInterrupt:
                pass
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                with contextlib.suppress(RuntimeError, FileNotFoundError):
                    if session.read(allow_expired=True)["nonce"] == nonce:
                        session.unpair()


class Browser:
    native = units = (1024, 768)
    mobile = False
    keys = {"tab", "escape", "enter", "backspace", "up", "down", "left", "right"}

    def __init__(self, data):
        self.identity = data["identity"]
        self.nonce = data["nonce"]

    def _send(self, action, *args):
        request = dict(id=self.nonce, action=action, args=args)
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(9)
            client.connect(self.identity)
            client.sendall(json.dumps(request).encode())
            client.shutdown(socket.SHUT_WR)
            with client.makefile("rb") as incoming:
                result = incoming.read(4_000_000)
        if not result or (action != "capture" and result != b"OK"):
            raise RuntimeError("Browser action refused. Inspect the paired page again.")
        return result

    def capture(self):
        return Image.open(io.BytesIO(self._send("capture")), formats=["PNG"])

    def tap(self, x, y):
        self._send("click", x, y)

    def swipe(self, x, y, u, v):
        self._send("drag", x, y, u, v)

    def scroll(self, x, y, dx, dy):
        self._send("scroll", x, y, dx, dy)

    def type_text(self, text):
        self._send("type", text)

    def key(self, key):
        self._send("press", key)
