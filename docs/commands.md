# Connection and command guide

## Pick an assistant

Run these commands from the TapHarbor checkout. The guided installer is `./start`. For automated installs use `./setup` or `./setup --ios` first.

| Client | Command | Effect |
| --- | --- | --- |
| Codex | `./tap connect codex` | Adds the stdio server using the Codex CLI and links `~/.agents/skills/tapharbor` |
| Claude Code | `./tap connect claude` | Adds a user-scoped stdio server and links `~/.claude/skills/tapharbor` |
| Other local MCP client | `./tap connect other` | Prints JSON with the correct absolute path. Merge the entry into the client's existing settings |
| Terminal-capable agent | `./tap --help` | Use the CLI with a pairing the owner has already approved |

MCP is the Model Context Protocol. The assistant starts a local process and exchanges tool requests over standard input and output. A hosted chat with no local tool connection cannot reach this process. Some clients require approval for new servers or a restart. Only trust an installation you have reviewed.

After connecting, start a new session and try **“Run tap_demo.”** Codex users can invoke `$tapharbor` and Claude Code users can invoke `/tapharbor`. If the server is present but the skill is unavailable, the four tools can be used directly.

| Tool | What it does |
| --- | --- |
| `tap_demo` | Returns a synthetic cart image without accessing a device |
| `tap_status` | Reports the target, time left and input permission |
| `tap_screen` | Returns the current device image and frame ID |
| `tap_act` | Requires control mode, a matching frame ID and one to five validated commands. Returns a new image |

Official references for [Codex MCP](https://developers.openai.com/codex/mcp), [Codex skills](https://developers.openai.com/codex/skills), [Claude Code MCP](https://code.claude.com/docs/en/mcp) and [Claude Code skills](https://code.claude.com/docs/en/skills).

## Manual testing

Use `./tap devices` to list virtual targets. Run `./tap pair` for a numbered menu. The equivalent noninteractive command is `./tap pair ios "$UDID"` or `./tap pair android "$SERIAL"` with your own device ID. Add `--control` only if input is intended. Re-pairing replaces the old selection.

```sh
./tap status
./tap look
```

Open the printed PNG path and copy the frame ID. Coordinates are pixels in that image, measured from the upper left. Replace FRAME with the ID and choose coordinates from the image. The following examples are alternatives. Each command that changes the screen returns a new frame ID.

```sh
./tap do FRAME 'click 210 440'
./tap do FRAME 'scroll down'
./tap do FRAME 'drag 200 700 200 300'
./tap do FRAME 'type "demo"'
./tap do FRAME 'press tab'
./tap do FRAME 'wait 350'
```

Prefer one action and inspect the result. For a predictable sequence you can pass up to five separately quoted commands. Every command is checked before the first is sent. The frame ID covers the start of a batch. Later actions in that batch do not get a fresh screenshot check. Waits are limited to two seconds each. Use plain ASCII sample text. The safety gate can decline actions even when the syntax is valid.

## Optional Haiku suggestion

Your assistant already provides the default reasoning. For a separate second opinion, pair a device and run `./tap look` to inspect the data. If you accept the data transfer and potential cost, run the following while the test screen is stable.

```sh
./tap haiku --share "Which tap opens the demo cart?"
```

Enter an [OpenRouter key](https://openrouter.ai/settings/keys) in the hidden terminal prompt. It is used in memory for one invocation. An existing secret manager can supply `TAPHARBOR_OPENROUTER_KEY` to that process instead. Keep keys out of chat, shell arguments, files and client settings.

This CLI command captures a fresh frame and sends it with your goal through Freefall's OpenRouter provider to `anthropic/claude-haiku-5.5`. It suggests a single tap or drag. Review the screenshot before deciding to execute the suggestion. This feature is separate from the MCP tools.

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| GitHub reports repository not found | Copy the public HTTPS clone URL from the [installation guide](../README.md) |
| Setup cannot create an environment | Install uv or Python 3.12–3.14 and rerun setup |
| No devices listed | Check that the test device has finished booting. For iOS, use full Xcode and run `./setup --ios`. For Android, check that `ANDROID_HOME` points to your SDK containing platform-tools |
| MCP tools missing | Restart the client. Run `codex mcp get tapharbor` or `claude mcp get tapharbor`. If the CLI is unavailable, use `./tap connect other` |
| Screen changed | Wait for motion to stop. Use a fresh screenshot. Continuous animation can prevent input |
| Session expired or emulator restarted | Verify the target and pair it again |
| Control denied | Recheck the intended test and permissions. Never bypass a refusal with desktop input |

## Update and remove

Use a trusted release or review the changes before updating. End the session and stop connected clients first. Run `git pull --ff-only` and repeat `./setup` (or `./setup --ios`). Reopen the client. The server and skills use the checkout directly.

To remove access, run `./tap unpair`. Remove just the registration you installed using `codex mcp remove tapharbor` or `claude mcp remove --scope user tapharbor`. For other clients, remove the matching configuration entry. Inspect the skill links with `ls -l`. Remove only links that point into this checkout using `unlink ~/.agents/skills/tapharbor` or `unlink ~/.claude/skills/tapharbor`. The checkout contains the isolated environment and optional AXe helper. You can remove the folder once you have saved any edits.
