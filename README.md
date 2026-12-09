# contract-testing-pact

[![CI](https://github.com/pelin-dragos/contract-testing-pact/actions/workflows/ci.yml/badge.svg)](https://github.com/pelin-dragos/contract-testing-pact/actions/workflows/ci.yml)

**Reports:** [test results](https://pelin-dragos.github.io/contract-testing-pact/) · [contract matrix](https://pelin-dragos.github.io/contract-testing-pact/matrix/)

Two services that change independently without breaking each other. A consumer (`storefront`)
states what it needs from a provider (`catalogue`) as a contract. The provider must prove it still
satisfies every contract, and a deploy is blocked when a contract would break. The proof is not
"the contract tests pass": 20 changes are planted in the provider one at a time, and each must be
accepted or refused by the deploy gate exactly as written beforehand. All data is synthetic.

## What it shows

- **Consumer-driven contracts** with Pact: three interactions, and each contains only the fields
  the consumer really reads ([why](docs/adr/0004-contract-names-what-is-read.md)).
- **Provider verification from a broker**, with provider states that seed the data and no
  test-only endpoint in the API.
- **A deploy gate** (`can-i-deploy`): 12 of 12 planted breaking changes are refused, 6 of 6
  compatible changes are accepted ([catalogue of changes](docs/breaking-changes.md)).
- **The limit of the method, stated**: one change the contract cannot see (a value that changes
  meaning but keeps its type).
- **The order that keeps teams unblocked**: a consumer that needs a new field waits until the
  provider has added it and deployed.

## Run it

Needs Docker and [uv](https://docs.astral.sh/uv/). One command:

```
uv run python scripts/run_all.py
```

It starts a Pact Broker on `127.0.0.1:19292`, lets the storefront write and publish its pact, lets
the catalogue verify it, asks the deploy gate, plays the 20 planted changes and writes the contract
matrix. About one minute. The exit code is not zero if any step fails.

| Command | Effect |
|---|---|
| `scripts/run_all.py --fast` | the same without the planted changes, about 20 seconds |
| `scripts/run_all.py down` | removes the broker |

If port 19292 is taken, set `BROKER_PORT`. Run on a broker that starts empty: the checks record
deployments in the `test` environment, so remove it between runs.

## The two services

- `catalogue` (provider, `src/catalogue`): `GET /products` (with `limit`) and `GET /products/{id}`.
  Every error has one shape, `{"error": {"code", "message"}}`.
- `storefront` (consumer, `src/storefront`): calls the catalogue and shows prices the way a
  customer reads them (`12.50 EUR`). It reads five fields and ignores the rest.

```
PORT=8000 uv run python -m catalogue
PORT=8001 CATALOGUE_URL=http://127.0.0.1:8000 uv run python -m storefront
```

## How it works

```
storefront tests --write--> pact file --publish--> Pact Broker <--verify-- catalogue
                                                        |
                                              can-i-deploy (the gate)
```

1. `tests/contract/`: the storefront's real client runs against Pact's mock server; the pact file
   holds only what the client reads.
2. `scripts/publish_pacts.py`: the pact goes to the broker with the Git commit as version and the
   branch recorded.
3. `tests/provider/`: the real catalogue is served and the pacts from the broker are replayed
   against it. Provider states fill the store first. A state the catalogue does not know, or no
   pact at all, fails the run.
4. `scripts/gate.py`: can the two services of this commit be deployed together? If yes, the deploy
   to `test` is simulated (recorded in the broker).
5. `tests/changes/`: each planted change is verified, published and put through the gate.

## Read the matrix

The [contract matrix](https://pelin-dragos.github.io/contract-testing-pact/matrix/) lists one row
per storefront version against one catalogue version. A catalogue version on a `planted/<id>`
branch carries the change with that id from [docs/breaking-changes.md](docs/breaking-changes.md).
"Verified" means the catalogue satisfied the pact; "verification failed" is what a breaking change
must produce. The test report names, for each refusal, the interaction and the difference
(`Actual map is missing the following keys: price_cents`).

## What it does not test, and why

| Not covered | Why |
|---|---|
| A value that keeps its type but changes meaning (U01) | a contract checks shape and type; a test of values catches it |
| Performance and timeouts | not a contract question; project 4 covers performance |
| Messages and events | project 12 covers messaging |
| Many consumers, many providers | two services are enough to show the method; a real system adds selectors and pending pacts |
| Contract history over time | the broker lives only for the length of a run ([ADR 0003](docs/adr/0003-throwaway-broker.md)) |
| A real deployment | the deploy is simulated; the decision is the point |
| Real or personal data | all data is synthetic |

## Check the code

```
uv run ruff check
uv run ruff format --check
uv run mypy
uv run pytest --cov            # no Docker: unit tests and consumer contract tests, gate 95%
```

## Metrics

Measured, with conditions, in [docs/metrics.md](docs/metrics.md). In short: the whole proof takes
about a minute locally; a pull request is checked in under a minute and a half in CI; 20 of 20
planted changes get the outcome written for them.

## Documents

[Test strategy](docs/test-strategy.md) · [Changes catalogue](docs/breaking-changes.md) ·
[CI/CD](docs/ci-cd.md) · [Decisions](docs/adr) · [Contributing](CONTRIBUTING.md) ·
[License](LICENSE) (MIT)
