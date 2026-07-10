# Dependency rules

These rules define the allowed production dependency direction for WiFiGuard.
They are architectural constraints, not optional implementation guidance.

## Mandatory direction

`App → Application → Policy Gateway → Collectors/Scanners → Evidence → Rule/Risk → Storage/Reporting`

Dependencies and calls MUST flow from left to right. A layer may depend on its
own types and on types to its right only through an interface owned by the
calling boundary. Reverse dependencies require an accepted ADR before they are
introduced.

## Policy Gateway

Collectors and scanners MUST NOT bypass Policy Gateway. Every operation that
discovers, probes, or inspects a target MUST enter through Policy Gateway so
scope, authorization, safety, and capability policy can be evaluated before the
operation begins.

The App and Application layers MUST NOT invoke a collector or scanner directly.
Collectors and scanners MUST NOT weaken, reinterpret, or expand the target scope
approved by Policy Gateway.

## Evidence and decisions

Collectors and scanners produce observations as Evidence. Rule/Risk consumes
Evidence and produces findings or scores; it MUST NOT perform collection.
Storage/Reporting persists or renders those outputs and MUST NOT initiate scans.

Any proposed exception requires an accepted ADR that documents the dependency,
its security impact, and its Baseline impact.
