"""Run every repo check: Ruff lint, Ruff format, and each script's self-check.

The same command runs locally and in CI (.github/workflows/check.yml), so both give the same answer.

    python tools/check.py

A self-check is any tracked Python file that accepts `--test`. Self-checks need only the standard
library and numpy; uv runs them in a fixed Python + numpy, so the result does not depend on the laptop.
Needs uv (https://docs.astral.sh/uv/). Exit code 0 means every check passed.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUFF = ["uvx", "ruff@0.17.6"]  # pinned: CI and every laptop must run the same rules
PYTHON = ["uv", "run", "--no-project", "--python", "3.12", "--with", "numpy==1.26.4", "python"]


def run(label, command):
    """Run one check from the repo root and print its result. Returns True when it passed."""
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False)
    passed = result.returncode == 0
    print(f"{'ok  ' if passed else 'FAIL'} {label}")
    if not passed:
        print((result.stdout + result.stderr).rstrip())
    return passed


def self_check_files():
    """Tracked Python files that define a `--test` option, outside the vendored MiroTalk code."""
    tracked = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout.split()
    return [
        path
        for path in tracked
        if not path.startswith("app/")
        and path != "tools/check.py"  # its own "--test" text would make it run itself
        and '"--test"' in (ROOT / path).read_text(encoding="utf-8")
    ]


def main():
    """Run all checks, print one line each, and exit 1 if any failed."""
    results = [
        run("ruff check", [*RUFF, "check", "."]),
        run("ruff format --check", [*RUFF, "format", "--check", "."]),
    ]
    for path in self_check_files():
        results.append(run(f"{path} --test", [*PYTHON, path, "--test"]))
    failed = results.count(False)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
