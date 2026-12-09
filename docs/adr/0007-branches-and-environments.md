# 0007. Versions are commits; branches and environments, not tags

**Context.** Older Pact setups use tags for both branches and environments. The current Broker has first-class branches and environments.

**Decision.** The version of a service is the Git commit (`PACT_VERSION` in CI, with `+dirty` locally when the tree has changes). The branch is recorded with each version. `test` is an environment, and a deployment is recorded in it. The provider verifies the main branch of each consumer, the consumer branch with its own name, and what consumers have deployed.

**Consequences.** `can-i-deploy` can ask about an environment, and a feature branch of a consumer is verified without disturbing the provider's main. A planted provider version lives on a `planted/<id>` branch so it does not look like a real release.
