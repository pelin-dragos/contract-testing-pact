"""Publish the pacts written by the consumer contract tests to the broker.

Run: uv run pytest tests/contract && uv run python scripts/publish_pacts.py
"""

from __future__ import annotations

import sys

from pactlib import BROKER, PACTS, ensure_broker, git_branch, git_version, pact_cli


def main() -> int:
    files = sorted(PACTS.glob("*.json"))
    if not files:
        print(f"No pacts in {PACTS}. Run the consumer contract tests first.", file=sys.stderr)
        return 1
    ensure_broker()
    version, branch = git_version(), git_branch()
    result = pact_cli(
        "broker",
        "publish",
        str(PACTS),
        "--broker-base-url",
        BROKER,
        "--consumer-app-version",
        version,
        "--branch",
        branch,
    )
    # The CLI prints emoji, which a Windows console (cp1252) cannot show.
    print(result.stdout.strip().encode("ascii", "ignore").decode())
    print(f"Published {len(files)} pact file(s) as version {version} on branch {branch}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
