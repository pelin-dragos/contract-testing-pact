# 0003. The Pact Broker lives and dies with the job

**Context.** `can-i-deploy` needs a broker. A hosted broker (PactFlow) keeps history but needs an account and a token, and sends contract data outside GitHub.

**Decision.** Start the official Pact Broker image with its PostgreSQL through `docker compose` inside each job that needs it, pinned by digest, and discard it afterwards.

**Consequences.** No account, no secret, no data leaves GitHub, and every run is reproducible from a clean state. The price is no contract history between runs: `can-i-deploy` answers about the versions published in the same run, not "is this compatible with what runs in production today". A kept broker is a separate decision and a separate account.
