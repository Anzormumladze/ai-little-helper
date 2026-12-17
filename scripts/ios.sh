#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -s)" = Darwin && "$(uname -m)" = arm64 ]] || { echo "The iOS adapter needs an Apple silicon Mac." >&2; exit 1; }
xcrun --find simctl >/dev/null || { echo "Install Xcode and its iOS Simulator runtime first." >&2; exit 1; }
umask 077
mkdir -p .tools
dir=.tools/axe-2.3.0
digest=557bdd7b2b97e1f84ec316e45ab5614f00f37b43f20283a23a50173d039d6c8e
if [[ -x "$dir/axe" ]]; then
  (cd "$dir" && shasum -a 256 -c checksums && ./axe --version)
  exit
fi
tmp="$(mktemp -d .tools/axe.XXXXXXXX)"
trap 'rm -rf "$tmp"' EXIT
(
  cd "$tmp"
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 2 https://github.com/cameroncooke/AXe/releases/download/v2.3.0/AXe-macOS-homebrew-v2.3.0.tar.gz -o package.tar.gz
  echo "$digest  package.tar.gz" | shasum -a 256 -c -
  tar -xzf package.tar.gz
  rm package.tar.gz
  /usr/bin/codesign --force --sign - --timestamp=none Frameworks/{FBControlCore,FBSimulatorControl}.framework axe
  shasum -a 256 axe Frameworks/FBControlCore.framework/FBControlCore Frameworks/FBSimulatorControl.framework/FBSimulatorControl > checksums
  ./axe --version
)
mv "$tmp" "$dir"
