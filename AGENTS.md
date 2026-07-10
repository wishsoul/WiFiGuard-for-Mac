# WiFiGuard agent policy

## Source of truth priority

Resolve instructions in this order, from highest to lowest authority:

1. The Current Issue, including its accepted scope, acceptance criteria, allowed paths, forbidden paths, Risk, and Human gate.
2. The Issue's referenced Product Baseline.
3. accepted ADRs referenced by that Baseline.
4. `docs/architecture/**`, `docs/ux/**`, and the registered requirements in `docs/product/**`.
5. Existing implementation and tests.
6. Agent assumptions.

When sources conflict, stop and escalate. Never silently choose the lower-priority source or invent a missing Baseline, Requirement ID, ADR, product rule, or security rule.

## Required task protocol

Before editing, read the complete Issue and verify its Objective, Baseline, Requirements, Context, In scope, Out of scope, Acceptance criteria, Test requirements, Allowed paths, Forbidden paths, Dependencies, Risk, Human gate, and Completion evidence.

- Work on one ready Issue at a time and stay inside its allowed paths.
- Treat forbidden paths as absolute prohibitions.
- Verify the branch, worktree, dependency state, and repository status before changing files.
- Use test-driven development for behavior changes: write the failing test, observe the expected failure, implement the minimum change, and re-run the focused and full relevant suites.
- Every validator and automation boundary must fail closed on missing, malformed, inaccessible, or unknown governance input.
- Do not weaken, delete, skip, or bypass tests, assertions, validators, checks, permissions, or security rules to obtain a passing result.
- Record exact commands, outputs, limitations, unresolved decisions, and the final diff as Completion evidence.

## Mandatory decision escalation

Stop implementation and request a Decision Issue when the source-of-truth chain does not determine an answer, when two authoritative sources conflict, or when work would change product behavior, UX, architecture, security boundaries, permissions, dependencies, data handling, cloud behavior, telemetry, release behavior, Requirement IDs, a Product Baseline, or an accepted ADR.

Only `wishsoul` may approve a Decision, using `DECISION: A`, `DECISION: B`, or `DECISION: C`. An agent recommendation is not approval. Unknown state remains blocked; do not guess, self-approve, or continue around the Human gate.

## Security boundaries

`docs/architecture/security-boundaries.md` is mandatory. Work must remain limited to the current authorized private network and the permissions explicitly granted by the user and the Current Issue.

Do not add or enable public IP scanning, cross-subnet scanning, active scanning of other clients on public WiFi, password guessing, WPS attempts, WPA handshake capture or cracking, deauthentication, ARP spoofing, DNS spoofing, Evil Twin behavior, exploit execution, default-credential testing, arbitrary Nmap arguments, or arbitrary shell or rule-code execution.

Do not add an unapproved Helper, daemon, Network Extension, raw socket, packet capture, external executable, telemetry, data upload, or cloud analysis. Do not store other people's communication content. Never print tokens, credentials, private Issue content, or sensitive scan evidence in logs.

Any ambiguity about authorization, scan scope, permissions, data, dependencies, or release impact is a mandatory Security Human gate and must fail closed.

## Allowed behavior

- Read the repository and linked read-only evidence needed to understand the Current Issue.
- Edit only the paths allowed by the Current Issue.
- Add focused tests and run local verification commands.
- Create a scoped branch, intentional commits, and a Draft PR when the Current Issue authorizes those actions.
- Report blockers, risks, limitations, and decision points without changing external state beyond the authorized workflow.

## Forbidden behavior

- Do not broaden requirements, scope, permissions, dependencies, or security capabilities.
- Do not edit canonical product documents, create or modify a Product Baseline, change Requirement IDs, or accept an ADR without the required owner-reviewed Issue and Human gate.
- Do not directly push implementation to `main`, bypass governance, falsify evidence, or report an unavailable build or test as passing.
- Do not approve or merge your own pull request.
- Do not configure Rulesets, Required Checks, Projects, Environments, secrets, signing, or release credentials unless an explicit owner-approved task authorizes it.
- Do not publish a release.

## AI loop limits

Automated CI repair is limited to at most two automated repair attempts. After two failures with the same root cause, stop before a third attempt, preserve the diagnostics, apply `human:debug-required` through the authorized workflow, and request human direction.

Do not repeat an unchanged action expecting a different result. Do not create recursive agent, comment, Issue, PR, digest, or workflow loops. Stable markers and idempotent updates are required for automation-generated state.

## Completion commands

Run the exact tests required by the Current Issue, followed by the full relevant suite. For governance changes, the minimum completion commands are:

```bash
python3 -m unittest discover -s Tests/Governance -v
python3 scripts/governance/validate_repository.py --root .
python3 -m compileall scripts Tests
git diff --check
```

Inspect every command's exit status and output. A missing product project, build target, tool, credential, permission, or external service is a limitation or blocker, never passing evidence.

## Pull request rules

- Every implementation PR must link the Current Issue and state Product Baseline, Requirement IDs, Risk, Human gate, Scope, Test evidence, Limitations, and Decisions using the repository template.
- Keep implementation PRs in Draft until validation passes and the required human review occurs.
- Changed paths must be inside Allowed paths and outside Forbidden paths.
- Product, UX, architecture, security, dependency, Baseline, ADR, and release changes require their named Human gate and CODEOWNER review.
- Never dismiss failing checks, remove coverage, or alter a workflow to conceal a product or governance failure.
- Agents may recommend; only authorized humans approve. Do not mark a PR ready, approve it, merge it, or release from it unless the Current Issue explicitly authorizes that action and all human gates are complete. The no-self-approval rule always applies.

## Codebase Knowledge Graph

<!-- codebase-memory-mcp:start -->
# Codebase Knowledge Graph (codebase-memory-mcp)

This project uses codebase-memory-mcp to maintain a knowledge graph of the codebase.
ALWAYS prefer MCP graph tools over grep/glob/file-search for code discovery.

## Priority Order
1. `search_graph` — find functions, classes, routes, variables by pattern
2. `trace_path` — trace who calls a function or what it calls
3. `get_code_snippet` — read specific function/class source code
4. `query_graph` — run Cypher queries for complex patterns
5. `get_architecture` — high-level project summary

## When to fall back to grep/glob
- Searching for string literals, error messages, config values
- Searching non-code files (Dockerfiles, shell scripts, configs)
- When MCP tools return insufficient results

## Examples
- Find a handler: `search_graph(name_pattern=".*OrderHandler.*")`
- Who calls it: `trace_path(function_name="OrderHandler", direction="inbound")`
- Read source: `get_code_snippet(qualified_name="pkg/orders.OrderHandler")`
<!-- codebase-memory-mcp:end -->
