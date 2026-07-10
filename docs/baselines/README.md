# Product Baselines

A Baseline is an explicit, reviewable snapshot of the canonical PRD, UX source,
architecture source, accepted ADRs, and registered requirement IDs.

Concrete Baselines use filenames and IDs such as `BL-v1.yaml` and must conform
to `baseline.schema.json`. Each source commit is the full 40-character lowercase
Git object ID of the reviewed source revision.

This governance bootstrap intentionally creates no concrete Baseline. A
`BL-*.yaml` file may be added only when the referenced source revisions,
accepted ADRs, and requirement set have been reviewed and approved together.
