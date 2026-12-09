# 0004. A contract names only what the consumer reads

**Context.** A contract copied from a real response makes the provider unable to change anything. A contract that says too little proves nothing.

**Decision.** Each interaction contains only the fields `CatalogueClient` reads, matchers check type and shape, and the not-found answer has no body because the client uses only the status code. A mutation check on the client (reading an undeclared field, calling another path, renaming a parameter) must fail the contract tests.

**Consequences.** The provider can add, remove or change what the consumer ignores (C01 to C05). The cost is that the contract protects only what is written: changing the error body is "compatible", and a change of meaning with the same type is not seen (U01).
