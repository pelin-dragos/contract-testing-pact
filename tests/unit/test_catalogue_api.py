import pytest
from fastapi.testclient import TestClient

from catalogue.app import create_app
from catalogue.store import SEED_PRODUCTS


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_list_returns_every_seeded_product(client: TestClient) -> None:
    response = client.get("/products")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(SEED_PRODUCTS)
    assert [item["id"] for item in body["items"]] == [1, 2, 3, 4]


def test_list_honours_the_limit(client: TestClient) -> None:
    body = client.get("/products", params={"limit": 2}).json()

    assert len(body["items"]) == 2
    assert body["total"] == len(SEED_PRODUCTS)


def test_get_returns_the_documented_fields(client: TestClient) -> None:
    response = client.get("/products/1")

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "sku": "HAMMER-1",
        "name": "Claw hammer",
        "category": "hand-tools",
        "price_cents": 1250,
        "currency": "EUR",
        "in_stock": True,
    }


def test_a_missing_product_is_a_404_in_the_error_shape(client: TestClient) -> None:
    response = client.get("/products/9999")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "product_not_found", "message": "No product with id 9999"}
    }


@pytest.mark.parametrize(
    ("path", "params"),
    [
        ("/products/abc", {}),
        ("/products", {"limit": 0}),
        ("/products", {"limit": 101}),
        ("/products", {"limit": "many"}),
    ],
)
def test_invalid_input_is_a_400_in_the_error_shape(
    client: TestClient, path: str, params: dict[str, object]
) -> None:
    response = client.get(path, params=params)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "invalid_request"
    assert error["message"]


def test_an_unknown_route_is_a_404_in_the_error_shape(client: TestClient) -> None:
    response = client.get("/nothing-here")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_a_wrong_method_is_a_405_in_the_error_shape(client: TestClient) -> None:
    response = client.post("/products")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"
