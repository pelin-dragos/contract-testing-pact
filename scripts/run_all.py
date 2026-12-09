"""The whole proof with one command: broker, consumer contracts, provider verification, deploy gate,
planted changes, contract matrix.

Run: uv run python scripts/run_all.py            everything (about one minute)
     uv run python scripts/run_all.py --fast     without the 20 planted changes (about 20 seconds)
     uv run python scripts/run_all.py down       remove the broker

The exit code is not zero if any step fails.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

from pactlib import ROOT, ensure_broker

PYTHON = sys.executable


def run(title: str, *command: str, env: dict[str, str] | None = None) -> bool:
    print(f"\n== {title}", flush=True)
    started = time.monotonic()
    result = subprocess.run(
        [PYTHON, *command], cwd=ROOT, check=False, env={**os.environ, **(env or {})}
    )
    ok = result.returncode == 0
    print(f"-- {'ok' if ok else 'FAILED'} in {time.monotonic() - started:.1f} s", flush=True)
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("command", nargs="?", choices=["down"], help="`down` removes the broker")
    parser.add_argument("--fast", action="store_true", help="skip the planted changes")
    args = parser.parse_args()

    if args.command == "down":
        return subprocess.run(
            ["docker", "compose", "down", "-v"],
            cwd=ROOT,
            check=False,
        ).returncode

    print("== Pact Broker (docker compose)", flush=True)
    ensure_broker()

    steps = [
        ("Consumer: the storefront writes its pact", ["-m", "pytest", "tests/contract", "-q"], {}),
        ("Publish the pact to the broker", ["scripts/publish_pacts.py"], {}),
        (
            "Provider: the catalogue verifies the pact and publishes the result",
            ["-m", "pytest", "-m", "broker", "tests/provider", "-q"],
            {"PACT_PUBLISH_VERIFICATION": "1"},
        ),
        ("Gate: can both services of this commit be deployed together?", ["scripts/gate.py"], {}),
    ]
    if not args.fast:
        steps.append(
            (
                "Planted changes: each accepted or refused as docs/breaking-changes.md says",
                ["-m", "pytest", "-m", "broker", "tests/changes", "-q"],
                {},
            )
        )
    steps.append(("Contract matrix", ["scripts/export_matrix.py"], {}))

    for title, command, env in steps:
        if not run(title, *command, env=env):
            print(f"\nSTOPPED at: {title}", file=sys.stderr)
            return 1
    print(
        "\nAll steps passed. Matrix: reports/matrix/index.html. Remove the broker with: "
        "uv run python scripts/run_all.py down"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
