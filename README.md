# contract-testing-pact

Consumer-driven contract testing with Pact: two small services, a Pact Broker and a `can-i-deploy` gate.

Work in progress (stage 2 of 7: the two services). The full README comes in stage 7.

## Run the spike

Needs Docker and [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run python scripts/spike.py
docker compose down -v
```

The spike starts a throwaway Pact Broker, writes one consumer contract, verifies a compatible
provider and a provider with a planted breaking change, and shows that `can-i-deploy` accepts the
first and refuses the second.

## The two services (stage 2)

- `catalogue` (provider, `src/catalogue`): `GET /products` and `GET /products/{id}`, every error in one shape (`{"error": {"code", "message"}}`).
- `storefront` (consumer, `src/storefront`): calls the catalogue and shows prices the way a customer reads them. It reads only the fields it needs.

```
PORT=8000 uv run python -m catalogue
PORT=8001 CATALOGUE_URL=http://127.0.0.1:8000 uv run python -m storefront
uv run pytest --cov
```
