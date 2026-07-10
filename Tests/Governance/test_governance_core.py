import unittest

from scripts.governance.governance_core import (
    ValidationResult,
    extract_markdown_section,
    normalize_repo_path,
    parse_metadata_values,
    parse_requirement_ids,
    path_matches,
)


class GovernanceCoreTests(unittest.TestCase):
    def test_extracts_exact_markdown_section(self) -> None:
        body = "## Objective\nBuild it.\n\n## Risk\nMedium\n"
        self.assertEqual(extract_markdown_section(body, "Objective"), "Build it.")

    def test_metadata_values_support_bullets(self) -> None:
        body = "## Product baseline\n- Baseline: BL-v0.3\n- Requirements: FR-001, NFR-SEC-004\n"
        self.assertEqual(parse_metadata_values(body, "Baseline"), ["BL-v0.3"])

    def test_requirement_parser_preserves_order_and_deduplicates(self) -> None:
        value = "FR-001, FR-WIFI-001, NFR-SEC-004, FR-001"
        self.assertEqual(
            parse_requirement_ids(value),
            ["FR-001", "FR-WIFI-001", "NFR-SEC-004"],
        )

    def test_repo_path_rejects_parent_traversal(self) -> None:
        with self.assertRaises(ValueError):
            normalize_repo_path("docs/../AGENTS.md")

    def test_directory_glob_matches_descendants(self) -> None:
        self.assertTrue(path_matches("docs/product/PRD.md", "docs/**"))
        self.assertFalse(path_matches("Package.swift", "docs/**"))

    def test_validation_result_serializes_stably(self) -> None:
        result = ValidationResult()
        result.error("missing_field", "Objective", "Objective is required")
        self.assertFalse(result.ok)
        self.assertEqual(result.to_dict()["errors"][0]["code"], "missing_field")


if __name__ == "__main__":
    unittest.main()
