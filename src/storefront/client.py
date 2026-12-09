"""Client for the catalogue API.

It reads only the fields the storefront really uses. Everything else the catalogue sends is
ignored on purpose: the provider may add fields without breaking us, and the contract (stage 3)
will say exactly the same thing.
"""

from dataclasses import dataclass
from typing import Any

import httpx


class CatalogueError(Exception):
    """The catalogue could not be reached or did not answer as agreed."""


@dataclass(frozen=True)
class CatalogueProduct:
    id: int
    sku: str
    name: str
    price_cents: int
    currency: str


def _parse_product(body: Any) -> CatalogueProduct:
    try:
        return CatalogueProduct(
            id=int(body["id"]),
            sku=str(body["sku"]),
            name=str(body["name"]),
            price_cents=int(body["price_cents"]),
            currency=str(body["currency"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise CatalogueError(f"Unexpected product in catalogue response: {error!r}") from error


class CatalogueClient:
    def __init__(
        self, base_url: str, *, client: httpx.Client | None = None, timeout: float = 5.0
    ) -> None:
        self._client = client or httpx.Client(timeout=timeout)
        self._base_url = base_url.rstrip("/")

    def _get(self, path: str, **params: int) -> httpx.Response:
        try:
            return self._client.get(f"{self._base_url}{path}", params=params)
        except httpx.HTTPError as error:
            raise CatalogueError(f"Catalogue request failed: {error!r}") from error

    def get_product(self, product_id: int) -> CatalogueProduct | None:
        """Return the product, or None when the catalogue says it does not exist."""
        response = self._get(f"/products/{product_id}")
        if response.status_code == httpx.codes.NOT_FOUND:
            return None
        if response.status_code != httpx.codes.OK:
            raise CatalogueError(f"Catalogue answered {response.status_code}")
        return _parse_product(_json(response))

    def list_products(self, limit: int = 20) -> list[CatalogueProduct]:
        response = self._get("/products", limit=limit)
        if response.status_code != httpx.codes.OK:
            raise CatalogueError(f"Catalogue answered {response.status_code}")
        body = _json(response)
        try:
            items = body["items"]
        except (KeyError, TypeError) as error:
            raise CatalogueError(f"Unexpected list in catalogue response: {error!r}") from error
        return [_parse_product(item) for item in items]


def _json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError as error:
        raise CatalogueError("Catalogue answered with a body that is not JSON") from error
