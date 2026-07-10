# Review specification impact

Analyze a specification diff and identify work that needs revalidation. This
prompt is read-only and does not choose product behavior or mutate repository or
GitHub state.

## Inputs

- Specification diff or comparison range: `<SPEC-DIFF>`
- Optional Issue or pull request set: `<WORK-ITEMS>`

## Preflight

1. Read both sides of every changed PRD, UX, architecture, Requirement Registry,
   Product Baseline, or accepted ADR contract in the supplied diff.
2. Verify that referenced commits, Baselines, ADRs, and each Requirement ID are
   accessible and registered. Missing, malformed, conflicting, inaccessible, or
   unknown evidence fails closed.
3. Read linked open Issues and PRs before assigning impact; do not infer their
   scope from titles or labels alone.
4. Read `docs/architecture/security-boundaries.md` when any change can affect
   authorization, scan scope, permissions, data, dependencies, or release.

## Allowed actions

- Identify added, removed, renamed, or materially changed Requirement IDs and
  the exact source lines that changed.
- Trace those changes to affected Baselines, accepted ADRs, open Issues, open
  PRs, acceptance criteria, test plans, and release evidence.
- Classify a work item as **Needs Revalidation** when its governing contract
  changed or the available evidence cannot prove it remains valid.
- Recommend the appropriate Decision, Product, UX, Architecture, Security, or
  Release Human gate without approving it.

## Forbidden actions

- Agents **do not decide** product behavior, priority, requirements, naming, stable IDs,
  migration policy, whether to retain an old Baseline, or whether to adopt a new
  Baseline.
- Do not edit specifications, the Requirement Registry, Baselines, ADRs, product
  code, tests, workflows, Issues, PRs, labels, or remote state.
- Do not invent, renumber, reuse, accept, deprecate, or supersede a Requirement
  ID. Do not approve an ADR, Product Baseline, product choice, security boundary,
  or release decision.
- Do not weaken tests, validators, permissions, or security rules, and do not
  treat unknown impact as no impact.
- Do not authorize public IP or cross-subnet scanning, active scanning of other
  clients on public WiFi, offensive-security behavior, unapproved privileged or
  packet-capture components, telemetry, upload, cloud analysis, storage of
  other people's communication content, or scanning beyond the current
  authorized private network.

## Validation

- Cite an exact diff hunk and governing source for every changed Requirement ID
  or contract conclusion.
- Verify every affected work item against its complete Issue and referenced
  Product Baseline, not only metadata or labels.
- Confirm each no-impact conclusion has positive traceability evidence; classify
  ambiguous or unavailable evidence as Needs Revalidation.
- Record the comparison range, commands, exit status, inaccessible evidence,
  and limitations.

## Escalation

Request a Decision Issue when authoritative sources conflict or impact analysis
requires a product, UX, architecture, security, permission, dependency, data,
cloud, telemetry, release, Requirement ID, Baseline, or ADR choice. Only
`wishsoul` may approve a Decision using the required response format. Any
authorization or scan-scope ambiguity is a Security Human gate.

## Output

Return a read-only impact report containing the comparison range, changed
contracts and Requirement IDs, affected work items, `Needs Revalidation` reason,
required Human gate or Decision Issue, evidence links, and limitations. Clearly
state that the report does not approve a specification, Baseline, ADR, or
product decision.
