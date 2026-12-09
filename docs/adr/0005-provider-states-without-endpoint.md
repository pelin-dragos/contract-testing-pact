# 0005. Provider states set up the store directly

**Context.** Before each interaction the provider needs data in a given condition. The common way is a test-only HTTP endpoint on the provider, which is a risk if it ever reaches production.

**Decision.** The verification test serves the real application and uses Pact's own state handler, which changes the in-memory store directly. An unknown state is an error, and no pact found is an error.

**Consequences.** The API has no test-only surface. The state handler runs in the same process as the provider, which fits an in-memory store and would not fit a provider with a separate database.
