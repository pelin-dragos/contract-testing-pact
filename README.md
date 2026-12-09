# contract-testing-pact

Consumer-driven contract testing with Pact: two small services, a Pact Broker and a `can-i-deploy` gate.

Work in progress (stage 5 of 7: breaking and compatible changes). The full README comes in stage 7.

## The two services (stage 2)

- `catalogue` (provider, `src/catalogue`): `GET /products` and `GET /products/{id}`, every error in one shape (`{"error": {"code", "message"}}`).
- `storefront` (consumer, `src/storefront`): calls the catalogue and shows prices the way a customer reads them. It reads only the fields it needs.

```
PORT=8000 uv run python -m catalogue
PORT=8001 CATALOGUE_URL=http://127.0.0.1:8000 uv run python -m storefront
uv run pytest --cov
```

## Consumer contracts (stage 3)

`tests/contract/` holds what `storefront` needs from `catalogue`: three interactions, run against Pact's mock server with the real client. They write `pacts/storefront-catalogue.json`, which contains only the fields the client reads.

```
uv run pytest tests/contract
uv run python scripts/publish_pacts.py   # starts the local broker if needed
```

The version published is the Git commit (`+dirty` if the tree has changes) and the branch is recorded with it. In CI both come from environment variables (`PACT_VERSION`, `PACT_BRANCH`).

## Provider verification (stage 4)

`tests/provider/` replays the pacts from the broker against the real `catalogue` (served by uvicorn on a free port). Provider states in `tests/provider/states.py` fill the in-memory store before each interaction; a state the catalogue does not know fails the run. If no pact is found, the run fails too.

```
docker compose up -d --wait
uv run pytest tests/contract && uv run python scripts/publish_pacts.py
PACT_PUBLISH_VERIFICATION=1 uv run pytest -m broker   # sends the result to the broker
docker compose down -v
```

A failing verification names the interaction and shows the body difference, for example `Actual map is missing the following keys: price_cents`. The `broker` tests are left out of a plain `uv run pytest`, which needs no Docker.

## Breaking and compatible changes (stage 5)

`docs/breaking-changes.md` lists 20 planted changes to the catalogue (a control, 6 compatible, 12 breaking, 1 known gap) with the outcome expected for each. `tests/changes/` applies every one to the running catalogue, verifies it against the storefront pact, publishes the result and asks `can-i-deploy` about the `test` environment. A second scenario plays a consumer feature branch that needs a field the provider does not have yet.

```
docker compose up -d --wait
uv run pytest tests/contract && uv run python scripts/publish_pacts.py
uv run pytest -m broker tests/changes       # also writes reports/changes.json
docker compose down -v
```

Run it on a broker that starts empty (`docker compose down -v` first): the checks record deployments in the `test` environment.
