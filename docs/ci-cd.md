# CI/CD

One workflow, `.github/workflows/ci.yml`, for pull requests, merges to `main` and a nightly run.

| Job | What it does | Needs Docker |
|---|---|---|
| Lint and type-check | Ruff (lint and format) and mypy, strict | no |
| Tests (Python 3.12, 3.13, 3.14) | Unit tests of both services, the consumer contract tests (Pact mock server), coverage gate 95% | no |
| Contract gate | Starts a Pact Broker, the storefront writes and publishes its pact, the catalogue verifies it and publishes the result, then the gate asks whether the two services of this commit can be deployed together and simulates the deploy to `test` | yes |
| Planted changes | The 20 changes in `docs/breaking-changes.md` and the feature-branch scenario, each accepted or refused as written; writes the contract matrix | yes |
| Publish report | On `main` and nightly only: an Allure report and the contract matrix to GitHub Pages (`gh-pages` branch) | no |

## The broker lives and dies with the job

The Pact Broker (and its PostgreSQL) is started with `docker compose` inside each job that needs
it and discarded at the end. Consequences, on purpose:

- no account, no token, no contract data leaves GitHub;
- no contract history between runs, so `can-i-deploy` answers about the versions published in the
  same run (the commit under test, both services). A kept broker such as PactFlow would also answer
  "is this version compatible with what is in production today"; that is a separate decision and a
  separate account.
- the "deploy" is simulated: the broker records a deployment to `test` so that the environment
  gate can be checked, nothing real is deployed.

## Versions and branches

`PACT_VERSION` is the commit under test (for a pull request, its own head commit, not GitHub's
merge commit) and `PACT_BRANCH` is the branch name. Both services live in one repository, so both
get the same version; that is a property of this demo, not of Pact.

## Security choices

- Every action is pinned by commit SHA; Dependabot proposes updates after a 7-day cooldown.
- The workflow token is read-only; only the publish job can write, and only to `gh-pages`.
- Pull requests never publish. The report job runs on `main`, also when a check failed, because the
  report is where one looks to see why.
- No secrets are used. The broker password in `compose.yaml` is a throwaway default for a database
  that exists only for the length of a job.

## The quality gate

`.github/rulesets/protect-main.json` is the ruleset for `main`: pull request required, linear
history, no deletion or force push, and the six checks above must pass on an up-to-date branch.
