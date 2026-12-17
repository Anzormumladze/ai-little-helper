"""Offline boundaries plus a real stdio handshake. No boot, host input or paid calls."""

import asyncio
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock, patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image

from ai_little_helper import devices, haiku, session
from ai_little_helper.integrations import connect_agent


class GuardTests(unittest.TestCase):
    def test_never_accept_a_host_or_physical_identifier(self):
        with patch.object(devices, "run", side_effect=AssertionError):
            for name in ["booted", "Mac", "localhost", "12345678", "a" * 40, "emulator-5554"]:
                with self.subTest(name=name), self.assertRaises(ValueError):
                    devices.require_simulator(name)
            for name in ["", "usb:1", "mac", "192.168.1.1:5555", "emulator-5554; id", "emulator-5554 -d"]:
                with self.subTest(name=name), self.assertRaises(ValueError):
                    devices.Android(name)

    def test_booted_ios_only(self):
        udid = "00000000-1234-1234-1234-000000000001"
        record = {"udid": udid, "state": "Shutdown", "name": "Phone"}
        data = {"devices": {"com.apple.CoreSimulator.SimRuntime.iOS-27-0": [record]}}
        with patch.object(devices, "run", side_effect=lambda *_: json.dumps(data)):
            with self.assertRaises(ValueError):
                devices.require_simulator(udid)
            record["state"] = "Booted"
            devices.require_simulator(udid)

    def test_android_requires_emulator_and_pins_transport(self):
        with patch.object(devices, "adb_path", return_value="/test/adb"), patch.object(devices, "run") as run:
            line = b"emulator-5554 device model:test transport_id:7\n"
            run.side_effect = [line, line, b"0\n"]
            with self.assertRaisesRegex(ValueError, "verified"):
                devices.Android("emulator-5554")
            self.assertEqual(run.call_args.args[-5:], ("-t", "7", "shell", "getprop", "ro.kernel.qemu"))

    def test_android_rejects_changed_transport(self):
        with patch.object(
            devices, "android_list", side_effect=[[("emulator-5554", "7")], [("emulator-5554", "8")]]
        ):
            with self.assertRaisesRegex(RuntimeError, "changed"):
                devices.Android("emulator-5554")

    def test_android_maps_first_frame_without_a_probe_or_reusing_stale_pixels(self):
        def png(size, color):
            out = io.BytesIO()
            Image.new("RGB", size, color).save(out, "PNG")
            return out.getvalue()

        with (
            patch.object(devices, "android_transport", return_value="7"),
            patch.object(devices.Android, "check_identity", return_value="7/boot"),
            patch.object(devices.Android, "adb") as adb,
        ):
            adb.side_effect = [png((800, 1600), "red"), png((800, 1600), "blue"), png((1600, 800), "red")]
            surface = devices.Surface(devices.Android("emulator-5554"))
            with self.assertRaisesRegex(RuntimeError, "screenshot"):
                surface.parse("click 20 20")
            adb.assert_not_called()
            self.assertEqual(surface.capture().getpixel((0, 0)), (255, 0, 0))
            adb.assert_called_once_with("exec-out", "screencap", "-p")
            self.assertEqual(surface.point(256, 512), (400, 800))
            self.assertEqual(surface.capture().getpixel((0, 0)), (0, 0, 255))
            with self.assertRaisesRegex(RuntimeError, "Display changed"):
                surface.capture()
            self.assertEqual(adb.call_count, 3)

    def test_no_invalid_batch_partial_input(self):
        dev = Mock(native=(750, 1334), units=(375, 667))
        mobile = devices.Surface(dev)
        for bad in [
            "open Safari",
            "press cmd+q",
            "click 576 1",
            "click -1 2",
            "click 1 2 right",
            "type hello;id",
            "type --file file",
            'type "x\\nclick 30 40"',
            "click 1 2\npress home",
            "press home",
            "press delete",
            "copy 2 2 10 10",
            "wait 9000",
            "drag 5 6 7 2000",
            'type "QA test"',
        ]:
            with self.subTest(line=bad), self.assertRaises(ValueError):
                asyncio.run(mobile.execute(["click 300 300", bad]))
        with self.assertRaises(ValueError):
            asyncio.run(mobile.execute(["click 15 15"] * 6))
        dev.tap.assert_not_called()

    def test_mapping(self):
        dev = Mock(native=(750, 1334), units=(375, 667))
        m = devices.Surface(dev)
        asyncio.run(m.execute(["click 288 384", "scroll down", 'type "demo"', "press tab"]))
        dev.tap.assert_called_once_with(187, 250)
        dev.swipe.assert_called_once()
        dev.type_text.assert_called_once_with("demo")
        dev.key.assert_called_once_with("tab")

    def test_display_changed(self):
        dev = Mock(native=(750, 1334), units=(375, 667))
        dev.capture.return_value = Image.new("RGB", (1334, 750))
        with self.assertRaises(RuntimeError):
            devices.Surface(dev).capture()

    def test_scrubs_tool_env(self):
        with patch.dict(
            os.environ,
            {"AI_LITTLE_HELPER_OPENROUTER_KEY": "test", "ADB_SERVER_SOCKET": "other", "GH_TOKEN": "test"},
        ):
            self.assertFalse(
                {"AI_LITTLE_HELPER_OPENROUTER_KEY", "GH_TOKEN", "ADB_SERVER_SOCKET"}
                & devices.tool_env().keys()
            )

    def test_keep_unrelated_skill(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(Path, "home", return_value=Path(temp)),
            patch("shutil.which", return_value="/bin/unknown"),
        ):
            p = Path(temp) / ".agents/skills/ai-little-helper"
            p.mkdir(parents=True)
            with self.assertRaisesRegex(RuntimeError, "Existing skill"):
                connect_agent("codex")
            self.assertFalse(p.is_symlink())

    def test_sharing_requires_explicit_flag(self):
        result = subprocess.run(
            [devices.ROOT / "helper", "haiku", "Select item"], capture_output=True, text=True, check=False
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--share", result.stderr)


class SessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(session, "STATE", Path(temp.name)))
        self.device = session.Demo()
        self.device.identity = "virtual"
        self.enterContext(
            patch.object(session, "connect", side_effect=lambda *_: nullcontext(devices.Surface(self.device)))
        )
        self.client = session.Session()
        self.addCleanup(self.client.close)

    async def test_readonly_and_revoke(self):
        session.pair("ios", "virtual", False)
        self.assertEqual((session.STATE / "pair.json").stat().st_mode & 0o777, 0o600)
        before = await self.client.use()
        with self.assertRaisesRegex(RuntimeError, "Read-only"):
            await self.client.use(["click 210 200"], before.frame)
        session.unpair()
        with self.assertRaisesRegex(RuntimeError, "No target"):
            await self.client.use()
        self.assertEqual(self.device.step, 0)

    async def test_expiry(self):
        session.pair("ios", "virtual", True)
        with patch("time.time", return_value=session.read()["expires"] + 1):
            with self.assertRaisesRegex(RuntimeError, "expired"):
                await self.client.use()

    async def test_repair_invalidates_frame(self):
        session.pair("ios", "virtual", True)
        before = await self.client.use()
        session.pair("ios", "virtual", True)
        with self.assertRaisesRegex(RuntimeError, "Screen changed"):
            await self.client.use(["click 210 200"], before.frame)
        self.assertEqual(self.device.step, 0)

    async def test_act_and_reject_stale_frame(self):
        session.pair("ios", "virtual", True)
        before = await self.client.use()
        after = await self.client.use(["click 210 200"], before.frame)
        self.assertNotEqual(before.frame, after.frame)
        with self.assertRaisesRegex(RuntimeError, "Screen changed"):
            await self.client.use(["click 210 310"], before.frame)
        self.assertEqual(self.device.step, 1)

    async def test_optional_haiku(self):
        frame = await session.demo()
        for value in ["click 99 160", "open Safari", "click 0 1\npress home", "click 600 2", "STOP"]:

            async def fake(*args, reply=value, **kwargs):
                yield reply

            with (
                patch.object(haiku, "key", return_value="mock"),
                patch.object(haiku.OpenRouterProvider, "stream", fake),
            ):
                if value == "click 99 160":
                    self.assertEqual(await haiku.propose(frame, "Test"), value)
                else:
                    with self.assertRaises(RuntimeError):
                        await haiku.propose(frame, "Test")

    async def test_live_stdio_demo(self):
        params = StdioServerParameters(command=str(devices.ROOT / "helper"), args=["serve"])
        async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
            await client.initialize()
            tools = {t.name for t in (await client.list_tools()).tools}
            self.assertEqual(tools, {"tap_act", "tap_screen", "tap_demo", "tap_status"})
            result = await client.call_tool("tap_demo")
            self.assertFalse(result.isError)
            self.assertEqual([x.type for x in result.content], ["text", "image"])
            self.assertIn("1 item", result.content[0].text)
