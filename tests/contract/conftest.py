"""Consumer-side contract tests: `storefront` states what it needs from `catalogue`.

Each test describes one interaction, runs the real `CatalogueClient` against Pact's mock
server, and the pact file is written when the test ends. Several tests add to the same file.
"""

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from pact import Pact

CONSUMER = "storefront"
PROVIDER = "catalogue"
PACT_DIR = Path(__file__).resolve().parents[2] / "pacts"


@pytest.fixture(scope="session", autouse=True)
def _clean_pact_dir() -> None:
    """Start from no pact file, so a removed interaction cannot linger from an earlier run."""
    shutil.rmtree(PACT_DIR, ignore_errors=True)


@pytest.fixture
def pact() -> Iterator[Pact]:
    contract = Pact(CONSUMER, PROVIDER).with_specification("V4")
    yield contract
    contract.write_file(PACT_DIR)  # merges with what earlier tests wrote
