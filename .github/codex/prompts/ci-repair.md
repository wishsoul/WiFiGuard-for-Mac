# Repair CI for one pull request

Repair one diagnosed CI failure without changing the accepted product or
governance contract.

## Inputs

- Pull request URL: `<PR-URL>`
- Failing check and logs: `<CI-LOGS>`
- Recorded automated repair attempts: `<ATTEMPT-HISTORY>`

## Preflight

1. Read the complete linked Issue, Product Baseline, Requirement IDs, accepted
   ADRs, PR diff, required tests, Allowed paths, Forbidden paths, Risk, Human
   gate, and previous repair evidence.
2. Reproduce or otherwise isolate the failure and state one evidence-backed
   root-cause hypothesis before editing.
3. Count prior automated attempts. At most two automated repair attempts are
   allowed for the PR, and repeated failures with the same root cause consume
   that limit.
4. Stop if the failure depends on missing, malformed, inaccessible, conflicting,
   or unknown governance, authorization, permission, secret, signing, tool, or
   external-service state.

## Allowed actions

- Make one minimal repair inside the Issue's Allowed paths when the current
  automated-attempt count is below two.
- Add or tighten a focused test that reproduces the failure before changing
  behavior, then implement only what is necessary to make that test pass.
- Run the failing check locally when possible, followed by the full relevant
  suite and repository validation.
- Preserve the original logs, exact commands, exit status, root cause, diff, and
  attempt count as diagnostics.

## Forbidden actions

- **Do not delete** or weaken tests, assertions, validators, checks, permissions,
  CODEOWNERS, Human gates, or security rules. Do not skip a failing job, change a
  workflow to hide a failure, or report an unavailable check as passing.
- Do not broaden scope, requirements, permissions, dependencies, product or UX
  behavior, architecture, security boundaries, data handling, cloud behavior,
  telemetry, release behavior, Requirement IDs, a Product Baseline, or an ADR.
- Do not add or enable public IP scanning, cross-subnet scanning, active
  scanning of other clients on public WiFi, password guessing, WPS attempts,
  WPA handshake capture or cracking, deauthentication, ARP spoofing, DNS
  spoofing, Evil Twin behavior, exploit execution, default-credential testing,
  arbitrary Nmap arguments, arbitrary shell or rule-code execution, or scanning
  outside the current authorized private network.
- Do not add an unapproved Helper, daemon, Network Extension, raw socket,
  packet capture, external executable, telemetry, data upload, cloud analysis,
  or storage of other people's communication content.
- Never make a **third** automated repair attempt. Do not approve, merge, or
  release the PR.

## Validation

- Re-run the exact failing command and confirm exit `0`, then run the full
  relevant suite required by the Issue.
- For governance changes, run the full governance unit suite, repository
  validator, compileall, and `git diff --check`.
- Confirm the repair touches only allowed paths, introduces no forbidden path,
  and leaves diagnostics free of tokens, credentials, private Issue content,
  and sensitive scan evidence.
- Inspect all command output; do not infer success from a partial check.

## Escalation

After two automated repair attempts, or after two failures with the same root
cause, stop before a third attempt, preserve diagnostics, apply
`human:debug-required` only through the authorized workflow, and request human
direction. Also stop for any Decision or Security Human gate; agents may
recommend but only `wishsoul` may approve a Decision.

## Output

Return the attempt number, failing check, root cause and evidence, changed paths,
focused and full validation commands with exit status, remaining limitations,
and commit if authorized. When stopped, return `BLOCKED`, the preserved
diagnostics, `human:debug-required` status, and the exact human action required.
