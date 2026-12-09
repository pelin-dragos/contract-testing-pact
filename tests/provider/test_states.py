import pytest

from catalogue.store import ProductStore
from tests.provider.states import STATES, apply_state


def test_every_state_leaves_the_store_in_a_defined_condition() -> None:
    for name in STATES:
        store = ProductStore([])

        apply_state(store, name)

        assert store.get(9999) is None
        assert store.list(limit=10)[1] >= 1


def test_an_unknown_state_is_an_error() -> None:
    with pytest.raises(ValueError, match="no provider state named 'nope'"):
        apply_state(ProductStore(), "nope")
