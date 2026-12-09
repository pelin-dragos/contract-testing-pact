"""A consumer on a feature branch needs a field the provider does not have yet.

The order that keeps both teams unblocked: the provider adds first and deploys, then the consumer
that depends on it may deploy. See "Branch scenario" in `docs/breaking-changes.md`.
"""

from pathlib import Path

import httpx
import pytest
from pact import Pact, match
from pactlib import can_i_deploy, git_version, publish_pacts, record_deployment

from catalogue.app import create_app
from catalogue.store import ProductStore
from tests.changes.conftest import ENVIRONMENT
from tests.changes.mutations import add_stock_count
from tests.provider.verification import verify_from_broker

FEATURE_BRANCH = "feature/stock-count"


def _publish_feature_pact(directory: Path, version: str) -> None:
    pact = Pact("storefront", "catalogue").with_specification("V4")
    (
        pact.upon_receiving("a request for a product with its stock count")
        .given("product 1 exists")
        .with_request("GET", "/products/1")
        .will_respond_with(200)
        .with_body(
            {"id": match.int(1), "stock_count": match.int(5)}, content_type="application/json"
        )
    )
    with pact.serve() as server:
        httpx.get(str(server / "products/1")).raise_for_status()
    pact.write_file(directory)
    publish_pacts(directory, version, FEATURE_BRANCH)


def _verified(version: str, branch: str, *, with_stock_count: bool) -> bool:
    store = ProductStore()
    app = create_app(store)
    if with_stock_count:
        add_stock_count(app)
    try:
        verify_from_broker(app, store, version=version, branch=branch, publish=True)
    except RuntimeError:
        return False
    return True


@pytest.mark.broker
def test_provider_adds_first_then_the_consumer_may_deploy(
    consumer_version: str, tmp_path: Path
) -> None:
    feature = f"{git_version()}.stock-count"
    before, after = f"{git_version()}.before", f"{git_version()}.after"
    _publish_feature_pact(tmp_path, feature)

    # The catalogue now in `test` has never seen the feature pact.
    assert _verified(before, "main", with_stock_count=False)
    record_deployment("catalogue", before, ENVIRONMENT)
    assert can_i_deploy("storefront", feature, ENVIRONMENT).returncode != 0

    # Verified against the feature pact it fails, and the consumer stays blocked.
    assert not _verified(before, FEATURE_BRANCH, with_stock_count=False)
    assert can_i_deploy("storefront", feature, ENVIRONMENT).returncode != 0
    # ...while the catalogue's own main is untouched by the feature pact.
    assert can_i_deploy("catalogue", before, ENVIRONMENT).returncode == 0

    # The provider adds the field (a compatible change) and deploys it.
    assert _verified(after, FEATURE_BRANCH, with_stock_count=True)
    record_deployment("catalogue", after, ENVIRONMENT)

    assert can_i_deploy("storefront", feature, ENVIRONMENT).returncode == 0
