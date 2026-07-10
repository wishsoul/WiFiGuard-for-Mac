import unittest

from scripts.governance.validate_traceability import validate_traceability


class ValidateTraceabilityTests(unittest.TestCase):
    def test_prd_change_requires_registry_and_changelog(self) -> None:
        result = validate_traceability({"docs/product/PRD.md"})
        self.assertFalse(result.ok)
        self.assertEqual(
            [error.code for error in result.errors],
            ["missing_traceability_change", "missing_traceability_change"],
        )

    def test_complete_prd_change_set_passes(self) -> None:
        result = validate_traceability(
            {
                "docs/product/PRD.md",
                "docs/product/requirements.yaml",
                "docs/product/changelog.md",
            }
        )
        self.assertTrue(result.ok)

    def test_registry_change_requires_changelog(self) -> None:
        result = validate_traceability({"docs/product/requirements.yaml"})
        self.assertIn(
            "missing_traceability_change", [error.code for error in result.errors]
        )

    def test_ux_or_architecture_change_requires_changelog(self) -> None:
        result = validate_traceability({"docs/ux/UX.md"})
        self.assertIn(
            "missing_traceability_change", [error.code for error in result.errors]
        )

    def test_incomplete_concrete_baseline_is_rejected(self) -> None:
        path = "docs/baselines/BL-v0.3.yaml"
        result = validate_traceability(
            {path},
            {path: "id: BL-v0.3\nrequirements:\n  - FR-001\n"},
            frozenset({"FR-001"}),
        )
        self.assertIn("invalid_baseline", [error.code for error in result.errors])

    def test_unknown_baseline_requirement_is_rejected(self) -> None:
        path = "docs/baselines/BL-v0.3.yaml"
        document = "\n".join(
            (
                "id: BL-v0.3",
                "created_at: 2026-07-10T00:00:00Z",
                "prd_commit: " + "0" * 40,
                "ux_commit: " + "0" * 40,
                "architecture_commit: " + "0" * 40,
                "accepted_adrs: []",
                "requirements:",
                "  - FR-999",
            )
        )
        result = validate_traceability(
            {path}, {path: document}, frozenset({"FR-001"})
        )
        self.assertIn("unknown_requirement", [error.code for error in result.errors])

    def test_unsafe_changed_path_fails_closed(self) -> None:
        result = validate_traceability({"docs/../Package.swift"})
        self.assertIn("invalid_path", [error.code for error in result.errors])


if __name__ == "__main__":
    unittest.main()
