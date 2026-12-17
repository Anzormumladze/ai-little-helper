"""Use the isolated environment and only the two source trees in this checkout."""

import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "src"), str(root / "vendor/freefall/src")]
from ai_little_helper.cli import main  # noqa: E402

main()
