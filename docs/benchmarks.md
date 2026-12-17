# How we measured speed

## Browser comparison

On December 17, 2026 we used the same local HTML cart on the same Mac. Each trial began with the page showing Ready. Three clicks selected an item, added it and opened the cart. The cart required the correct order and showed “Cart - 1 item” at the end. All 18 trials passed. [Raw measurements](browser-times.csv).

| Method | Runs | Median | How the actions were sent |
| --- | ---: | ---: | --- |
| AI Little Helper batch | 6 | 149.595 ms | One `tap_screen` and one `tap_act` with three clicks |
| Computer Use | 6 | 309 ms | One script in the hidden in-app browser, two screenshots and three coordinate clicks |
| AI Little Helper single actions | 6 | 385.09 ms | One `tap_screen` and three separate `tap_act` calls, each returning an image |

The ratio of medians is 309 / 149.595 = **2.07×**, or 51.6% less time for the batch. A call per click took longer than Computer Use here. For unfamiliar screens the extra checks can be worth the time.

The clocks started before the initial screenshot. The helper used a real local stdio MCP client in Python, a 1024 × 768 headless Chrome page, a stale-frame check and a final status-color check inside the timer. Single-action runs also checked both intermediate colors. Batch and single runs alternated order. A second series ran in a 1280 × 720 hidden Computer Use tab. Its JavaScript timer stopped when the final screenshot arrived. We checked the accessibility text after each timed run. Both workflows used (180, 110), (180, 210) and (180, 310). We reset outside the timer.

There were no model calls, network page loads, connection setup or browser launches inside the timed sections. Browser configurations, bridge overhead and screenshot sizes differ. These numbers describe a small, stable UI with known coordinates. They cannot predict the speed of a conversation, a new website or a native app.

### Reproduce the comparison

Run `./setup --web` then `.venv/bin/python -IB scripts/bench_web.py` from this checkout. The [benchmark](../scripts/bench_web.py) uses a temporary checkout layout, localhost page and fresh profiles. It checks read-only access, typing, stale frames and revocation before printing the twelve helper times. It leaves your existing pairing alone.

For a separate Computer Use baseline, host the same fixture with the following command and open `http://127.0.0.1:8765/` in a hidden test tab. Time an initial screenshot, the three clicks above and a final screenshot in one script. Confirm the result, click Reset and verify Ready before each repeat. Take six measurements and average the two middle times after sorting. Stop the fixture with Ctrl+C.

```sh
.venv/bin/python -c 'from scripts.bench_web import Page, ThreadingHTTPServer; ThreadingHTTPServer(("127.0.0.1", 8765), Page).serve_forever()'
```

## Earlier prototype

On December 17, 2026, we compared a Freefall 0.3.0 prototype using Haiku 5.5 through OpenRouter with Computer Use in a chat session. We ran each workflow three times per target. All 18 timed trials reached the expected state. The [trial data](benchmark-times.csv) contains timings in milliseconds with no screenshots, device identifiers or site addresses.

### What shipped

AI Little Helper uses the same underlying [Freefall revision](https://github.com/walidboulanouar/freefall/tree/8fc22dd0255aebf05d1aa777dd2920ebdcdd472a) and mobile driver approach. The public MCP server lets your assistant choose the commands. The [optional Haiku CLI](commands.md#optional-haiku-suggestion) suggests **one** action for review. The benchmark prototype planned and executed **three** taps in one model turn. The numbers below measure that prototype. We have no equivalent end-to-end timing for the public MCP workflow.

### Three taps on a virtual phone

The offline test app had fixed buttons. The task was to select an item, add it to the cart and open the cart. The timer began with the initial screenshot and ended when the screen showed one item. We checked the app's status banner and button colors after each tap. Timing excluded boot, installation, device connection and resets.

| Device | Workflow | Run 1 | Run 2 | Run 3 | Median |
| --- | --- | ---: | ---: | ---: | ---: |
| iPhone SE · iOS 27 | Freefall + Haiku | 2.035 s | 1.408 s | 1.192 s | **1.408 s** |
| iPhone SE · iOS 27 | Computer Use | 3.763 s | 3.767 s | 3.313 s | **3.763 s** |
| Pixel 7 · API 36 | Freefall + Haiku | 2.280 s | 1.726 s | 1.728 s | **1.728 s** |
| Pixel 7 · API 36 | Computer Use | 3.962 s | 3.656 s | 3.526 s | **3.656 s** |

Both workflows used the same virtual devices in the background. Neither took control of the host desktop.

- **Freefall** ran first on each device. The prototype sent a masked device image to `anthropic/claude-haiku-5.5` through OpenRouter. The model chose the coordinates. The first run included the initial API connection and the next two reused it.
- **Computer Use** received a fresh image through a hidden browser view of the device. A chat response invoked a prepared sequence of three clicks. Each next button became available only after the preceding tap passed its screen check. Times include chat scheduling, tool calls and the browser bridge.

### Where the time went

| Device | Median time to first tap, Haiku | Median time to first tap, Computer Use | Median remaining time, Haiku | Median remaining time, Computer Use |
| --- | ---: | ---: | ---: | ---: |
| iOS | 0.953 s | 2.992 s | 0.455 s | 0.667 s |
| Android | 0.987 s | 2.978 s | 0.767 s | 0.672 s |

The biggest difference came before the first tap. On Android, Computer Use actually finished the remaining work 95 ms faster at the median. Each column is a separate median, so the parts need not sum to the median total.

**Does the key make it faster?** A key authenticates requests. The model, routing, number of decisions and client overhead all affect latency. In an earlier test using an existing ChatGPT sign-in through the Codex CLI, the Freefall prototype took 5.141 s on iOS and 5.728 s on Android. Computer Use in that earlier session took 5.132 s and 4.182 s respectively. Those medians cover three completed runs per method. An initial Android prompt was denied before any input. We clarified that the task was an offline demo before measuring. Those earlier runs are separate from the 18 linked above.

### Opening a known URL

This separate experiment used a hidden browser for both workflows. Each received the same test homepage URL. The prototype returned one validated navigation command from a text instruction and blank frame. The browser opened the URL, and we verified the address, homepage heading and search field. An access check had already warmed the cache.

| Workflow | Run 1 | Run 2 | Run 3 | Median total | Median navigation to ready |
| --- | ---: | ---: | ---: | ---: | ---: |
| Freefall + Haiku | 2.302 s | 1.530 s | 1.424 s | **1.530 s** | 0.476 s |
| Computer Use | 5.943 s | 3.083 s | 3.486 s | **3.486 s** | 0.492 s |

The total time ratio was 2.28×. Once navigation started, the median times differed by just 16 ms. This older URL test used a separate browser bridge. The current headless integration is measured above.

### Checking the prototype numbers

Group the [CSV](benchmark-times.csv) by platform and method. Take the middle of the three `total_ms` values. Divide the Computer Use median by the Haiku median to get the speedup. The percentage saved is the difference between medians divided by the Computer Use median. Round only the final result.

Three runs of a predictable task cannot establish typical speed or reliability on a new app. These measurements include model and tool overhead. Different assistants, network conditions and changing screens can change the result.
