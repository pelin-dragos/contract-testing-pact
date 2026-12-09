# contract-testing-pact

Consumer-driven contract testing with Pact: two small services, a Pact Broker and a `can-i-deploy` gate.

Work in progress (stage 1 of 7: foundation and spike). The full README comes in stage 7.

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
