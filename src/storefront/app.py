"""The storefront API: what a shop front end would call."""

from typing import Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from storefront.client import CatalogueClient, CatalogueError, CatalogueProduct


def format_price(price_cents: int, currency: str) -> str:
    """Show a price in minor units the way a customer reads it: 1250 EUR -> '12.50 EUR'."""
    return f"{price_cents // 100}.{price_cents % 100:02d} {currency}"


def _view(product: CatalogueProduct) -> dict[str, Any]:
    return {
        "id": product.id,
        "sku": product.sku,
        "title": product.name,
        "display_price": format_price(product.price_cents, product.currency),
    }


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def create_app(catalogue: CatalogueClient) -> FastAPI:
    app = FastAPI(title="storefront", version="1.0.0")

    @app.get("/shop/products")
    def list_products() -> Any:
        try:
            products = catalogue.list_products()
        except CatalogueError as error:
            return _error(502, "catalogue_unavailable", str(error))
        return {"items": [_view(product) for product in products]}

    @app.get("/shop/products/{product_id}")
    def get_product(product_id: int) -> Any:
        try:
            product = catalogue.get_product(product_id)
        except CatalogueError as error:
            return _error(502, "catalogue_unavailable", str(error))
        if product is None:
            return _error(404, "product_not_found", f"No product with id {product_id}")
        return _view(product)

    return app
