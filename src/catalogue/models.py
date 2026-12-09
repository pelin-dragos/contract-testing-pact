"""Public shapes of the catalogue API. These are what consumers depend on."""

from pydantic import BaseModel, ConfigDict, Field


class Product(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    sku: str
    name: str
    category: str
    price_cents: int = Field(ge=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    in_stock: bool


class ProductList(BaseModel):
    items: list[Product]
    total: int


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    """Every error the API returns has this one shape."""

    error: ErrorBody
