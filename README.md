# WiFiGuard for Mac

This repository is in the **governance-bootstrap phase only**. It contains the
review contracts, product sources, schemas, validators, tests, and GitHub
workflow definitions needed before product implementation begins.

**No macOS application, Swift package, Xcode project, helper, scanner, or
shipping product exists yet.** The current CI result proves governance
contracts only; it is not an application build or test result.

## Canonical sources

- [Product requirements](docs/product/PRD.md)
- [UX specification](docs/ux/UX.md)
- [Architecture](docs/architecture/architecture.md)
- [Security boundaries](docs/architecture/security-boundaries.md)
- [Requirement registry](docs/product/requirements.yaml)
- [Product Baseline policy](docs/baselines/README.md)

The root [Agent Policy](AGENTS.md) defines source priority, allowed behavior,
security boundaries, decision escalation, and completion evidence.

## Local verification

Python 3, Git, GNU Make, and Ruby with Psych are required. Run:

```bash
make format-check
make lint
make test
make test-security-boundaries
make build-ci
```

`make governance-check` runs all governance gates without the final phase
message. `make build-ci` intentionally ends by stating that no Swift/Xcode
target exists.

See [the governance-bootstrap test plan](docs/test-plans/governance-bootstrap.md)
for acceptance-criterion coverage and [the GitHub setup guide](docs/github-setup.md)
for owner-only manual configuration that remains intentionally incomplete.
