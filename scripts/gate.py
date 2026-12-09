"""The deploy gate for one commit: do the storefront and the catalogue of this commit work together?

Asks the broker, then simulates the deploy: records both as deployed in `test` and checks the
environment gate. Nothing real is deployed; the decision is the point.

Run: uv run python scripts/gate.py   (after publishing pacts and the provider verification)
"""

from __future__ import annotations

import os
from pathlib import Path

from pactlib import (
    can_i_deploy,
    can_i_deploy_together,
    git_branch,
    git_version,
    record_deployment,
)

CONSUMER, PROVIDER, ENVIRONMENT = "storefront", "catalogue", "test"


def _ascii(text: str) -> str:
    """The CLI prints emoji, which a Windows console (cp1252) cannot show."""
    return text.strip().encode("ascii", "ignore").decode()


def _summary(lines: list[str]) -> None:
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with Path(target).open("a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")


def main() -> int:
    version, branch = git_version(), git_branch()
    together = can_i_deploy_together(CONSUMER, PROVIDER, version)
    print(_ascii(together.stdout))
    if together.returncode != 0:
        _summary(
            [
                "### Deploy gate: refused",
                f"`{CONSUMER}` and `{PROVIDER}` at `{version[:12]}` (branch `{branch}`) "
                "do not satisfy each other's contract.",
            ]
        )
        print("GATE REFUSED")
        return 1

    for name in (CONSUMER, PROVIDER):
        record_deployment(name, version, ENVIRONMENT)
    for name in (CONSUMER, PROVIDER):
        result = can_i_deploy(name, version, ENVIRONMENT)
        print(_ascii(result.stdout))
        if result.returncode != 0:
            print("GATE REFUSED")
            return 1

    _summary(
        [
            "### Deploy gate: accepted",
            f"`{CONSUMER}` and `{PROVIDER}` at `{version[:12]}` (branch `{branch}`) satisfy each "
            f"other's contract. Simulated deploy to `{ENVIRONMENT}`: recorded in the broker, "
            "nothing real deployed.",
        ]
    )
    print("GATE ACCEPTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
