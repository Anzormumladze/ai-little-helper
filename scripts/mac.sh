#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -s)" = Darwin ]] || { echo "The window helper needs macOS 14+ and Swift 6." >&2; exit 1; }
mkdir -p .tools
swift build --package-path mac --scratch-path "$PWD/.tools/swift" -c release --jobs 3 --product WindowHelper
cp .tools/swift/release/WindowHelper .tools/WindowHelper
.tools/WindowHelper self-test
