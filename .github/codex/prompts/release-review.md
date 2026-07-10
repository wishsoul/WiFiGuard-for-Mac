# Review release readiness

Analyze release readiness and provide a bounded recommendation. This prompt
cannot approve, create, publish, or otherwise perform a release.

## Inputs

- Version or milestone: `<VERSION>`

## Preflight

1. Resolve the version or milestone to its Product Baseline, accepted ADRs,
   registered Requirement IDs, linked Issues and PRs, Risk and Human gates,
   test plan, build artifacts, checks, limitations, and release evidence.
2. Verify that every linked Issue is complete, every required check is current,
   every required human approval belongs to an authorized human, and no Decision
   or revalidation gate remains open.
3. Read `docs/architecture/security-boundaries.md` and verify authorization,
   permissions, scan scope, data handling, dependencies, and release impact.
4. Treat missing, malformed, inaccessible, stale, conflicting, or unknown
   evidence as blocking and therefore No-Go.

## Allowed actions

- Read and analyze local repository state and read-only release, Issue, PR,
  check, artifact, and approval evidence.
- Run non-mutating local validation required by the release test plan.
- Produce a **Go / No-Go** recommendation with traceable evidence. A Go
  recommendation is analysis only and is not approval to release.
- Identify the exact owner, Human gate, evidence, or corrective Issue needed to
  remove each blocker.

## Forbidden actions

- This prompt analyzes only: **do not release**, approve, self-approve, mark a PR
  ready, merge, tag, sign, notarize, upload, publish, deploy, create release
  artifacts, configure an Environment or repository setting, or access/change
  secrets or credentials.
- Do not claim a missing build target, signing identity, notarization result,
  credential, permission, artifact, check, or external service passed.
- Do not waive a blocker, Human gate, failed check, unresolved limitation,
  Decision, revalidation requirement, test, validator, CODEOWNER, permission, or
  security rule.
- Do not broaden or decide product behavior, UX, architecture, security,
  permissions, dependencies, data handling, cloud behavior, telemetry,
  Requirement IDs, a Product Baseline, or an accepted ADR.
- Do not authorize public IP or cross-subnet scanning, active scanning of other
  clients on public WiFi, offensive-security behavior, unapproved privileged or
  packet-capture components, telemetry, upload, cloud analysis, storage of
  other people's communication content, or scanning outside the current
  authorized private network.

## Validation

- Run the exact release-review and test-plan commands, then the full relevant
  suite; inspect every exit status and complete output.
- Trace every included change to a ready Issue, registered Requirement ID,
  Product Baseline, accepted ADR when applicable, passing required checks, and
  completed Human gate.
- Verify artifacts, security/privacy boundaries, known limitations, rollback or
  recovery evidence, and release notes when the governing release plan requires
  them.
- Record unavailable tools or external evidence as blockers, never passing
  evidence.

## Escalation

Return No-Go and request the named authorized human when a Product, UX,
Architecture, Security, or Release gate is incomplete, or when a Decision Issue
is unresolved. Only `wishsoul` may approve a Decision; only the authorized
release owner may approve or publish a release. Unknown authorization,
permission, security, signing, or release state fails closed.

## Output

Return exactly one recommendation heading: `Go` or `No-Go`. Then list the
version, Product Baseline, Requirement IDs, verified checks and commands with
exit status, required approvals, blockers, limitations, and evidence. State
explicitly that `Go` is advisory only and does not approve or publish the
release.
