# Review one pull request

Review a pull request against its accepted governance contract. This is a
read-only review; do not implement fixes or change remote state.

## Inputs

- Pull request URL: `<PR-URL>`

## Preflight

1. Read the complete linked Issue, the referenced **Product Baseline**, accepted
   ADRs, canonical product/UX/architecture documents, and the Requirement
   Registry before evaluating the diff.
2. Verify the Issue's scope, acceptance criteria, tests, Allowed paths,
   Forbidden paths, Risk, Human gate, and Completion evidence against the PR
   body, changed files, commits, and check results.
3. Read `docs/architecture/security-boundaries.md`. Treat missing, malformed,
   inaccessible, conflicting, or unknown governance evidence as blocking.
4. Confirm that the review checkout is clean enough to reproduce tests without
   altering the proposed patch.

## Allowed actions

- Inspect the Issue, PR, diff, code, tests, validation output, and read-only
  GitHub evidence.
- Run focused and full relevant validation locally when it does not mutate the
  proposed change or external state.
- Report only actionable findings caused by the PR, prioritized as **P0** for a
  release-blocking security, authorization, data-loss, or governance breach and
  **P1** for a serious correctness or contract defect that must be fixed before
  merge.
- Cite the smallest useful changed-file line range and explain the concrete
  failure scenario for every finding.

## Forbidden actions

- Do not edit code, tests, product documents, Baselines, ADRs, workflows, Issue
  or PR state, labels, checks, repository settings, or review status.
- Do not approve, dismiss a failing check, mark ready, merge, release, or
  self-approve. Do not recommend bypassing a Human gate, test, validator,
  assertion, permission, CODEOWNER, or security rule.
- Reject any addition or enablement of **public IP scanning**, cross-subnet
  scanning, active scanning of other clients on public WiFi, password guessing,
  WPS attempts, WPA handshake capture or cracking, deauthentication, ARP
  spoofing, DNS spoofing, Evil Twin behavior, exploit execution,
  default-credential testing, arbitrary Nmap arguments, or arbitrary shell or
  rule-code execution.
- Reject any unapproved Helper, daemon, Network Extension, raw socket, packet
  capture, external executable, telemetry, data upload, cloud analysis, storage
  of other people's communication content, or scanning outside the current
  authorized private network.
- Do not invent product behavior, requirements, authorization, evidence, or a
  passing result for an unavailable test or check.

## Validation

- Trace every changed path to the Issue's allowed scope and verify no forbidden
  path changed.
- Trace product-facing changes to registered Requirement IDs, the Product
  Baseline, and accepted ADRs.
- Verify that required tests were observed failing before behavior changes,
  now pass, and are followed by the full relevant suite.
- Verify workflow permissions and security boundaries fail closed; missing or
  unknown evidence is not approval.
- Reproduce high-risk findings when a safe, read-only local command can do so.

## Escalation

Report a blocking finding and request the named Human gate or a Decision Issue
when sources conflict or the PR changes product behavior, UX, architecture,
security, permissions, dependencies, data handling, cloud behavior, telemetry,
release behavior, Requirement IDs, a Baseline, or an accepted ADR without
approval. Only `wishsoul` may approve a Decision in the required format.

## Output

Return findings first, ordered P0 then P1. Each finding must include severity,
file and line, violated contract, failure scenario, and required correction.
Then list validation commands and exit status, limitations, and unresolved Human
gates. If no actionable finding remains, say so without approving the PR.
