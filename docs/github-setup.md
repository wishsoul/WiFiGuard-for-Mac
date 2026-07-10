# Manual GitHub and Codex setup

Every item below is an unchecked owner action. Do not complete these settings
from the governance-bootstrap implementation task. Apply them only after the
Draft PR exposes the repository's real check names and the required human
review approves the configuration.

## Repository planning and metadata

- [ ] **Create the Project fields and status options.** Navigation: GitHub
  organization `wishsoul` → **Projects** → **New project** → **Settings** →
  **Fields**. Exact values: project name `WiFiGuard Development`; `Status`
  single-select options `Triage`, `Ready`, `In progress`, `In review`,
  `Blocked`, `Done`; `Risk` options `Low`, `Medium`, `High`, `Critical`;
  `Human gate` options `None`, `Product`, `UX`, `Security`, `Architecture`,
  `Release`; text fields `Baseline`, `Requirements`, and `Dependencies`.
  Verification: inspect the field settings and move a disposable draft item
  through every Status option without changing a real Issue. Rollback: delete
  the disposable item, then remove the custom fields or delete/close the
  project.

- [ ] **Create workflow labels.** Navigation: repository → **Issues** →
  **Labels** → **New label**. Exact case-sensitive names:
  `codex:ready`, `codex:queued`, `codex:blocked`, `decision:required`,
  `decision:approved`, `human:review-required`, `human:debug-required`,
  `spec:revalidation-required`, `release:approval-required`. Verification:
  compare **Issues → Labels** with this list or run
  `gh label list --repo wishsoul/WiFiGuard-for-Mac --limit 100`. Rollback:
  disable the workflows that consume a label, then delete that label; do not
  silently rename a consumed label.

- [ ] **Set the product-owner repository variable.** Navigation: repository →
  **Settings** → **Secrets and variables** → **Actions** → **Variables** →
  **New repository variable**. Exact value: name `PRODUCT_OWNER_LOGIN`, value
  `wishsoul`. Verification: the variable list shows that name and the Decision
  workflow no longer fails its owner-identity preflight. Rollback: disable the
  Decision workflow, then delete the variable; never replace it with a secret
  or another login without an approved Decision.

## Main protection and review

- [ ] **Create the main Ruleset and squash-only merge policy.** Navigation:
  repository → **Settings** → **Rules** → **Rulesets** → **New branch
  ruleset**. Exact values: name `main`; enforcement `Active`; target branch
  `refs/heads/main`; require a pull request before merging; required approvals
  `1`; dismiss stale approvals; block force pushes and deletions. Then open
  **Settings** → **General** → **Pull Requests** and enable only **Allow squash
  merging** (disable merge commits and rebase merging). Verification: a test
  branch cannot push directly, force-push, delete `main`, or select a non-squash
  merge. Rollback: set the ruleset to `Disabled` and restore merge-method
  toggles; do not delete the ruleset until its audit history is recorded.

- [ ] **Add Required Checks after the first PR exposes check names.**
  Navigation: repository → **Settings** → **Rules** → **Rulesets** → `main` →
  **Require status checks to pass**. Exact expected checks from current job
  names: `governance-tests` and `validate-pull-request`; select only the names
  GitHub actually reports for the first Draft PR, and require branches to be up
  to date. Do not require the path-conditional specification-impact job.
  Verification: the Draft PR lists both checks and a deliberately failing
  governance test blocks merging. Rollback: disable the required-check rule or
  remove only a confirmed stale check name; never weaken a failing check to
  obtain green status.

- [ ] **Require CODEOWNER approval.** Navigation: repository → **Settings** →
  **Rules** → **Rulesets** → `main` → pull-request requirements. Exact value:
  **Require review from Code Owners** enabled, with `1` required approval;
  `.github/CODEOWNERS` must resolve protected paths to `@wishsoul`.
  Verification: a protected-path PR requests `wishsoul` and remains blocked
  without that review. Rollback: disable the setting only under an approved
  owner task; keep `.github/CODEOWNERS` versioned and do not bypass review.

## Release and runner boundaries

- [ ] **Create the Release Environment.** Navigation: repository →
  **Settings** → **Environments** → **New environment**. Exact values:
  environment name `release`; required reviewer `wishsoul`; prevent
  self-review enabled; deployment branch restricted to `main`; no environment
  secrets in this bootstrap. Verification: a disposable environment-targeted
  job waits for `wishsoul` and cannot run from another branch. Rollback: cancel
  the test deployment and disable or delete the environment; separately revoke
  any later-added credential before deleting its secret entry.

- [ ] **Keep self-hosted Mac runners unregistered.** Navigation: repository →
  **Settings** → **Actions** → **Runners**. Exact bootstrap value: no
  repository or organization self-hosted runner is available to this public
  repository; all governance workflows remain on `ubuntu-latest`. A future Mac
  runner requires an owner-approved security task, a dedicated machine, no
  personal credentials, repository-only access, ephemeral jobs, and the label
  `wifiguard-mac-trusted`. Verification: the runner list is empty and
  `git grep -n self-hosted -- .github/workflows` has no match. Rollback: remove
  repository access, revoke its registration token, and run the GitHub runner
  removal command on the host before decommissioning it.

## Codex integration

- [ ] **Connect only this repository to Codex cloud.** Navigation: open
  [Codex cloud](https://chatgpt.com/codex), sign in, connect GitHub when
  prompted, then open environment settings and create an environment. Exact
  values: repository `wishsoul/WiFiGuard-for-Mac`; environment name
  `WiFiGuard-for-Mac`; setup command `make governance-check`; no environment
  variables or secrets; agent internet access off. This follows the official
  [Codex cloud setup](https://developers.openai.com/codex/cloud). Verification:
  the environment shows only this repository and a read-only test task can run
  the governance gate without receiving credentials. Rollback: delete the
  environment, remove this repository from the Codex GitHub installation, and
  revoke the installation if no repository still uses it.

- [ ] **Enable Codex automatic code review.** Navigation: [Codex
  settings](https://chatgpt.com/codex/settings/code-review) → repository code
  review settings. Exact values: `Code review` on for
  `wishsoul/WiFiGuard-for-Mac`; `Automatic reviews` on; repository guidance
  comes from `AGENTS.md`. The official [GitHub code-review
  guide](https://developers.openai.com/codex/integrations/github) documents
  these toggles. Verification: first use `@codex review` on a Draft PR and
  confirm a standard GitHub review, then open a separate Draft PR and confirm
  automatic review without a trigger comment. Rollback: turn off **Automatic
  reviews**, then **Code review**, and remove repository access if no longer
  needed.

## First immutable Product Baseline

- [ ] **Create the first Baseline only after bootstrap merge.** Navigation:
  after the governance PR is squash-merged, update local `main`, create a new
  owner-reviewed branch, and add `docs/baselines/BL-v1.yaml` through a separate
  PR. Exact values: `id: BL-v1`; `created_at` in UTC RFC 3339 form; each of
  `prd_commit`, `ux_commit`, and `architecture_commit` is the full 40-character
  stable post-merge `main` commit that was reviewed; `accepted_adrs` lists only
  accepted ADR IDs (empty if none); `requirements` is the complete active ID
  set from `docs/product/requirements.yaml`. Verification: validate against
  `docs/baselines/baseline.schema.json`, run `make governance-check`, and obtain
  CODEOWNER review. Rollback: close the unmerged PR and delete its branch. A
  merged Baseline is immutable; supersede it with a new Baseline instead of
  editing history.
