# Acknowledgements

AI Little Helper is an independent computer use integration built on [Freefall](https://github.com/walidboulanouar/freefall) by the Freefall contributors. The upstream project supplies the command parser, coordinate mapping, safety decisions, image utilities and optional OpenRouter adapter and macOS Accessibility helpers. The [Freefall MIT notice](licenses/Freefall-MIT.txt) is preserved. Freefall stays in its own Git repository. The gitlink in this checkout identifies the exact revision.

AI Little Helper provides the virtual device drivers, browser and Mac window adapters, pairing, session checks, terminal interface, MCP tools, demo and assistant skill. It is independent of the upstream maintainers and makes no claim of endorsement.

The optional iOS setup downloads [AXe](https://github.com/cameroncooke/AXe/releases/tag/v2.3.0) from its publisher. Android uses the platform tools from the user's Android SDK. Neither binary is distributed in this repository. Follow their publishers' licenses and terms. Python packages retain their own licenses.

The optional browser integration uses [Playwright Core](https://github.com/microsoft/playwright) under Apache-2.0 and a separately installed browser. The optional macOS window helper links the FreefallClient library from the same pinned checkout. No browser or compiled window helper is checked in.
