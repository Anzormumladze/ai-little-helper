# Security and privacy

Use a dedicated simulator or emulator with synthetic accounts. A virtual device can still reach a real backend. A tap on a checkout screen can place an order.

## Boundaries

- Unpaired sessions can run the demo and report status. Pairing is a local CLI operation. No MCP tool can pair a device, change access, run a shell, open a URL, launch a desktop app or read arbitrary files.
- Select the target yourself. The CLI checks for an explicit booted iOS simulator or a local emulator serial with a virtual-device flag. Android uses the local ADB server, pins a transport ID and checks its boot ID. Trust your local SDK, tools, simulator services and ADB server. These checks cannot authenticate a malicious emulator.
- Pairing defaults to inspection. Control requires a deliberate selection. A pairing belongs to this checkout and is available to **all local clients using it**. It expires after 30 minutes. Run `./tap unpair` when you finish. An action already sent cannot be recalled.
- Matching frame IDs reduce stale input. The image can still change between capture and tap. For batches, the starting frame is checked once, and the pairing is checked before each command. Use single actions when the next screen is uncertain.
- Freefall's safety gate and TapHarbor's command restrictions can reject input. They cannot determine the business meaning of every pixel. Access covers the whole virtual device, including other apps that appear during a test.
- A local AI agent with independent shell, file or desktop permissions can use those separately. Configure its permissions and approval settings accordingly. TapHarbor does not sandbox the rest of the agent.

## Data handling

MCP runs over stdio. Screenshot tools send masked device images to the connected AI client, which may retain or upload them. Masking covers edge strips only. Assume all app content is visible. CLI screenshots replace `.state/latest.png`, and `./tap unpair` removes it. Expiration alone does not erase saved files. The iOS helper briefly uses a private temporary directory. Never type passwords, verification codes, private messages or payment information. Test strings can appear in process arguments or client history.

The optional `haiku --share` command sends a screenshot and goal to OpenRouter for model inference. Other commands do not call a hosted model themselves. TapHarbor does not collect analytics. Git, dependency downloads and client services use their own network connections.

## Install and report

Read the setup scripts and the pinned dependency revision before running code. Install only in a trusted directory. Python packages use pinned hashes. The iOS installer checks the upstream AXe archive against a fixed SHA-256 before extraction and signs the extracted binaries locally for simulator use. Ad hoc signing is not publisher verification. Avoid changing host accessibility permissions or disabling OS security settings.

Report vulnerabilities privately to the maintainer through GitHub's private vulnerability reporting feature when available. Otherwise request a private channel without posting exploit details. Never attach real credentials, screenshots or user data.
