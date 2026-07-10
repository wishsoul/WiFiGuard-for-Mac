# Governance bootstrap test plan

## Scope

This plan verifies the first governance-only repository foundation. It does
not verify a WiFiGuard application: no Swift package, Xcode project, app,
helper, or network-scanning implementation exists in this phase.

## Acceptance-criterion mapping

| Bootstrap Issue acceptance criterion | Automated evidence | Operator command |
| --- | --- | --- |
| Existing source documents are moved without product-behavior edits. | `Tests/Governance/test_repository_contract.py` checks canonical paths, legacy-path absence, exact requirement registration, and source-document contracts. | `python3 -m unittest Tests.Governance.test_repository_contract -v` and `git diff --name-status origin/main...HEAD` |
| Every Prompt 0 governance artifact is present and reviewable. | `test_repository_contract.py`, `test_template_contracts.py`, `test_workflow_contracts.py`, and `test_security_boundaries.py`; `validate_repository.py` requires canonical and operator paths. | `python3 scripts/governance/validate_repository.py --root .` |
| Governance scripts use only the Python standard library. | The repository has no Python dependency manifest; isolated byte compilation exercises every script and test import. | Run the isolated `compileall` block below and inspect imports in `scripts/governance/**`. |
| Negative-path and positive-path governance tests pass. | All `Tests/Governance/test_*.py` modules cover valid inputs and fail-closed missing, malformed, unknown, duplicate, and out-of-scope inputs. | `make test` |
| Workflows use minimum permissions and never write directly to `main`. | `test_workflow_contracts.py` decodes exact triggers, permissions, jobs, runners, and actions; `test_security_boundaries.py` rejects forbidden events, write permissions, and self-hosted runners. | `make test-security-boundaries` and `python3 -m unittest Tests.Governance.test_workflow_contracts -v` |
| A linked Draft PR reports verification evidence and manual setup work. | Local evidence is produced by this plan and `docs/github-setup.md`; Draft state and live checks require Task 13 after independent review. | `gh pr view <number> --json isDraft,state,mergeStateStatus,url` and `gh pr checks <number>` after authorized Draft PR creation |

## Required local gate

Run each command independently and record its exit status:

```bash
make format-check
make lint
make test
make test-security-boundaries
make build-ci
python3 -m unittest discover -s Tests/Governance -v
python3 scripts/governance/validate_repository.py --root .
cache_dir="$(mktemp -d)"
PYTHONPYCACHEPREFIX="$cache_dir" python3 -m compileall scripts Tests
find "$cache_dir" -type f -delete
find "$cache_dir" -depth -type d -empty -delete
git diff --check
```

The final `make build-ci` line must be:

```text
Governance-only phase verified; no Swift/Xcode target exists.
```

## Integration, traceability, and scope gate

```bash
python3 scripts/governance/validate_traceability.py \
  --base origin/main --head HEAD --format json
ruby -ryaml -e 'Dir[".github/**/*.yml"].sort.each { |path| YAML.parse_file(path) }'
git diff --check origin/main...HEAD
git grep -nE '(gho_|github_pat_|AKIA|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY)' \
  -- . ':!docs/superpowers/plans/*'
test -z "$(git ls-files 'Package.swift' '*.xcodeproj/**' 'Apps/**' 'Packages/**' 'Helpers/**')"
```

The secret scan is successful evidence when it prints nothing and returns `1`
(Git found no match). The product-scope assertion must return `0`. Missing
tools, remote checks, permissions, or services are limitations, never passes.

## Manual follow-up boundary

The owner actions in `docs/github-setup.md` remain unchecked during local
bootstrap. Task 13 may push and create a Draft PR only after independent
whole-branch review; it must not configure settings, approve, mark ready,
merge, or release.
