# Contributing

1. Create a branch; `main` only changes through pull requests.
2. `uv sync`, then `uv run pre-commit install`.
3. Run the checks listed in the README, and `uv run python scripts/run_all.py` for the whole proof.

## Changing a contract

The consumer tests in `tests/contract/` are the contract. Add only fields the client reads, use
matchers for type and shape, and say in the pull request who depends on what changed. If the
provider needs a new provider state, add it to `tests/provider/states.py`.

## Adding a planted change

1. Add a row to `docs/breaking-changes.md` with an id, kind, why and the expected outcome.
2. Add the change to `tests/changes/mutations.py`. A test keeps the document and the code in step.
3. Run `uv run python scripts/run_all.py`. A refusal must name its reason in `reports/changes.json`.

Commit messages follow Conventional Commits.
