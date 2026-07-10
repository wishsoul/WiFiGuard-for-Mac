import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.governance.detect_spec_impact import (
    _load_git_documents,
    compare_requirement_blocks,
    detect_spec_impact,
)


class DetectSpecImpactTests(unittest.TestCase):
    def test_git_mode_treats_rename_out_of_governed_tree_as_deletion(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*arguments: str) -> str:
                completed = subprocess.run(
                    ["git", *arguments],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                return completed.stdout.strip()

            git("init", "-q")
            git("config", "user.email", "governance@example.invalid")
            git("config", "user.name", "Governance Test")
            governed = root / "docs/adr/ADR-0001.md"
            governed.parent.mkdir(parents=True)
            governed.write_text("# ADR-0001\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "base")
            base = git("rev-parse", "HEAD")

            git("mv", "docs/adr/ADR-0001.md", "archived-ADR-0001.md")
            git("commit", "-qm", "rename out")
            head = git("rev-parse", "HEAD")

            previous = Path.cwd()
            try:
                os.chdir(root)
                documents = _load_git_documents(base, head)
            finally:
                os.chdir(previous)

        self.assertEqual(set(documents), {"docs/adr/ADR-0001.md"})
        self.assertEqual(documents["docs/adr/ADR-0001.md"][1], "")
        self.assertTrue(detect_spec_impact(documents).requires_full_revalidation)

    def test_git_mode_discovers_every_changed_governed_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*arguments: str) -> str:
                completed = subprocess.run(
                    ["git", *arguments],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                return completed.stdout.strip()

            git("init", "-q")
            git("config", "user.email", "governance@example.invalid")
            git("config", "user.name", "Governance Test")
            base_documents = {
                "docs/product/changelog.md": "base product\n",
                "docs/architecture/security-boundaries.md": "base security\n",
                "docs/architecture/deleted.md": "deleted later\n",
                "README.md": "base unrelated\n",
            }
            for relative, content in base_documents.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "base")
            base = git("rev-parse", "HEAD")

            (root / "docs/product/changelog.md").write_text(
                "head product\n", encoding="utf-8"
            )
            (root / "docs/architecture/security-boundaries.md").write_text(
                "head security\n", encoding="utf-8"
            )
            (root / "docs/architecture/deleted.md").unlink()
            additions = {
                "docs/ux/flows/onboarding.md": "new ux\n",
                "docs/adr/ADR-0001.md": "new adr\n",
                "docs/baselines/BL-v1.yaml": "new baseline\n",
            }
            for relative, content in additions.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            (root / "README.md").write_text("head unrelated\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "head")
            head = git("rev-parse", "HEAD")

            previous = Path.cwd()
            try:
                os.chdir(root)
                documents = _load_git_documents(base, head)
            finally:
                os.chdir(previous)

        self.assertEqual(
            set(documents),
            {
                "docs/product/changelog.md",
                "docs/ux/flows/onboarding.md",
                "docs/architecture/security-boundaries.md",
                "docs/architecture/deleted.md",
                "docs/adr/ADR-0001.md",
                "docs/baselines/BL-v1.yaml",
            },
        )
        self.assertEqual(documents["docs/ux/flows/onboarding.md"][0], "")
        self.assertEqual(documents["docs/architecture/deleted.md"][1], "")

    def test_high_risk_and_unattributed_governed_changes_require_full_revalidation(self) -> None:
        cases = {
            "product": "docs/product/changelog.md",
            "ux": "docs/ux/flows/onboarding.md",
            "architecture": "docs/architecture/other.md",
            "security boundary": "docs/architecture/security-boundaries.md",
            "dependency rule": "docs/architecture/dependency-rules.md",
            "ADR": "docs/adr/ADR-0001.md",
            "Baseline": "docs/baselines/BL-v1.yaml",
        }
        for name, path in cases.items():
            with self.subTest(group=name):
                impact = detect_spec_impact({path: ("FR-001 old", "FR-001 new")})
                if name in {"security boundary", "dependency rule", "ADR", "Baseline"}:
                    self.assertTrue(impact.requires_full_revalidation)
                else:
                    self.assertEqual(
                        [change.requirement_id for change in impact.changes],
                        ["FR-001"],
                    )

        unattributed = detect_spec_impact(
            {"docs/product/changelog.md": ("old", "new")}
        )
        self.assertTrue(unattributed.requires_full_revalidation)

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
