# 0001. Two services built for the project, not Toolshop

**Context.** The proof needs a provider that we can change on purpose: rename a field, change a status code, remove a route. Toolshop is upstream code, pinned at an MIT tag for projects 1 to 3, and must stay untouched.

**Decision.** Build two small services, `catalogue` (provider) and `storefront` (consumer), in one repository.

**Consequences.** Every planted change is possible and repeatable. The services are small and look like a demo; the story is the gate, not the services. Both share one repository, so their versions are the same commit. That is a property of this demo, not of Pact.
