"""Run the service: `uv run python -m storefront`.

HOST, PORT and CATALOGUE_URL override the defaults.
"""

import os

import uvicorn

from storefront.app import create_app
from storefront.client import CatalogueClient

if __name__ == "__main__":
    catalogue = CatalogueClient(os.environ.get("CATALOGUE_URL", "http://127.0.0.1:8000"))
    uvicorn.run(
        create_app(catalogue),
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8001")),
    )
