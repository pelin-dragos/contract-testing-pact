"""Provider states: the data the catalogue must hold before each consumer interaction is replayed.

The consumer names a state in `given(...)`. The provider owns what that name means. The states
set up the in-memory store directly, so the API has no test-only endpoint that could reach
production.
"""

from collections.abc import Callable

from catalogue.store import SEED_PRODUCTS, ProductStore

STATES: dict[str, Callable[[ProductStore], None]] = {
    "product 1 exists": lambda store: store.replace(SEED_PRODUCTS),
    "product 9999 does not exist": lambda store: store.replace(
        product for product in SEED_PRODUCTS if product.id != 9999
    ),
    "at least one product exists": lambda store: store.replace(SEED_PRODUCTS),
}


def apply_state(store: ProductStore, state: str) -> None:
    """Put the store in the named state. An unknown name is an error, never a silent pass."""
    try:
        setup = STATES[state]
    except KeyError:
        raise ValueError(f"The catalogue has no provider state named {state!r}") from None
    setup(store)
