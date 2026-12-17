# Security and privacy

Pair only a site, virtual phone or Mac window you are comfortable sharing with your AI client. Use test data. A click in any mode can change a real account or place an order.

## Who controls a session?

- The owner starts a session locally. It defaults to inspection. Input requires an explicit choice. MCP exposes no tool to pair, extend a session, enable control, start an app, read files, execute arbitrary code or send global input.
- A pairing belongs to this checkout and is available to **all clients using it**. Use only trusted clients. Do not run competing agents against the same target. Each new pairing replaces the last one. Sessions expire after 30 minutes. Run `./helper unpair` to revoke access. Actions already sent cannot be recalled.
- The frame ID covers the current image and pairing. The target may change between capture and input. For batches, the initial frame is checked once and permission is checked before every action. The safety rules cannot infer the business effect of a button. Inspect after uncertain transitions and never blindly retry.
- Other shell, network or desktop permissions held by your assistant remain independent. Limit them in your client settings. Any local process operating as your user can read or change files you own.

## Targets

**Web** uses a temporary headless [Playwright browser context](https://playwright.dev/docs/api/class-browsercontext) and a private Unix socket. No open debugging port or personal browser profile is used. The browser restricts top-level navigation to the initial HTTP(S) origin and stops on an unexpected origin. It closes extra pages and blocks downloads and service workers. Sites can still run scripts, send requests, load outside resources and follow redirects. The origin check is not a network firewall. Open only trusted pages. Keep credentials and tokens out of URLs. The URL can appear in terminal history or process arguments.

**Mac preview** uses a [ScreenCaptureKit](https://developer.apple.com/documentation/screencapturekit) window filter. It checks the window ID, process ID, process launch time and size. Input requires a matching accessible window and an allowed control. It uses the app's Accessibility press action without a global input fallback. A target app may change focus, display private content or open other windows in response. OS permissions can be broader than the app's checks. Inspect the code before granting them and revoke unneeded access. Window titles from `./helper windows` are printed locally.

**Mobile** supports a specific booted iOS simulator or a local Android emulator. The Android driver checks the emulator flag, transport and boot ID. Trust your local SDK and services. A malicious emulator can fake its identity. The pairing covers the whole virtual device, including any other app that appears. The iOS helper briefly uses a private temporary directory.

## What leaves the machine?

MCP runs over stdio. Screenshots reach the connected client, which may retain or upload them. Only mobile status and gesture strips are masked. Assume all visible app, browser and window content can be shared. Never type credentials, verification codes, sensitive records or payment details. Typed text may appear in process arguments and logs. Local CLI screenshots replace `.state/latest.png`. Unpairing removes that file. Expiry alone may leave files on disk.

The optional `haiku --share` CLI captures a fresh screenshot and sends it with your goal to your selected paid provider, Anthropic or OpenRouter. There is no automatic failover. No other helper command requests hosted AI inference.

The provider file in `.state` stores only the provider name. The Anthropic integration uses the official `ant` CLI on your PATH. Trust that executable and its active profile. AI Little Helper never reads the OAuth token. It passes image data and the goal to `ant messages create` over stdin, fixes the API endpoint to `https://api.anthropic.com` and omits API key, proxy, custom header and endpoint overrides from the child environment. The original goal can still appear in your shell history. Switching providers or unpairing does not sign you out of `ant`.

There is no product telemetry. Dependencies, websites, apps and AI clients use their own network connections.

## Installation and reporting

Install in a trusted directory. Review changes before updating. Python packages use pinned hashes, npm uses a lockfile, and browser binaries come from your system or Playwright's download service. The optional AXe installer checks the archive SHA-256 and signs the extracted binaries locally for simulator use. Local signing does not verify the publisher.

Report vulnerabilities privately through GitHub's private vulnerability reporting feature when available. Otherwise request a private channel without posting exploit details. Never attach credentials, real screenshots or personal data.
