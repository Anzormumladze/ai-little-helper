# Contributing

TapHarbor is an independent integration of [Freefall](https://github.com/walidboulanouar/freefall). Keep the upstream source untouched in `vendor/freefall`. The original [MIT notice](licenses/Freefall-MIT.txt) travels with this project. See [NOTICE.md](NOTICE.md) for attribution.

## Local development

1. Clone the repository and run `./setup`. Add `--ios` only for simulator work.
2. Create a descriptive feature branch. Work in `src/tapharbor`, `skills` or the setup scripts.
3. Run `./scripts/test`. The suite uses fake devices, mocked model responses and a real MCP stdio client. It should work without a device or API key. Keep it offline after setup.
4. For adapter changes, verify a synthetic flow on a disposable virtual device. Check read-only behavior, stale frame rejection, the final screen and revocation. Avoid publishing device IDs, app images, credentials or employer-specific configuration.
5. Open a focused pull request with the test results. Include any changes to permissions or data handling prominently. Never submit changes directly from an unreviewed upstream checkout.

## Receiving Freefall improvements

Git tracks one exact upstream commit as a submodule. The initial version is [Freefall v0.3.0](https://github.com/walidboulanouar/freefall/tree/8fc22dd0255aebf05d1aa777dd2920ebdcdd472a). The checkout's gitlink is authoritative.

[Dependabot](https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories) checks the submodule and GitHub Actions weekly. It may propose a development commit. Review the actual upstream diff and release status before merging. No automatic merge or background install takes place.

For each proposed update, check the command parser, safety behavior, image handling, dependency hashes and license. Review upstream code **before** running the changed checkout locally. Require passing Python checks and rerun both live smoke tests if the device interface changes. Merge an accepted update in TapHarbor and ask users to pull and rerun setup. To roll back, revert the dependency update through review.

## Sending improvements back

Generic Freefall fixes belong in a separate clean Freefall checkout with a focused offline regression test. Check its [contribution guide](https://github.com/walidboulanouar/freefall/blob/main/CONTRIBUTING.md) and run the requested checks. Submit a focused change upstream from an appropriate public fork only when you are ready to share it. Freefall maintainers decide whether to adopt the change and currently port accepted outside changes with credit. A TapHarbor merge never publishes code to Freefall.

## Before making this repository public

Review the entire history for secrets and private data, confirm the license and dependency notices, review any open issues and workflow logs, and test the clone instructions with a new account. Change visibility only after the owner approves publication.
