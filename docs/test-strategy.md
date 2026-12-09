# Test strategy

## What is at risk

| Risk | Consequence | Covered by |
|---|---|---|
| The provider renames, removes or retypes a field the consumer reads | the consumer breaks in production | consumer contracts, provider verification, B01 to B05, B07, B08 |
| The provider changes a status code, a route, a parameter or the content type | the consumer misreads the answer or gets nothing | B06, B09, B10, B11 |
| The provider answers with no data where data is required | an empty shop front | B12 |
| A harmless change is blocked | the provider team cannot ship; trust in the gate drops | C01 to C06 (must be accepted) |
| A consumer needs something the provider does not have yet | a deploy that breaks the consumer | the feature-branch scenario |
| The gate says yes when it should say no | a broken deploy | the control A00 and the 12 refusals |
| A value changes meaning but not type | wrong prices shown | not covered by a contract, see U01 |
| A contract is over-specified | harmless provider changes get blocked | contracts name only what is read |

## Levels

| Level | What | Needs Docker |
|---|---|---|
| Unit | both services: the API, the store, the client, price formatting, provider states | no |
| Consumer contract | the real client against Pact's mock server; writes the pact | no |
| Provider verification | the real catalogue replays the pacts from the broker, with provider states | yes (broker) |
| Deploy gate | `can-i-deploy` for the two services of a commit | yes (broker) |
| Planted changes | 20 changes and the feature-branch scenario through verification and the gate | yes (broker) |

## Test data

All data is synthetic and built in code. The catalogue is seeded with four products. Provider
states put the store in the condition each interaction needs; no test data lives in a database.

## Choices that shape the contract

- The contract holds only what the consumer reads. A field that is only in the real response is
  not in the pact, so the provider may change it.
- Matchers describe type and shape, not one exact value (`price_cents` is an integer, `currency`
  is three capital letters).
- The not-found answer has no body in the contract, because the client looks only at the status
  code. This is why changing the error body (C04) counts as compatible.

## Exit criteria for a change

- Lint, types and format clean; tests pass; line coverage at least 95%.
- The consumer contract tests pass and the provider verifies the published pact.
- The gate accepts the two services of the commit.
- Every planted change gets the outcome written in `docs/breaking-changes.md`. A new kind of
  change, or a change of outcome, is edited in that document in the same pull request.

## Known limits

The planted changes and the contract have the same authors, and the catalogue was written before
the checks but after the contract. The proof shows behaviour for these change types only. A
contract verifies shape and type, not meaning (U01). The broker is thrown away with each run, so
there is no history to ask about "the version in production today".
