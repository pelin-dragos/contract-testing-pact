# 0002. Python with `pact-python` and the Pact CLI package

**Context.** Pact has clients for several languages. The rest of the portfolio is Python. `pact-python` 4 writes and verifies contracts, but publishing pacts, environments, deployments and `can-i-deploy` are done by the Pact CLI, which is a separate package (`pact-python-cli`).

**Decision.** Use `pact-python` 4 for contracts and verification, and `pact-python-cli` for the broker commands. Both are pinned to a major version.

**Consequences.** One language across the portfolio, locked with `uv`. Two packages to keep in step, and a new major of either is reviewed by hand, not updated automatically. The Python client is less common in job ads than the JavaScript one; the method is the same.
