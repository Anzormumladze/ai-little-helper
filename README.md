# AI Little Helper

Let **Codex, Claude Code or another MCP assistant** work in a fresh browser, a virtual phone or one Mac window while you keep using your computer.

> “Use AI Little Helper to search for a blue backpack on the paired site. Show me the first three results and stop before adding anything to the cart.”

You choose what the assistant can see. Sessions start read-only unless you enable control, expire after 30 minutes and can be stopped at any time. There is no global mouse or keyboard driver. Built on [Freefall](https://github.com/walidboulanouar/freefall).

[Quick start](#quick-start) · [Speed tests](#how-fast-was-it) · [Commands](docs/commands.md) · [Security](SECURITY.md) · [Upgrading from TapHarbor](docs/commands.md#upgrading-from-tapharbor)

## Quick start

### 1. Install

On macOS or Linux, install Git and either [uv](https://docs.astral.sh/uv/getting-started/installation/) or Python 3.12–3.14. For the browser, install [Node.js 20+ with npm](https://nodejs.org/). Have your assistant's CLI installed if you want automatic registration.

```sh
git clone https://github.com/Anzormumladze/ai-little-helper.git
cd ai-little-helper
./start
```

For device or browser setup, pick a target, then **Codex**, **Claude Code** or **Other**. The wizard installs the selected tools, tests the connection offline and offers to pair a target. Other prints configuration for a local [MCP client](docs/commands.md#connect-an-assistant). Leave the folder in place.

Already know what you need? From the checkout, this one command installs browser support and registers both assistants. Omit the flag for any client you don't use.

```sh
./setup --web --codex --claude
```

### 2. Choose where it can work

If you already started a session in the wizard, skip to step 3. Otherwise pick one row. The commands below give **read-only** access. Use test data and check the [privacy boundaries](SECURITY.md) before sharing a screen.

| Target | Setup once | Start a session |
| --- | --- | --- |
| Website | `./setup --web` | `./helper web https://example.com`. Keep that terminal open. |
| iOS simulator | `./setup --ios` on an Apple silicon Mac with Xcode | Start your simulator and run `./helper pair`. |
| Android emulator | `./setup` and your Android SDK platform tools | Start your emulator and run `./helper pair`. |
| Mac window · preview | `./setup --mac` on macOS 14+ with Swift 6 | Run `./helper windows` and then `./helper pair mac ID` using the window number. |

To allow input, add `--control` to the web or Mac command, or choose **Control test device** in the phone menu. The browser uses a temporary profile and stays on the chosen origin. Mac mode supports inspecting a window and pressing standard accessible buttons, checkboxes, tabs and similar controls. It needs macOS privacy permissions and may not work with custom interfaces.

### 3. Ask your assistant

Open a new chat after installation. Try **“Use AI Little Helper. Check the paired target, describe what you see and stop.”** If you skipped pairing, ask it to run `tap_demo` to test the connection.

For a test site with control enabled, try **“Find the search box, type demo and verify what appeared. Don't submit.”**

### 4. Stop

Run `./helper unpair` from this folder. For the browser you can also press Ctrl+C in the terminal running the session. Unpairing clears the last CLI screenshot. It does not close a mobile app or Mac window.

## How fast was it?

**2.07× faster than Computer Use on a three-click browser task** when the assistant could send all three clicks together. The test started on a loaded local page, selected an item, added it to the cart and opened the cart. Each method completed six runs.

| Workflow | Median time |
| --- | ---: |
| AI Little Helper · one batch over MCP | **150 ms** |
| Computer Use · three clicks in one hidden-browser script | 309 ms |
| AI Little Helper · three separate MCP actions | 385 ms |

Both tools used prepared coordinates. These timings include screenshots and input, exclude startup and AI thinking time, and use different browser engines or configurations. **Separate calls were slower here.** Use a batch for predictable steps. Inspect each new screen when the next action depends on what appears.

[Method and limitations](docs/benchmarks.md#browser-comparison) · [18 browser measurements](docs/browser-times.csv) · [Run the MCP benchmark](scripts/bench_web.py)

### Earlier mobile prototype

Our Freefall + Haiku 5.5 prototype planned three taps in one paid OpenRouter call. The figures below include model or chat time. The current assistant chooses its own actions, so its timing will vary.

| Target | Prototype | Computer Use | Speedup |
| --- | ---: | ---: | ---: |
| iPhone SE simulator · iOS 27 | 1.408 s | 3.763 s | 2.67× |
| Pixel 7 emulator · Android API 36 | 1.728 s | 3.656 s | 2.12× |

[Earlier mobile and web experiments](docs/benchmarks.md#earlier-prototype) · [18 prototype measurements](docs/benchmark-times.csv)

## Do I need an API key?

- **Codex, Claude Code and other MCP clients** use their existing model access and usage limits. AI Little Helper needs no additional key. Screenshots reach your connected assistant.
- **Offline demo and direct commands** run locally without a model.
- **Optional Haiku suggestions** can use your [Claude Console sign-in](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/authentication) or an OpenRouter key. Both use paid API credits. The helper only sends a screenshot and goal when you use `haiku --share`.

### Already signed in with `ant`?

Run `./helper provider anthropic` once in this checkout. AI Little Helper reuses your active profile without asking for a token. Check it with `./helper provider`. No screenshot is shared during setup.

New to `ant`? Choose option 6 in `./start` or follow [the sign-in guide](docs/commands.md#optional-haiku-suggestion). To return to OpenRouter, run `./helper provider openrouter`.

## How it works

The local MCP server exposes four tools. `tap_status` checks the target, `tap_screen` captures it, `tap_act` validates the frame and commands and returns a new image, and `tap_demo` tests an offline cart. A [portable skill](skills/ai-little-helper/SKILL.md) teaches the assistant to reuse results and batch up to five predictable actions on web and mobile.

Freefall supplies command parsing, coordinate mapping, safety checks and the optional model adapter. AI Little Helper adds target pairing and the browser, mobile and window integrations. [Upstream credits](NOTICE.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
