#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' && command -v npm >/dev/null ||
  { echo "Install Node.js 20+ with npm for headless browsing." >&2; exit 1; }
npm ci --prefix web --ignore-scripts --no-audit --no-fund
if [[ "$(uname -s)" = Darwin && -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]]; then
  echo "Using Chrome in headless mode with a temporary profile."
  exit 0
fi
export PLAYWRIGHT_BROWSERS_PATH="$PWD/.tools/browsers"
node web/node_modules/playwright-core/cli.js install --no-shell chromium
