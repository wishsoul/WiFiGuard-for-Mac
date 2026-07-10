# Architecture Decision Records

Architecture Decision Records (ADRs) capture decisions that affect product
boundaries, dependencies, security capabilities, or an accepted Baseline.

## Workflow

1. Copy `TEMPLATE.md` to `ADR-NNNN.md` and allocate the next unused identifier.
2. Open the decision issue referenced by `decision_issue`.
3. Keep the ADR in `Proposed` status while alternatives and impacts are reviewed.
4. Record the approver and decision time when the ADR becomes `Accepted`.
5. Update any affected Baseline explicitly; accepting an ADR does not silently
   modify an existing Baseline.

Allowed statuses are `Proposed`, `Accepted`, `Deprecated`, and `Superseded`.
Metadata must conform to `adr.schema.json`. Superseding an ADR creates a new ADR
and preserves the old record in Git history.
