"""The catalogue must still satisfy every pact its consumers have published.

Needs the broker (`docker compose up -d --wait`) with pacts already published
(`uv run python scripts/publish_pacts.py`). Run with `uv run pytest -m broker`.
Set `PACT_PUBLISH_VERIFICATION=1` to send the result to the broker.
"""

import os

import httpx
import pytest
from pactlib import BROKER, git_branch, git_version

from catalogue.app import create_app
from catalogue.store import ProductStore
from tests.provider.verification import verify_from_broker

pytestmark = pytest.mark.broker


@pytest.fixture(scope="module", autouse=True)
def _broker_is_up() -> None:
    try:
        httpx.get(f"{BROKER}/diagnostic/status/heartbeat", timeout=3).raise_for_status()
    except httpx.HTTPError:
        pytest.fail(f"No Pact Broker at {BROKER}. Start it: docker compose up -d --wait")


def test_catalogue_satisfies_every_consumer_pact() -> None:
    store = ProductStore()

    verify_from_broker(
        create_app(store),
        store,
        version=git_version(),
        branch=git_branch(),
        publish=os.environ.get("PACT_PUBLISH_VERIFICATION") == "1",
    )
