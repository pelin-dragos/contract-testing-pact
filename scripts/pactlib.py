"""Shared helpers for the scripts that talk to the Pact Broker."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACTS = ROOT / "pacts"
BROKER = os.environ.get("BROKER_URL", f"http://127.0.0.1:{os.environ.get('BROKER_PORT', '19292')}")


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return result.stdout.strip()


def git_version() -> str:
    """The version published to the broker: the commit, marked when the tree has changes.

    `PACT_VERSION` overrides it (CI passes the commit it builds).
    """
    if "PACT_VERSION" in os.environ:
        return os.environ["PACT_VERSION"]
    commit = _git("rev-parse", "--short=12", "HEAD")
    return f"{commit}+dirty" if _git("status", "--porcelain") else commit


def git_branch() -> str:
    """The branch recorded with a version. `PACT_BRANCH` overrides it (CI on pull requests)."""
    return os.environ.get("PACT_BRANCH") or _git("branch", "--show-current") or "main"


def ensure_broker() -> None:
    """Start the local broker if it is not running; wait until it is healthy."""
    subprocess.run(
        ["docker", "compose", "up", "-d", "--wait"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )


def pact_cli(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run the Pact CLI that ships with `pact-python-cli`."""
    exe = shutil.which("pact", path=str(Path(sys.executable).parent))
    if exe is None:
        raise RuntimeError("pact CLI not found next to the Python interpreter")
    result = subprocess.run(
        [exe, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        cwd=ROOT,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"pact {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
    return result


def publish_pacts(directory: Path, version: str, branch: str) -> subprocess.CompletedProcess[str]:
    """Publish every pact file in `directory` as a consumer version on a branch."""
    return pact_cli(
        "broker",
        "publish",
        str(directory),
        "--broker-base-url",
        BROKER,
        "--consumer-app-version",
        version,
        "--branch",
        branch,
    )


def record_deployment(pacticipant: str, version: str, environment: str) -> None:
    """Tell the broker that this version now runs in the environment."""
    pact_cli(
        "broker",
        "record-deployment",
        "--broker-base-url",
        BROKER,
        "--pacticipant",
        pacticipant,
        "--version",
        version,
        "--environment",
        environment,
    )


def can_i_deploy(
    pacticipant: str, version: str, environment: str
) -> subprocess.CompletedProcess[str]:
    """Ask the broker whether this version is safe to deploy; exit code 0 means yes."""
    return pact_cli(
        "broker",
        "can-i-deploy",
        "--broker-base-url",
        BROKER,
        "--pacticipant",
        pacticipant,
        "--version",
        version,
        "--to-environment",
        environment,
        check=False,
    )


def can_i_deploy_together(
    consumer: str, provider: str, version: str
) -> subprocess.CompletedProcess[str]:
    """Ask whether these two pacticipants, both at `version`, work together (exit 0 means yes)."""
    return pact_cli(
        "broker",
        "can-i-deploy",
        "--broker-base-url",
        BROKER,
        "--pacticipant",
        consumer,
        "--version",
        version,
        "--pacticipant",
        provider,
        "--version",
        version,
        check=False,
    )
