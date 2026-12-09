# 0006. The gate is tested by planting changes

**Context.** A gate that never refuses anything proves nothing, and one that refuses harmless changes costs the team.

**Decision.** Write a catalogue of planted changes first (`docs/breaking-changes.md`): a control, compatible changes, breaking changes and one known gap, each with its expected outcome. A test applies each change to the running provider, verifies it, publishes the result and asks `can-i-deploy`, and fails if the document and the code differ or if an outcome differs. The refusals must name a reason, not come from the application failing by accident.

**Consequences.** About 50 seconds in CI. The known gap (U01) is recorded as "accepted" on purpose, so tightening the contract later forces a visible edit.
