"""Planted changes to the catalogue API, applied to the real app without touching its code.

Each change rewrites what the running catalogue answers (or adds a route). The expected outcome
of each one is written in `docs/breaking-changes.md`; this module only knows how to make the change.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, Literal

from fastapi import FastAPI, Request, Response

Kind = Literal["baseline", "compatible", "breaking", "known gap"]


@dataclass(frozen=True)
class Reply:
    status: int
    body: Any
    content_type: str = "application/json"


Rewrite = Callable[[str, dict[str, str], Reply], Reply]


def rewrite(app: FastAPI, fn: Rewrite) -> None:
    """Let `fn` change every response (it sees the path, the query and the reply)."""

    @app.middleware("http")
    async def _rewrite(request: Request, call_next: Callable[[Request], Any]) -> Response:
        response = await call_next(request)
        raw = b"".join(
            [
                chunk if isinstance(chunk, bytes) else chunk.encode()
                async for chunk in response.body_iterator
            ]
        )
        original = Reply(response.status_code, json.loads(raw) if raw else None)
        changed = fn(request.url.path, dict(request.query_params), original)
        return Response(
            content=json.dumps(changed.body),
            status_code=changed.status,
            media_type=changed.content_type,
        )


def _products(reply: Reply) -> list[dict[str, Any]]:
    """The product objects in a successful reply: one, or all items of a list."""
    body = reply.body
    if reply.status != 200 or not isinstance(body, dict):
        return []
    if isinstance(body.get("items"), list):
        return list(body["items"])
    return [body] if "id" in body else []


def _edit_products(fn: Callable[[dict[str, Any]], None]) -> Rewrite:
    def apply(_path: str, _query: dict[str, str], reply: Reply) -> Reply:
        for product in _products(reply):
            fn(product)
        return reply

    return apply


def _rename(old: str, new: str) -> Callable[[dict[str, Any]], None]:
    return lambda product: product.__setitem__(new, product.pop(old))


@dataclass(frozen=True)
class Change:
    id: str
    kind: Kind
    title: str
    apply: Callable[[FastAPI], None]

    @property
    def expected_accepted(self) -> bool:
        return self.kind != "breaking"


def _noop(_: FastAPI) -> None:
    return None


def _on(fn: Rewrite) -> Callable[[FastAPI], None]:
    return lambda app: rewrite(app, fn)


def _add_categories_route(app: FastAPI) -> None:
    @app.get("/categories")
    def categories() -> list[str]:
        return ["hand-tools", "power-tools", "measuring"]


def _flat_404(_path: str, _query: dict[str, str], reply: Reply) -> Reply:
    if reply.status == 404 and isinstance(reply.body, dict) and "error" in reply.body:
        return replace(reply, body={"message": reply.body["error"]["message"]})
    return reply


def _drop_total(_path: str, _query: dict[str, str], reply: Reply) -> Reply:
    if isinstance(reply.body, dict):
        reply.body.pop("total", None)
    return reply


def _gone_instead_of_404(_path: str, _query: dict[str, str], reply: Reply) -> Reply:
    return replace(reply, status=410) if reply.status == 404 else reply


def _rename_list_key(_path: str, _query: dict[str, str], reply: Reply) -> Reply:
    if isinstance(reply.body, dict) and "items" in reply.body:
        reply.body["products"] = reply.body.pop("items")
    return reply


def _wrap_single_product(path: str, _query: dict[str, str], reply: Reply) -> Reply:
    if reply.status == 200 and re.fullmatch(r"/products/\d+", path):
        return replace(reply, body={"data": reply.body})
    return reply


def _move_product_route(path: str, _query: dict[str, str], reply: Reply) -> Reply:
    if re.fullmatch(r"/products/\d+", path):
        return Reply(404, {"error": {"code": "not_found", "message": "Moved to /items"}})
    return reply


def _reject_limit(path: str, query: dict[str, str], reply: Reply) -> Reply:
    if path == "/products" and "limit" in query:
        return Reply(400, {"error": {"code": "invalid_request", "message": "Unknown: limit"}})
    return reply


def _plain_text(_path: str, _query: dict[str, str], reply: Reply) -> Reply:
    return replace(reply, content_type="text/plain")


def _empty_list(_path: str, _query: dict[str, str], reply: Reply) -> Reply:
    if isinstance(reply.body, dict) and "items" in reply.body:
        reply.body["items"] = []
    return reply


def _drop_ignored_fields(product: dict[str, Any]) -> None:
    del product["category"], product["in_stock"]


def _drop_sku(product: dict[str, Any]) -> None:
    del product["sku"]


def _change_values(product: dict[str, Any]) -> None:
    product["name"] = f"{product['name']} (renamed)"
    product["price_cents"] += 1


def _string_price(product: dict[str, Any]) -> None:
    product["price_cents"] = str(product["price_cents"])


def _string_id(product: dict[str, Any]) -> None:
    product["id"] = str(product["id"])


def _euro_word(product: dict[str, Any]) -> None:
    product["currency"] = "euro"


def _whole_euros(product: dict[str, Any]) -> None:
    product["price_cents"] //= 100


def add_stock_count(app: FastAPI) -> None:
    """A compatible change that the feature-branch scenario needs: a new field on products."""
    rewrite(app, _edit_products(lambda product: product.__setitem__("stock_count", 5)))


CHANGES: tuple[Change, ...] = (
    Change("A00", "baseline", "Nothing changed", _noop),
    Change(
        "C01",
        "compatible",
        "Add an optional field",
        _on(_edit_products(lambda product: product.__setitem__("brand", "Acme"))),
    ),
    Change("C02", "compatible", "Add a new endpoint", _add_categories_route),
    Change(
        "C03",
        "compatible",
        "Remove fields the consumer ignores",
        _on(_edit_products(_drop_ignored_fields)),
    ),
    Change("C04", "compatible", "Change the 404 body", _on(_flat_404)),
    Change("C05", "compatible", "Remove list total", _on(_drop_total)),
    Change("C06", "compatible", "Change values, not types", _on(_edit_products(_change_values))),
    Change(
        "B01",
        "breaking",
        "Rename price_cents",
        _on(_edit_products(_rename("price_cents", "price_in_cents"))),
    ),
    Change("B02", "breaking", "Remove sku", _on(_edit_products(_drop_sku))),
    Change("B03", "breaking", "price_cents becomes a string", _on(_edit_products(_string_price))),
    Change("B04", "breaking", "currency becomes a word", _on(_edit_products(_euro_word))),
    Change("B05", "breaking", "id becomes a string", _on(_edit_products(_string_id))),
    Change("B06", "breaking", "Missing product answers 410", _on(_gone_instead_of_404)),
    Change("B07", "breaking", "Rename the list key", _on(_rename_list_key)),
    Change("B08", "breaking", "Wrap a single product", _on(_wrap_single_product)),
    Change("B09", "breaking", "Move the product route", _on(_move_product_route)),
    Change("B10", "breaking", "Reject the limit parameter", _on(_reject_limit)),
    Change("B11", "breaking", "Answer text/plain", _on(_plain_text)),
    Change("B12", "breaking", "Empty list", _on(_empty_list)),
    Change("U01", "known gap", "price_cents holds whole euros", _on(_edit_products(_whole_euros))),
)
