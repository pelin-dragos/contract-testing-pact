from collections.abc import Callable

import httpx
import pytest
from fastapi.testclient import TestClient

from storefront.app import create_app, format_price
from storefront.client import CatalogueClient

PRODUCT = {
    "id": 1,
    "sku": "HAMMER-1",
    "name": "Claw hammer",
    "price_cents": 1250,
    "currency": "EUR",
}


def shop(handler: Callable[[httpx.Request], httpx.Response]) -> TestClient:
    catalogue = CatalogueClient(
        "http://catalogue.test", client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    return TestClient(create_app(catalogue))


@pytest.mark.parametrize(
    ("price_cents", "expected"),
    [(1250, "12.50 EUR"), (5, "0.05 EUR"), (0, "0.00 EUR"), (100000, "1000.00 EUR")],
)
def test_format_price(price_cents: int, expected: str) -> None:
    assert format_price(price_cents, "EUR") == expected


def test_a_product_is_shown_with_a_display_price() -> None:
    response = shop(lambda _: httpx.Response(200, json=PRODUCT)).get("/shop/products/1")

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "sku": "HAMMER-1",
        "title": "Claw hammer",
        "display_price": "12.50 EUR",
    }


def test_the_list_shows_every_product() -> None:
    client = shop(lambda _: httpx.Response(200, json={"items": [PRODUCT], "total": 1}))

    body = client.get("/shop/products").json()

    assert [item["display_price"] for item in body["items"]] == ["12.50 EUR"]


def test_an_unknown_product_is_a_404() -> None:
    client = shop(lambda _: httpx.Response(404, json={"error": {"code": "x", "message": "y"}}))

    response = client.get("/shop/products/9999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "product_not_found"


def test_a_failing_catalogue_is_a_502_for_a_single_product() -> None:
    response = shop(lambda _: httpx.Response(500)).get("/shop/products/1")

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "catalogue_unavailable"


def test_a_failing_catalogue_is_a_502_for_the_list() -> None:
    response = shop(lambda _: httpx.Response(500)).get("/shop/products")

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "catalogue_unavailable"
