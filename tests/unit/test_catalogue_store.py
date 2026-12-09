from catalogue.models import Product
from catalogue.store import SEED_PRODUCTS, ProductStore


def _product(product_id: int) -> Product:
    return Product(
        id=product_id,
        sku=f"SKU-{product_id}",
        name=f"Product {product_id}",
        category="test",
        price_cents=100,
        currency="EUR",
        in_stock=True,
    )


def test_store_starts_with_the_seed() -> None:
    items, total = ProductStore().list(limit=100)

    assert items == sorted(SEED_PRODUCTS, key=lambda product: product.id)
    assert total == len(SEED_PRODUCTS)


def test_get_returns_none_for_an_unknown_id() -> None:
    assert ProductStore().get(9999) is None


def test_list_limits_items_but_reports_the_full_total() -> None:
    store = ProductStore([_product(3), _product(1), _product(2)])

    items, total = store.list(limit=2)

    assert [product.id for product in items] == [1, 2]
    assert total == 3


def test_replace_swaps_the_whole_content() -> None:
    store = ProductStore()

    store.replace([_product(42)])

    assert store.get(42) is not None
    assert store.get(1) is None
    assert store.list(limit=10)[1] == 1
