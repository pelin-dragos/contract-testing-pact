from collections.abc import Callable
from typing import Any

import httpx
import pytest

from storefront.client import CatalogueClient, CatalogueError, CatalogueProduct

PRODUCT: dict[str, Any] = {
    "id": 1,
    "sku": "HAMMER-1",
    "name": "Claw hammer",
    "category": "hand-tools",  # a field the storefront does not use
    "price_cents": 1250,
    "currency": "EUR",
    "in_stock": True,
}


def make_client(handler: Callable[[httpx.Request], httpx.Response]) -> CatalogueClient:
    return CatalogueClient(
        "http://catalogue.test/", client=httpx.Client(transport=httpx.MockTransport(handler))
    )


def test_get_product_reads_only_the_fields_it_needs() -> None:
    client = make_client(lambda _: httpx.Response(200, json=PRODUCT))

    assert client.get_product(1) == CatalogueProduct(
        id=1, sku="HAMMER-1", name="Claw hammer", price_cents=1250, currency="EUR"
    )


def test_get_product_ignores_fields_added_by_the_provider() -> None:
    client = make_client(lambda _: httpx.Response(200, json={**PRODUCT, "brand": "new field"}))

    assert client.get_product(1) is not None


def test_get_product_asks_the_right_url() -> None:
    seen: list[httpx.URL] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url)
        return httpx.Response(200, json=PRODUCT)

    make_client(handler).get_product(7)

    assert str(seen[0]) == "http://catalogue.test/products/7"


def test_get_product_returns_none_when_the_catalogue_says_404() -> None:
    error = {"error": {"code": "product_not_found", "message": "x"}}
    client = make_client(lambda _: httpx.Response(404, json=error))

    assert client.get_product(9999) is None


def test_get_product_fails_on_a_server_error() -> None:
    client = make_client(lambda _: httpx.Response(500))

    with pytest.raises(CatalogueError, match="500"):
        client.get_product(1)


def test_get_product_fails_when_a_needed_field_is_missing() -> None:
    renamed = {key: value for key, value in PRODUCT.items() if key != "price_cents"}
    client = make_client(lambda _: httpx.Response(200, json=renamed))

    with pytest.raises(CatalogueError, match="Unexpected product"):
        client.get_product(1)


def test_get_product_fails_when_a_field_has_the_wrong_type() -> None:
    client = make_client(lambda _: httpx.Response(200, json={**PRODUCT, "price_cents": "12.50"}))

    with pytest.raises(CatalogueError, match="Unexpected product"):
        client.get_product(1)


def test_get_product_fails_when_the_body_is_not_json() -> None:
    client = make_client(lambda _: httpx.Response(200, text="<html>oops</html>"))

    with pytest.raises(CatalogueError, match="not JSON"):
        client.get_product(1)


def test_get_product_fails_when_the_catalogue_is_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(CatalogueError, match="request failed"):
        make_client(handler).get_product(1)


def test_list_products_returns_every_item_and_sends_the_limit() -> None:
    seen: list[httpx.URL] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url)
        return httpx.Response(200, json={"items": [PRODUCT, {**PRODUCT, "id": 2}], "total": 2})

    products = make_client(handler).list_products(limit=5)

    assert [product.id for product in products] == [1, 2]
    assert seen[0].params["limit"] == "5"


def test_list_products_fails_on_a_server_error() -> None:
    with pytest.raises(CatalogueError, match="503"):
        make_client(lambda _: httpx.Response(503)).list_products()


def test_list_products_fails_when_items_are_missing() -> None:
    client = make_client(lambda _: httpx.Response(200, json={"products": []}))

    with pytest.raises(CatalogueError, match="Unexpected list"):
        client.list_products()
