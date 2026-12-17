# TapHarbor

Test an iOS simulator or Android emulator from Claude Code, Codex or another local assistant **without taking over your desktop**.

> “Use TapHarbor to check that tapping Add shows one item in the cart. Show what changed and stop before checkout.”

Keep typing, moving your mouse or working in another window while the test runs. TapHarbor captures **only the paired virtual device**. With your permission, it sends taps and text directly to the device through AXe or ADB. Your desktop cursor, keyboard focus and active window stay where you left them.

Built on [Freefall](https://github.com/walidboulanouar/freefall), with a local MCP server and a [portable skill](skills/tapharbor/SKILL.md). [Get started](#your-first-five-minutes).

## How fast was it?

Our **Freefall + Haiku 5.5 prototype** completed a three-tap cart test in **1.41 seconds on iOS** and **1.73 seconds on Android**. It used an OpenRouter API key with paid credits and planned all three taps in one model turn.

| Test | Freefall + Haiku | Computer Use | Speedup | Time saved |
| --- | ---: | ---: | ---: | ---: |
| iPhone SE simulator · iOS 27 | 1.408 s | 3.763 s | **2.67×** | 62.6% |
| Pixel 7 emulator · Android API 36 | 1.728 s | 3.656 s | **2.12×** | 52.7% |

Each time is the median of three runs from the first screenshot to a verified one-item cart. Both methods ran in the background. Computer Use operated a hidden browser view of the same device. Most of the difference came **before the first tap**, when Haiku saved about two seconds on each platform.

**The public MCP tools use your assistant to plan actions.** Performance depends on the model and how many turns it takes.

In a separate [web experiment](docs/benchmarks.md#opening-a-known-url), opening a known URL took 1.530 s with the prototype and 3.486 s with Computer Use. TapHarbor currently supports mobile devices only.

[How we measured it](docs/benchmarks.md) · [All 18 trial timings](docs/benchmark-times.csv)

## Do I need an API key?

| What you want to do | What you need |
| --- | --- |
| Try the offline demo or send commands yourself | No model or API key. TapHarbor runs the commands locally. |
| Ask Claude Code, Codex or another assistant to test your app | A working assistant. It uses its own model access and usage limits. TapHarbor requires no additional key. |
| Ask Haiku directly with [`./tap haiku --share`](docs/commands.md#optional-haiku-suggestion) | An OpenRouter API key and available credits. This sends one screenshot and your goal, then suggests one tap or drag for you to review. |

Adding an OpenRouter key does **not** switch the MCP tools to Haiku or enable the prototype's automated three-tap flow.

## Your first five minutes

### 1. Get the project

Use a Mac for iOS. Android works through local SDK platform tools on macOS, with Linux support in preview. You need [Git](https://git-scm.com/downloads) and either [uv](https://docs.astral.sh/uv/getting-started/installation/) or [Python 3.12–3.14](https://www.python.org/downloads/). Keep the checkout in a private folder you control.

Run these lines in Terminal. You can clone the public repository without a GitHub account.

```sh
git clone https://github.com/Anzormumladze/tapharbor.git
cd tapharbor
./start
```

Already have the checkout? Open its folder in Terminal and run `./start`. Use a Git clone because the installer reads the pinned Freefall revision from Git.

### 2. Follow the prompts

- Choose **yes** for the iOS helper if you have an Apple silicon Mac with full Xcode and want iOS support. Otherwise press Return. You can add iOS later with `./setup --ios`.
- Wait for **PASS · Offline demo · 3 taps · Cart - 1 item**. This synthetic test runs inside TapHarbor. It needs no device, model account or paid API call.
- Choose **yes** to connect an assistant. Pick Codex, Claude Code or Other. The first two use the installed CLI to register a local server and link a skill in your user profile. Other prints configuration for an MCP client. Leave the checkout in place.
- Skip pairing until your test app is open. No permission is granted by skipping.

### 3. Check the assistant

Start a new chat in the connected assistant. Ask it to **“Run tap_demo and show me the result.”** Look for a picture with one item in the cart. If the tool is missing, see [connection help](docs/commands.md).

### 4. Try your app

Start your normal iOS simulator or Android emulator and open a disposable test build. Keep real personal data and payment methods off it. In the TapHarbor folder, run this command if you skipped pairing.

```sh
./tap pair
```

Select the device number. Start with **Read only**. Ask the assistant to **“Use TapHarbor to show the current screen. What can you verify?”** To test taps, run `./tap pair` again and choose **Control test device**. Try a reversible action such as switching tabs. The assistant should describe the resulting screen.

### 5. Disconnect the device

```sh
./tap unpair
```

This revokes the pairing and removes the last CLI screenshot. Pairing expires automatically after 30 minutes. Shut down any devices you started when you finish.

## How it works

| Component | Responsibility |
| --- | --- |
| Your assistant | Chooses what to test, reads the returned image and reports the outcome |
| TapHarbor | Checks the pairing, screenshot ID and command limits. Routes input only to the selected virtual device |
| [Freefall](https://github.com/walidboulanouar/freefall) | Parses commands, maps pixels and evaluates its safety rules |
| AXe or ADB | Reads the simulator or emulator screen and applies permitted actions |

A screen may contain sensitive content. Your chosen assistant receives the screenshot and may process it remotely. The local MCP server has no network listener. An optional [Haiku suggestion](docs/commands.md#optional-haiku-suggestion) sends one frame and your goal to OpenRouter only when you explicitly choose that CLI feature.

## Learn more

- [Connect other assistants, use the CLI, update or uninstall](docs/commands.md)
- [Security, privacy and limits](SECURITY.md)
- [Contributing and Freefall updates](CONTRIBUTING.md)
- [MIT license](LICENSE) · [Upstream credits](NOTICE.md)

This first release targets virtual mobile testing. Physical phones, desktop input and browser automation are outside this adapter.
