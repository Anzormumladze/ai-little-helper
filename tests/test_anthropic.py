"""No ant installation, stored credentials, mobile device or network required."""

import asyncio
import base64
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from PIL import Image

from ai_little_helper import anthropic_cli as ant
from ai_little_helper import devices, haiku, session


class ProfileTests(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(haiku, "PREFERENCE", Path(root) / "private" / "haiku-provider"))
        self.enterContext(patch("shutil.which", return_value="/test/ant"))
        self.run_cli = self.enterContext(patch.object(subprocess, "run"))
        self.enterContext(patch("builtins.print"))

    def test_preference_has_no_credentials(self):
        self.assertEqual(haiku.selected(), "openrouter")
        self.run_cli.side_effect = [
            Mock(stdout=b"ant version 2.21.0\n"),
            Mock(stdout=b'{"credential":"profile","active_profile":"private name"}'),
        ]
        haiku.configure("anthropic")
        self.assertEqual(haiku.selected(), "anthropic")
        self.assertEqual(haiku.PREFERENCE.read_text(), "anthropic\n")
        self.assertEqual(haiku.PREFERENCE.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.run_cli.call_args.args[0], ["/test/ant", "auth", "status", "--format", "json"])
        haiku.configure("openrouter")
        self.assertEqual(haiku.selected(), "openrouter")

    def test_no_login_or_billing_fallback(self):
        for source in (None, "api_key", "auth_token"):
            self.run_cli.side_effect = [
                Mock(stdout=b"ant version 2.21.0"),
                Mock(stdout=json.dumps({"credential": source})),
            ]
            with self.assertRaisesRegex(RuntimeError, "auth login"):
                haiku.configure("anthropic")
            self.assertFalse(haiku.PREFERENCE.exists())
        with self.assertRaises(ValueError):
            haiku.configure("openrouter", login=True)
        haiku.PREFERENCE.parent.mkdir(mode=0o700)
        haiku.PREFERENCE.write_text("unknown")
        with self.assertRaises(RuntimeError):
            haiku.selected()

    def test_wrong_binary_never_sees_image(self):
        self.run_cli.return_value = Mock(stdout=b"Apache Ant(TM) version 1")
        with self.assertRaisesRegex(RuntimeError, "Anthropic"):
            ant.require_profile()
        self.run_cli.assert_called_once()

    def test_sensitive_env_is_not_inherited(self):
        with patch.dict(
            os.environ,
            {
                "ANTHROPIC_PROFILE": "qa",
                "ANTHROPIC_API_KEY": "secret",
                "ANTHROPIC_AUTH_TOKEN": "secret",
                "ANTHROPIC_BASE_URL": "https://example.invalid",
                "ANTHROPIC_CUSTOM_HEADERS": "secret",
                "AI_LITTLE_HELPER_OPENROUTER_KEY": "secret",
                "ANTHROPIC_LOG": "debug",
                "HTTPS_PROXY": "secret",
            },
            clear=True,
        ):
            self.assertEqual(ant.environment(), {"ANTHROPIC_PROFILE": "qa"})

    def test_login_requires_terminal_and_explicit_selection(self):
        with patch("os.isatty", return_value=False), self.assertRaises(RuntimeError):
            haiku.configure("anthropic", login=True)
        self.run_cli.assert_not_called()
        with patch("os.isatty", return_value=True):
            self.run_cli.side_effect = [
                Mock(stdout=b"ant version 2.21.0"),
                Mock(returncode=0),
                Mock(stdout=b"ant version 2.21.0"),
                Mock(stdout=b'{"credential":"profile"}'),
            ]
            haiku.configure("anthropic", login=True)
        self.assertEqual(self.run_cli.call_args_list[1].args[0][1:3], ["auth", "login"])

    def test_malformed_or_partial_output_is_rejected(self):
        for value in (
            b"bad response",
            b"null",
            b"{}",
            b'{"content":[]}',
            b'{"stop_reason":"max_tokens","content":[{"type":"text","text":"click 55 55"}]}',
            b'{"stop_reason":"end_turn","content":[{"type":"tool_use"}]}',
        ):
            with self.assertRaises(RuntimeError):
                ant.read_response(value)


class SuggestionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(patch.object(ant, "require_profile", return_value="/test/ant"))
        self.router_key = self.enterContext(patch.object(haiku, "key", side_effect=AssertionError))
        self.screen = await session.demo()
        self.process = Mock(returncode=0, communicate=AsyncMock())
        self.start = self.enterContext(
            patch.object(asyncio, "create_subprocess_exec", return_value=self.process)
        )

    async def test_single_stdin_request(self):
        self.process.communicate.return_value = (
            b'{"content":[{"type":"text","text":"click 25 100"}],"stop_reason":"end_turn"}',
            None,
        )
        goal = "@/private/example.txt"
        answer = await haiku.propose(self.screen, goal, provider="anthropic")
        self.assertEqual(answer, "click 25 100")
        self.start.assert_awaited_once()
        self.assertEqual(
            self.start.call_args.args,
            (
                "/test/ant",
                "messages",
                "create",
                "--format",
                "json",
                "--base-url",
                "https://api.anthropic.com",
            ),
        )
        body = json.loads(self.process.communicate.call_args.args[0])
        self.assertEqual(body["model"], "claude-haiku-5-5")
        self.assertEqual(body["max_tokens"], 50)
        self.assertEqual(body.get("thinking"), {"type": "disabled"})
        self.assertNotIn("stream", body)
        image, text = body["messages"][0]["content"]
        self.assertEqual(text["text"], "Goal: " + goal)
        with Image.open(io.BytesIO(base64.b64decode(image["source"]["data"]))) as frame:
            self.assertEqual(frame.size, (self.screen.width, self.screen.height))
        self.router_key.assert_not_called()

    async def test_no_fallback_or_error_body_leak(self):
        self.process.returncode = 1
        self.process.communicate.return_value = (b"private body", None)
        with self.assertRaises(RuntimeError) as failed:
            await haiku.propose(self.screen, "test", provider="anthropic")
        self.assertNotIn("private body", str(failed.exception))
        self.router_key.assert_not_called()
        self.start.assert_awaited_once()

    async def test_same_output_guard_for_both_providers(self):
        for line in ("click 1 2\npress tab", "click 5000 1", "STOP", "open Safari"):
            with patch.object(ant, "suggest", return_value=line), self.assertRaises(RuntimeError):
                await haiku.propose(self.screen, "test", provider="anthropic")

    async def test_cancel_does_not_leave_cli_running(self):
        self.process.returncode = None
        self.process.wait = AsyncMock()
        self.process.communicate.side_effect = TimeoutError
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            await haiku.propose(self.screen, "test", provider="anthropic")
        self.process.kill.assert_called_once()
        self.process.wait.assert_awaited_once()

    def test_no_sharing_without_consent(self):
        result = subprocess.run(
            [devices.ROOT / "helper", "haiku", "--provider", "anthropic", "test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--share", result.stderr)
        self.assertIn("Anthropic", result.stderr)
