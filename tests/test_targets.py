import asyncio
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

from ai_little_helper import devices, haiku, mac, session, web


class TargetTests(unittest.TestCase):
    def test_only_an_http_address(self):
        for address in [
            "file:///tmp/a",
            "javascript:alert(1)",
            "data:text/plain,a",
            "https://",
            "https://test:secret@invalid.test",
            "http://a/ a",
            "https://user\\@invalid.test",
            "http://example.test:0",
            "http://example.test:70000",
            "chrome://settings",
        ]:
            with self.subTest(address=address), self.assertRaises(ValueError):
                web.validate_url(address)
        for address in ["http://127.0.0.1:3100/test?q=1", "https://example.test/path"]:
            web.validate_url(address)

    def test_mac_requires_specific_window(self):
        with patch.object(mac, "invoke", side_effect=AssertionError):
            for value in ("all", "0", "frontmost", "99\n", "-1", "display", "main", ""):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    mac.MacWindow(value)

    def test_mac_limits_and_identity(self):
        details = json.dumps(dict(width=800, height=600, identity="window-owner-size"))
        with patch.object(mac, "invoke", return_value=details) as cmd:
            target = devices.Surface(mac.MacWindow("12"))
            for lines in [
                ['type "hello"'],
                ["press tab"],
                ["click 30 50", "click 20 50"],
                ["drag 2 3 4 5"],
                ["scroll down"],
            ]:
                with self.subTest(lines=lines), self.assertRaises(ValueError):
                    asyncio.run(target.execute(lines))
            cmd.assert_called_once_with("info", "12")
            asyncio.run(target.execute(["click 30 50"]))
            cmd.assert_called_with("press", "12", "window-owner-size", "30", "50")

    def test_browser_reuses_existing_safety_checks(self):
        target = web.Browser(dict(identity="test", nonce="private"))
        with patch.object(target, "_send") as send:
            surface = devices.Surface(target)
            for line in ["press cmd+p", "scroll 1 2 3 5000", "click 1024 0", "open Terminal"]:
                with self.assertRaises(ValueError):
                    asyncio.run(surface.execute(["click 12 30", line]))
            send.assert_not_called()
            asyncio.run(surface.execute(["scroll down"]))
            self.assertEqual(send.call_args.args[0], "scroll")
            self.assertGreater(send.call_args.args[-1], 0)

    def test_capture_does_not_blank_web_toolbar(self):
        target = web.Browser(dict(identity="test", nonce="private"))
        target.capture = Mock(return_value=Image.new("RGB", target.native, "blue"))
        screen = session.capture(devices.Surface(target), "private")
        with Image.open(io.BytesIO(screen.png)) as im:
            self.assertEqual(im.getpixel((1, 1)), (0, 0, 255))

    def test_original_cli_and_key(self):
        with patch.dict(os.environ, {"TAPHARBOR_OPENROUTER_KEY": "sk-or-fake-test"}, clear=True):
            self.assertEqual(haiku.key(), "sk-or-fake-test")
            self.assertNotIn("TAPHARBOR_OPENROUTER_KEY", os.environ)
        for launcher in ["tap", "helper"]:
            output = subprocess.check_output([devices.ROOT / launcher, "connect", "other"], text=True)
            self.assertEqual(
                json.loads(output)["mcpServers"]["ai-little-helper"],
                {"command": str(devices.ROOT / "helper"), "args": ["serve"]},
            )

    def test_changed_window_is_rejected_before_capture(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(session, "STATE", Path(tmp)),
            patch.object(mac, "invoke") as invoke,
        ):
            invoke.side_effect = [
                json.dumps(dict(width=800, height=600, identity=id)) for id in ["first", "second"]
            ]
            session.pair("mac", "43", True)
            with self.assertRaisesRegex(RuntimeError, "Target changed"):
                asyncio.run(session.Session().use())
            self.assertEqual(invoke.call_count, 2)
