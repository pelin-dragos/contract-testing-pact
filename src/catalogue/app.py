"""The catalogue API (the provider)."""

from typing import Annotated

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from catalogue.models import ErrorBody, ErrorResponse, Product, ProductList
from catalogue.store import ProductStore

_STATUS_CODES = {404: "not_found", 405: "method_not_allowed"}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _error(status: int, code: str, message: str) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message))
    return JSONResponse(status_code=status, content=body.model_dump())


def create_app(store: ProductStore | None = None) -> FastAPI:
    products = store if store is not None else ProductStore()
    app = FastAPI(title="catalogue", version="1.0.0")

    @app.exception_handler(ApiError)
    async def handle_api_error(_: Request, error: ApiError) -> JSONResponse:
        return _error(error.status, error.code, error.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        return _error(400, "invalid_request", f"{where}: {first['msg']}")

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, error: StarletteHTTPException) -> JSONResponse:
        code = _STATUS_CODES.get(error.status_code, "error")
        return _error(error.status_code, code, str(error.detail))

    @app.get("/products", response_model=ProductList)
    def list_products(limit: Annotated[int, Query(ge=1, le=100)] = 20) -> ProductList:
        items, total = products.list(limit)
        return ProductList(items=items, total=total)

    @app.get(
        "/products/{product_id}",
        response_model=Product,
        responses={404: {"model": ErrorResponse}},
    )
    def get_product(product_id: int) -> Product:
        product = products.get(product_id)
        if product is None:
            raise ApiError(404, "product_not_found", f"No product with id {product_id}")
        return product

    return app
