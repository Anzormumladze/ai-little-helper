# Commands and setup

Run commands from your AI Little Helper checkout. `./start` is the guided installer. For automation, combine `./setup` with `--web`, `--ios`, `--mac`, `--codex` and `--claude` as needed. Android uses your existing platform tools. The demo needs no phone or model.

## Connect an assistant

| Command | Effect |
| --- | --- |
| `./helper connect codex` | Registers a user MCP server and links `~/.agents/skills/ai-little-helper` |
| `./helper connect claude` | Registers a user MCP server and links `~/.claude/skills/ai-little-helper` |
| `./helper connect other` | Prints JSON with the correct absolute path for a local stdio MCP client |
| `./helper --help` | Shows the terminal interface for assistants with shell access |

For a generic client, merge the printed entry into its existing MCP settings. The command is the absolute path to `helper` and the argument is `serve`. A remote chat needs a connection to a local client. No server port or public URL is provided.

Restart the assistant and ask it to run `tap_demo`. You can also invoke `$ai-little-helper` in Codex or `/ai-little-helper` in Claude Code. Check registration with `codex mcp get ai-little-helper` or `claude mcp get ai-little-helper` if the tools are missing. [Codex MCP](https://developers.openai.com/codex/mcp) · [Claude Code MCP](https://code.claude.com/docs/en/mcp)

## Headless browser

```sh
./setup --web
./helper web https://example.com --control
```

Replace the example with a site you trust. Remove `--control` for inspection only. Keep this terminal open while you work in chat or a second terminal. Press Ctrl+C to stop. Each session starts with a new profile. Your personal tabs, sign-ins and extensions stay separate.

Setup uses Playwright Core with installed Chrome on macOS when available. Otherwise it downloads Chromium into `.tools`. Linux requires a supported Chromium environment with sandboxing enabled. The browser accepts HTTP(S) addresses without embedded credentials. Use the final address after redirects. Cross-origin navigation, frames, popups, downloads and service workers are restricted, so some sites and sign-in flows will fail. Never disable the browser sandbox to work around a startup error.

## Virtual phones

Run `./setup --ios` for AXe on an Apple silicon Mac with full Xcode. Android requires a running local emulator and Android SDK platform tools. Set `ANDROID_HOME` to the SDK directory if necessary. Linux support for Android is in preview.

Open your test build. Run `./helper devices` and `./helper pair`, then choose the device and access level. For a known target use `./helper pair ios "$UDID"` or `./helper pair android "$SERIAL"`. Add `--control` only for input. Physical phones are unsupported.

## One Mac window · preview

Run `./setup --mac` with Swift 6 on macOS 14 or later. Use `./helper windows` to see the on-screen window numbers locally. If permission is missing, `./helper permissions` requests Screen Recording and Accessibility. Allow only what you need in System Settings → Privacy & Security. Screen Recording enables inspection. Accessibility is only needed to press controls.

```sh
./helper windows
./helper pair mac 123 --control
```

Replace 123 with the selected window number. Use a dedicated test window. Resizing, minimizing or relaunching it can require pairing again. The window must remain on screen. This mode supports a single `click` on an accessible button, checkbox, radio button, disclosure triangle or tab, or a `wait`. Custom controls, text entry and drags are unavailable in this preview. An unsupported action stops without a global input fallback.

## Inspect and act

```sh
./helper status
./helper look
```

Inspect the printed PNG locally. Use the frame ID and coordinates from that image. Examples below are alternatives. Every successful action returns a new image and ID.

```sh
./helper do FRAME 'click 210 440'
./helper do FRAME 'scroll down'
./helper do FRAME 'drag 200 700 200 300'
./helper do FRAME 'click 180 120' 'type "demo"'
./helper do FRAME 'press tab'
./helper do FRAME 'wait 350'
./helper unpair
```

On web and mobile, submit up to five simple, predictable commands together. All commands must pass Freefall and the target's restrictions before the first action. The frame is checked once at the start and the pairing is checked before each command. A runtime failure can leave earlier actions applied. Inspect the screen before retrying. For dynamic pages wait for a stable screen. Use plain ASCII test strings.

## Optional Haiku suggestion

For direct [Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview) suggestions, choose a provider once per checkout. This setting is independent of MCP, Codex and Claude Code. Existing installations keep OpenRouter until you select Anthropic.

### Sign in once with Anthropic

Already signed in with the official `ant` CLI? Run just `./helper provider anthropic`. It checks the active profile without opening a browser or sending an image. It never asks you to paste an access token.

For a first sign-in on macOS, run these lines in the checkout. Linux users can follow [Anthropic’s CLI quickstart](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart) to install `ant`, then run the second command.

```sh
brew install anthropics/tap/ant
./helper provider anthropic --login
```

Complete sign-in in your browser and choose the intended Claude Console workspace. You can also sign in separately with `ant auth login` and select Anthropic afterward. Use `./helper provider` to check your selection. The helper checks for a configured profile locally. This does not verify the balance or test a paid request.

The [Anthropic CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/authentication) manages credentials and refreshes. The helper uses the selected `ant` profile and excludes API key and bearer token environment variables from the subprocess. Changing the active profile can change the billed workspace. If needed, check `ant auth status` privately. To end that sign-in across tools, use `ant auth logout`. Switching the helper back to OpenRouter leaves the `ant` sign-in intact.

### Request one suggestion

With a paired target and a stable, non-sensitive screen, inspect the image first. Only run the last command when you approve sharing that target and the cost.

```sh
./helper provider
./helper look
./helper haiku --share "Which tap opens the demo cart?"
```

The last command captures a **fresh** image and sends it with your goal to the selected provider. It prints one validated click or drag for review. No input runs automatically. The target may reject a suggestion. Mac windows support only a click on a supported control.

### Choose OpenRouter

Run `./helper provider openrouter` to save that choice. Enter an [OpenRouter key](https://openrouter.ai/settings/keys) at the hidden prompt when you request a suggestion, or supply `AI_LITTLE_HELPER_OPENROUTER_KEY` to that command through a secret manager. Keep keys out of chat, arguments, files and MCP settings.

For one request only, pass `--provider anthropic` or `--provider openrouter` to `./helper haiku --share`. There is no automatic fallback between providers.

## Upgrading from TapHarbor

Keep your existing checkout in place. Stop old clients and run the following from that folder, provided the remote still points to the original public project.

```sh
./tap unpair
git remote set-url origin https://github.com/Anzormumladze/ai-little-helper.git
git pull --ff-only
./start
```

The old `./tap` launcher, `tap_*` tools and `TAPHARBOR_OPENROUTER_KEY` fallback still work. If you previously connected the old server, check `codex mcp get tapharbor` or `claude mcp get tapharbor` first. Remove only the matching old entry using `codex mcp remove tapharbor` or `claude mcp remove --scope user tapharbor`. Check the old `tapharbor` links under `~/.agents/skills` or `~/.claude/skills` and unlink only links pointing into this checkout. Connect again with the new name.

## Update or disconnect

End the active session with `./helper unpair`. To update, stop connected clients, review the changes, run `git pull --ff-only` and repeat setup with your chosen flags. For removal use `codex mcp remove ai-little-helper` or `claude mcp remove --scope user ai-little-helper`. Inspect the matching skill links above and unlink only those pointing to this checkout. Revoke any unneeded Mac permissions in System Settings.
