# Metrics

Measured on 2026-12-09. Local machine: 32 logical processors, 31 GiB given to Docker, Windows 11,
Docker Desktop. CI: GitHub's `ubuntu-latest` runner. One sample unless stated; these are
observations, not a benchmark.

## The whole proof, locally (seconds)

One run of `scripts/run_all.py` on a broker that starts empty, 67.7 s from command to end:

| Step | Time |
|---|---|
| Start the Pact Broker and its database | 8.4 |
| Consumer contract tests (3 interactions) | 2.3 |
| Publish the pact | 1.6 |
| Provider verification (serves the catalogue, replays 3 interactions, publishes the result) | 4.9 |
| Deploy gate (two pair checks, simulated deploy, two environment checks) | 0.9 |
| 20 planted changes and the feature-branch scenario | 49.3 |
| Matrix export | 0.8 |

From a commit to a gate decision, without the planted changes: about 18 s. The planted changes
take about 2.3 s each: each starts the catalogue, replays the pact and asks the gate.

The planted-change run on three more fresh brokers took 46.5 s, 47.0 s and 47.2 s; all 21 tests
passed each time.

## CI (first runs on GitHub)

| What | Time |
|---|---|
| Pull request checks, start to finish | 81 s |
| `main` run including publishing, push to finish | 113 s |
| Lint and type-check | 11 to 24 s |
| Tests, per Python version (3.12, 3.13, 3.14) | 11 to 18 s |
| Contract gate (commit to gate decision, including the broker start) | 31 to 32 s |
| Planted changes | 47 to 49 s |
| Publish report | 46 s |

The published site is updated a little later, by GitHub's own Pages deployment.

## Results by kind of change

| Kind | Planted | Result |
|---|---|---|
| Control (nothing changed) | 1 | accepted |
| Compatible | 6 | 6 accepted |
| Breaking | 12 | 12 refused by the verification and by the gate, each with a named reason |
| Known gap (value changes meaning, type stays) | 1 | accepted, as documented |

The feature-branch scenario passes: a consumer version that needs a field the provider lacks is
refused, the provider's own main is not affected, and after the provider adds the field and
deploys it, the consumer version is accepted.

## The contract

1 pact, 3 interactions, 5 fields read by the consumer. The real responses carry 7 product fields
and a `total`; the contract names none of the extra ones.

## Tests

63 cases in the published report: 41 need no Docker (unit tests of both services, consumer
contract tests) and 22 need the broker (provider verification, 20 planted changes, the
feature-branch scenario). Line coverage of the two services: 100% (gate 95%); the two start-up
wrappers are excluded.

**Flaky rate:** not stated. Five full runs of the planted changes (3 local, 2 in CI) had no
failure, which is too few to say anything about a rate.
