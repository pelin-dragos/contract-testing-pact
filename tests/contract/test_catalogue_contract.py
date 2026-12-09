"""What the storefront needs from the catalogue API.

Rules this file follows (and why):

- Only fields that `CatalogueClient` reads appear in a body. `category`, `in_stock` and `total`
  are in the real responses but the storefront ignores them, so the contract says nothing about
  them and the provider stays free to change them.
- Matchers describe the type or shape, not one exact value, so the provider is not tied to the
  example data.
- The 404 interaction has no body: the client only looks at the status code.
"""

from pact import Pact, match

from storefront.client import CatalogueClient, CatalogueProduct

PRODUCT_FIELDS = {
    "id": match.int(1),
    "sku": match.str("HAMMER-1"),
    "name": match.str("Claw hammer"),
    "price_cents": match.int(1250),
    "currency": match.regex("EUR", regex=r"^[A-Z]{3}$"),
}


def test_get_an_existing_product(pact: Pact) -> None:
    (
        pact.upon_receiving("a request for an existing product")
        .given("product 1 exists")
        .with_request("GET", "/products/1")
        .will_respond_with(200)
        .with_body(PRODUCT_FIELDS, content_type="application/json")
    )

    with pact.serve() as server:
        product = CatalogueClient(str(server.url)).get_product(1)

    assert product == CatalogueProduct(
        id=1, sku="HAMMER-1", name="Claw hammer", price_cents=1250, currency="EUR"
    )


def test_get_a_product_that_does_not_exist(pact: Pact) -> None:
    (
        pact.upon_receiving("a request for a product that does not exist")
        .given("product 9999 does not exist")
        .with_request("GET", "/products/9999")
        .will_respond_with(404)
    )

    with pact.serve() as server:
        product = CatalogueClient(str(server.url)).get_product(9999)

    assert product is None


def test_list_products_with_a_limit(pact: Pact) -> None:
    (
        pact.upon_receiving("a request for a limited list of products")
        .given("at least one product exists")
        .with_request("GET", "/products")
        .with_query_parameter("limit", "2")
        .will_respond_with(200)
        .with_body(
            {"items": match.each_like(PRODUCT_FIELDS, min=1)},
            content_type="application/json",
        )
    )

    with pact.serve() as server:
        products = CatalogueClient(str(server.url)).list_products(limit=2)

    # The mock server answers with one example item; the contract only requires "one or more".
    assert [product.sku for product in products] == ["HAMMER-1"]
