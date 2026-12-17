"""Local headless test, MCP transport included. Never uses an existing pairing or a hosted model."""

import asyncio
import base64
import csv
import io
import re
import shutil
import statistics
import sys
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PAGE = b"""<!doctype html><meta charset="utf-8"><title>Local cart</title>
<style>
body{margin:0;font:20px system-ui;background:white}
button,input{position:absolute;left:60px;width:260px;height:60px;font:inherit}
#status{width:400px;height:50px;background:#123456;color:white}
</style><div id="status">Ready</div>
<button style="top:80px" onclick="advance(0)">Select item</button>
<button style="top:180px" onclick="advance(1)">Add to cart</button>
<button style="top:280px" onclick="advance(2)">View cart</button>
<button style="top:380px" onclick="render(0)">Reset</button>
<input style="top:480px" aria-label="Search" oninput="this.style.background=this.value==='demo'?'#66cc33':'white'">
<script>
let step=0;
function render(n){
  step=n;
  let bar=document.getElementById('status');
  bar.textContent=['Ready','Selected','Added','Cart - 1 item'][n];
  bar.style.background=['#123456','#345678','#56789a','#00735a'][n];
}
function advance(n){if(n===step)render(n+1)}
</script>"""
TAPS = ["click 180 110", "click 180 210", "click 180 310"]
COLORS = [(18, 52, 86), (52, 86, 120), (86, 120, 154), (0, 115, 90)]


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


@asynccontextmanager
async def opened(helper, url, control):
    proc = await asyncio.create_subprocess_exec(
        str(helper), "web", url, *(["--control"] if control else []), stdout=asyncio.subprocess.PIPE
    )
    try:
        ready = await asyncio.wait_for(proc.stdout.readline(), 45)
        if not ready.startswith(b"web "):
            raise RuntimeError("Headless session failed. Check ./setup --web and OS sandbox support.")
        yield
    finally:
        if proc.returncode is None:
            unpair = await asyncio.create_subprocess_exec(
                str(helper), "unpair", stdout=asyncio.subprocess.DEVNULL
            )
            await unpair.wait()
            try:
                await asyncio.wait_for(proc.wait(), 6)
            except TimeoutError:
                proc.terminate()
                await proc.wait()
                raise


def image(response):
    if response.isError:
        raise RuntimeError(response.content[0].text)
    raw = base64.b64decode(response.content[1].data)
    with Image.open(io.BytesIO(raw)) as im:
        assert im.size == (1024, 768)
        return im.convert("RGB")


def frame(response):
    if response.isError:
        raise RuntimeError(response.content[0].text)
    return re.search(r"Frame ([a-f0-9]+)", response.content[0].text)[1]


async def bench(helper, url):
    params = StdioServerParameters(command=str(helper), args=["serve"])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
        await client.initialize()

        async def act(before, *lines):
            return await client.call_tool("tap_act", {"frame": frame(before), "commands": list(lines)})

        async with opened(helper, url, False):
            first = await client.call_tool("tap_screen")
            assert image(first).getpixel((380, 10)) == COLORS[0]
            assert (await act(first, TAPS[0])).isError
        assert (await client.call_tool("tap_screen")).isError
        async with opened(helper, url, True):
            before = await client.call_tool("tap_screen")
            assert (await act(first, TAPS[0])).isError
            assert (await act(before, TAPS[0], "open Terminal")).isError
            typed = await act(before, "click 100 510", 'type "demo"')
            assert image(typed).getpixel((270, 510)) == (102, 204, 51)
            assert (await act(before, TAPS[0])).isError
        async with opened(helper, url, True):
            current = await client.call_tool("tap_screen")
            runs = []
            for i in range(6):
                for mode in ["batch", "single"] if i % 2 == 0 else ["single", "batch"]:
                    assert image(current).getpixel((380, 10)) == COLORS[0]
                    started = time.perf_counter()
                    current = await client.call_tool("tap_screen")
                    if mode == "single":
                        for n, line in enumerate(TAPS, 1):
                            current = await act(current, line)
                            assert image(current).getpixel((380, 10)) == COLORS[n]
                    else:
                        current = await act(current, *TAPS)
                        assert image(current).getpixel((380, 10)) == COLORS[3]
                    ms = round(1000 * (time.perf_counter() - started), 2)
                    runs.append((i + 1, mode, ms))
                    current = await act(current, "click 180 410")
            return runs


def main():
    with tempfile.TemporaryDirectory() as t, ThreadingHTTPServer(("127.0.0.1", 0), Page) as site:
        root = Path(t)
        for name in [".venv", ".tools", "web", "vendor"]:
            (root / name).symlink_to(ROOT / name, target_is_directory=True)
        for part in ["scripts", "src"]:
            shutil.copytree(ROOT / part, root / part)
        helper = root / "helper"
        shutil.copy(ROOT / "helper", helper)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        try:
            runs = asyncio.run(bench(helper, f"http://127.0.0.1:{site.server_port}/"))
        finally:
            site.shutdown()
        assert not (root / ".state/pair.json").exists()
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("round", "mode", "total_ms"))
    out.writerows(runs)
    for mode in ("batch", "single"):
        median = statistics.median(row[2] for row in runs if row[1] == mode)
        print(f"{mode} median {median:.2f} ms", file=sys.stderr)


if __name__ == "__main__":
    main()
