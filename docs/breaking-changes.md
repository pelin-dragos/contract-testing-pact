# Breaking and compatible changes

Every change below is applied to the running `catalogue` (a rewrite of its responses or a new
route, see `tests/changes/mutations.py`). For each one the provider is verified against the
pacts published by `storefront`, the result is sent to the broker, and `can-i-deploy` is asked
whether that catalogue version may go to the `test` environment, where the current `storefront`
is deployed.

The expected outcome was written here before the checks were built. `tests/changes/test_planted_changes.py`
fails if a change is in the code but not in this table, or the other way round, or if the outcome
differs from the last column.

A change is **compatible** when the consumer does not depend on what changed. That is a claim about
the contract, not about the API in general: the contract in `tests/contract/` lists only what
`storefront` reads.

| ID | Kind | Change | Why | Expected |
|---|---|---|---|---|
| A00 | baseline | Nothing changed | Control: the unchanged provider must be accepted, or every other result means nothing | accepted |
| C01 | compatible | Add an optional field `brand` to products | Consumers ignore fields they do not read | accepted |
| C02 | compatible | Add a new endpoint `GET /categories` | No pact mentions it | accepted |
| C03 | compatible | Remove `category` and `in_stock` from products | `storefront` does not read them | accepted |
| C04 | compatible | Change the body of the 404 error to a flat `{"message": ...}` | `storefront` looks only at the status code | accepted |
| C05 | compatible | Remove `total` from the list response | `storefront` does not read it | accepted |
| C06 | compatible | Change values but not types: another name, a price one cent higher | Matchers check type and shape, not the example value | accepted |
| B01 | breaking | Rename `price_cents` to `price_in_cents` | A field the consumer reads is gone | refused |
| B02 | breaking | Remove `sku` | A field the consumer reads is gone | refused |
| B03 | breaking | `price_cents` becomes a string (`"1250"`) | Type change | refused |
| B04 | breaking | `currency` becomes `euro` instead of a three-letter code | Breaks the `^[A-Z]{3}$` rule in the contract | refused |
| B05 | breaking | `id` becomes a string | Type change | refused |
| B06 | breaking | A missing product answers 410 instead of 404 | The consumer maps 404 to "not found"; 410 would be an error | refused |
| B07 | breaking | The list key `items` is renamed `products` | Envelope change | refused |
| B08 | breaking | A single product is wrapped in `{"data": {...}}` | Fields no longer at the top level | refused |
| B09 | breaking | `GET /products/{id}` is moved (answers 404 for an existing product) | The route the consumer calls is gone | refused |
| B10 | breaking | The `limit` query parameter is renamed (a request with `limit` gets 400) | The consumer sends `limit` | refused |
| B11 | breaking | Responses are sent as `text/plain` instead of JSON | The contract names the content type | refused |
| B12 | breaking | The list is empty although products exist | The contract requires one or more items | refused |
| U01 | known gap | `price_cents` now holds whole euros (1250 becomes 12) | The meaning changes, the type stays `int`: a type-based contract cannot see it, and `storefront` would show a wrong price | accepted (should be refused) |

`U01` is the honest limit of the method: a contract verifies shape and type, not meaning. It is
caught by a test that checks values (for example the provider's own unit tests, or a contract with
exact values for a field whose value matters), not by looser matchers. The check expects
"accepted" so that if the contract is ever tightened, this row must be updated on purpose.

## Branch scenario: a consumer needs something the provider does not have yet

`tests/changes/test_feature_branch.py` plays the order that keeps a team from breaking itself:

1. `storefront` publishes a pact from a feature branch that also needs `stock_count`.
2. The catalogue deployed in `test` has never been verified against it, so `can-i-deploy` refuses the storefront feature version.
3. The unchanged catalogue is verified against the feature pact and fails (no `stock_count`). The storefront stays blocked, and the catalogue's own `main` is not affected: the feature pact is not in its selection.
4. A catalogue that adds `stock_count` (a compatible change) is verified on the same branch, passes, and is deployed to `test`.
5. Now `can-i-deploy` accepts the storefront feature version.

The rule it shows: add on the provider first, deploy it, then let the consumer depend on it. Never remove or rename before every consumer has stopped reading the old field.
