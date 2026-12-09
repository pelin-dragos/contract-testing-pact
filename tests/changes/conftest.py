"""Shared set-up for the tests that play changes against the broker.

Needs the broker (`docker compose up -d --wait`) with the storefront pact already published
(`uv run pytest tests/contract && uv run python scripts/publish_pacts.py`).
"""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
import pytest
from pactlib import BROKER, git_version, record_deployment

ENVIRONMENT = "test"
REPORT = Path(__file__).resolve().parents[2] / "reports" / "changes.json"


@pytest.fixture(scope="session")
def consumer_version() -> str:
    """The published storefront version, recorded as deployed in `test` (the gate's baseline)."""
    version = git_version()
    url = f"{BROKER}/pacts/provider/catalogue/consumer/storefront/version/{quote(version, safe='')}"
    try:
        found = httpx.get(url, timeout=5).status_code == 200
    except httpx.HTTPError:
        pytest.fail(f"No Pact Broker at {BROKER}. Start it: docker compose up -d --wait")
    if not found:
        pytest.fail(
            f"No storefront pact for version {version}. "
            "Run: uv run pytest tests/contract && uv run python scripts/publish_pacts.py"
        )
    record_deployment("storefront", version, ENVIRONMENT)
    return version


@pytest.fixture(scope="session")
def results() -> Iterator[list[dict[str, Any]]]:
    """Collects one row per planted change and writes `reports/changes.json` at the end."""
    rows: list[dict[str, Any]] = []
    yield rows
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
