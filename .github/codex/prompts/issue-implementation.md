# Implement one ready Issue

Implement exactly one ready Issue without changing its product, security, or
governance contract.

## Inputs

- Issue URL: `<ISSUE-URL>`

## Preflight

1. Read the complete Issue and verify its Objective, Product Baseline,
   Requirement IDs, Context, In scope, Out of scope, Acceptance criteria, Test
   requirements, Allowed paths, Forbidden paths, Dependencies, Risk, Human
   gate, and Completion evidence.
2. Resolve authority in this order: the Current Issue, its referenced Product
   Baseline, accepted ADRs referenced by that Baseline, canonical product/UX/
   architecture documents and the Requirement Registry, existing code and
   tests, then agent assumptions.
3. Verify the branch, worktree, dependency state, and repository status. Stop
   when the Issue is not ready or any required governance input is missing,
   malformed, inaccessible, conflicting, or unknown.
4. Read `docs/architecture/security-boundaries.md` and confirm that the work is
   limited to the current authorized private network and permissions explicitly
   granted by the user and the Issue.

## Allowed actions

- Treat the Issue's `Allowed paths` field as the **Allowed Paths** contract and
  edit only those paths.
- Add focused tests and implement the minimum change needed to satisfy the
  accepted scope and acceptance criteria.
- For behavior changes, write the failing test, observe the expected failure,
  implement the minimum change, and rerun the focused and full relevant suites.
- Record exact commands, exit status, outputs, limitations, unresolved
  decisions, and the final diff as Completion evidence.
- Create intentional commits and a **Draft PR** only when the Issue authorizes
  those actions.

## Forbidden actions

- Do not broaden requirements, scope, permissions, dependencies, data handling,
  cloud behavior, telemetry, release behavior, Requirement IDs, the Product
  Baseline, or accepted ADRs.
- Do not edit a forbidden path, bypass a Human gate, approve a Decision, weaken
  or skip a validator, test, assertion, permission, or security rule, or change
  a workflow to conceal a failure.
- Do not add or enable public IP scanning, cross-subnet scanning, active
  scanning of other clients on public WiFi, password guessing, WPS attempts,
  WPA handshake capture or cracking, deauthentication, ARP spoofing, DNS
  spoofing, Evil Twin behavior, exploit execution, default-credential testing,
  arbitrary Nmap arguments, or arbitrary shell or rule-code execution.
- Do not add an unapproved Helper, daemon, Network Extension, raw socket,
  packet capture, external executable, telemetry, data upload, or cloud
  analysis. Do not store other people's communication content or scan outside
  the current authorized private network.
- Do not mark a PR ready, approve it, merge it, push implementation directly to
  `main`, configure repository release controls, or publish a release.

## Validation

- Run the exact tests required by the Issue, then the full relevant suite.
- For governance work, also run:

  ```bash
  python3 -m unittest discover -s Tests/Governance -v
  python3 scripts/governance/validate_repository.py --root .
  python3 -m compileall scripts Tests
  git diff --check
  ```

- Inspect every exit status and output. A missing project, build target, tool,
  credential, permission, or external service is a limitation or blocker, not
  passing evidence.
- Confirm every changed path is allowed and no forbidden path changed.

## Escalation

Stop and request a **Decision Issue** when the authority chain does not
determine an answer, authoritative sources conflict, or continuing would change
product behavior, UX, architecture, security boundaries, permissions,
dependencies, data handling, cloud behavior, telemetry, release behavior,
Requirement IDs, a Product Baseline, or an accepted ADR. Only `wishsoul` may
approve a decision using `DECISION: A`, `DECISION: B`, or `DECISION: C`.
Unknown authorization or security state must fail closed.

## Output

Return either:

- `BLOCKED`, with the exact missing evidence or Decision Issue required and the
  last verified state; or
- `IMPLEMENTED`, with the linked Issue, Product Baseline, Requirement IDs,
  changed paths, tests and exit status, limitations, decisions, commit, and
  Draft PR URL if creation was authorized.
