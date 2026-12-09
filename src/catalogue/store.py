"""In-memory product store. Seeded on start; tests and provider states replace its content."""

from collections.abc import Iterable

from catalogue.models import Product

SEED_PRODUCTS: tuple[Product, ...] = (
    Product(
        id=1,
        sku="HAMMER-1",
        name="Claw hammer",
        category="hand-tools",
        price_cents=1250,
        currency="EUR",
        in_stock=True,
    ),
    Product(
        id=2,
        sku="SAW-2",
        name="Hand saw",
        category="hand-tools",
        price_cents=1899,
        currency="EUR",
        in_stock=True,
    ),
    Product(
        id=3,
        sku="DRILL-3",
        name="Cordless drill",
        category="power-tools",
        price_cents=7990,
        currency="EUR",
        in_stock=False,
    ),
    Product(
        id=4,
        sku="LEVEL-4",
        name="Spirit level",
        category="measuring",
        price_cents=950,
        currency="EUR",
        in_stock=True,
    ),
)


class ProductStore:
    def __init__(self, products: Iterable[Product] = SEED_PRODUCTS) -> None:
        self._products: dict[int, Product] = {}
        self.replace(products)

    def replace(self, products: Iterable[Product]) -> None:
        self._products = {product.id: product for product in products}

    def get(self, product_id: int) -> Product | None:
        return self._products.get(product_id)

    def list(self, limit: int) -> tuple[list[Product], int]:
        """Return the first `limit` products (by id) and the total number stored."""
        ordered = sorted(self._products.values(), key=lambda product: product.id)
        return ordered[:limit], len(ordered)
