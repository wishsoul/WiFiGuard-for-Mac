import unittest

from scripts.governance.detect_spec_impact import (
    compare_requirement_blocks,
    detect_spec_impact,
)


class DetectSpecImpactTests(unittest.TestCase):
    def test_requirement_blocks_report_added_removed_and_modified_ids(self) -> None:
        base = """# PRD
### FR-001 First
Old text.

### FR-002 Second
Removed text.
"""
        head = """# PRD
### FR-001 First
New text.

### FR-003 Third
Added text.
"""
        kinds = {
            change.requirement_id: change.kind
            for change in compare_requirement_blocks(base, head)
        }
        self.assertEqual(
            kinds,
            {"FR-001": "modified", "FR-002": "removed", "FR-003": "added"},
        )

    def test_registry_blocks_are_compared(self) -> None:
        base = """requirements:
  - id: FR-001
    title: Old
  - id: FR-002
    title: Stable
"""
        head = """requirements:
  - id: FR-001
    title: New
  - id: FR-002
    title: Stable
"""
        self.assertEqual(
            [(item.requirement_id, item.kind) for item in compare_requirement_blocks(base, head)],
            [("FR-001", "modified")],
        )

    def test_ux_change_without_requirement_id_requires_full_revalidation(self) -> None:
        impact = detect_spec_impact({"docs/ux/UX.md": ("old", "new")})
        self.assertTrue(impact.requires_full_revalidation)
        self.assertEqual(impact.changes, ())

    def test_architecture_change_with_ids_marks_them_modified(self) -> None:
        impact = detect_spec_impact(
            {"docs/architecture/architecture.md": ("FR-001 old", "FR-001 new")}
        )
        self.assertFalse(impact.requires_full_revalidation)
        self.assertEqual(
            [(item.requirement_id, item.kind) for item in impact.changes],
            [("FR-001", "modified")],
        )

    def test_no_changes_have_no_ids_or_full_revalidation(self) -> None:
        impact = detect_spec_impact(
            {
                "docs/product/PRD.md": ("same", "same"),
                "docs/ux/UX.md": ("same", "same"),
            }
        )
        self.assertEqual(impact.changes, ())
        self.assertFalse(impact.requires_full_revalidation)


if __name__ == "__main__":
    unittest.main()
