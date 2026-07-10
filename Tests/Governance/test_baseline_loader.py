from pathlib import Path
import os
import tempfile
import unittest

from scripts.governance.baseline_loader import (
    BaselineValidationError,
    load_baseline_document,
    load_baseline_ids,
)


def valid_baseline(
    *,
    baseline_id: str = "BL-v1",
    requirements: tuple[str, ...] = ("FR-001", "NFR-SEC-004"),
) -> str:
    requirement_lines = "\n".join(f"  - {item}" for item in requirements)
    return (
        f"id: {baseline_id}\n"
        'created_at: "2026-07-10T00:00:00Z"\n'
        f"prd_commit: {'a' * 40}\n"
        f"ux_commit: {'b' * 40}\n"
        f"architecture_commit: {'c' * 40}\n"
        "accepted_adrs:\n"
        "  - ADR-0001\n"
        "requirements:\n"
        f"{requirement_lines}\n"
    )


class BaselineLoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.known = frozenset({"FR-001", "NFR-SEC-004"})

    def test_valid_document_and_directory_are_accepted(self) -> None:
        baseline = load_baseline_document(
            valid_baseline(), expected_id="BL-v1", known_requirements=self.known
        )
        self.assertEqual(baseline.id, "BL-v1")
        self.assertEqual(baseline.requirements, ("FR-001", "NFR-SEC-004"))

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "BL-v1.yaml"
            path.write_text(valid_baseline(), encoding="utf-8")
            self.assertEqual(
                load_baseline_ids(Path(directory), self.known), frozenset({"BL-v1"})
            )

    def test_strict_contract_rejects_malformed_values_and_structure(self) -> None:
        canonical = valid_baseline()
        invalid_documents = {
            "malformed YAML": "id: BL-v1\nrequirements: [\n",
            "unknown field": canonical + "unknown: true\n",
            "duplicate root field": canonical + "id: BL-v1\n",
            "duplicate Requirement": canonical.replace(
                "  - NFR-SEC-004\n", "  - FR-001\n"
            ),
            "unknown Requirement": canonical.replace("NFR-SEC-004", "FR-999"),
            "bad hash": canonical.replace("a" * 40, "A" * 40),
            "bad date": canonical.replace(
                "2026-07-10T00:00:00Z", "10 July 2026"
            ),
            "bad ID": canonical.replace("BL-v1", "baseline-1", 1),
            "bad ADR": canonical.replace("ADR-0001", "ADR-DRAFT-1"),
            "duplicate ADR": canonical.replace(
                "  - ADR-0001\n", "  - ADR-0001\n  - ADR-0001\n"
            ),
            "wrong list type": canonical.replace(
                "accepted_adrs:\n  - ADR-0001", "accepted_adrs: ADR-0001"
            ),
            "multi document": canonical + "---\nid: BL-v2\n",
        }
        for name, document in invalid_documents.items():
            with self.subTest(case=name):
                with self.assertRaises(BaselineValidationError):
                    load_baseline_document(
                        document,
                        expected_id="BL-v1",
                        known_requirements=self.known,
                    )

    def test_invalid_document_never_becomes_a_known_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "BL-v1.yaml").write_text(valid_baseline(), encoding="utf-8")
            (root / "BL-v2.yaml").write_text("id: BL-v2\n", encoding="utf-8")
            with self.assertRaises(BaselineValidationError):
                load_baseline_ids(root, self.known)

    def test_missing_yaml_parser_fails_closed(self) -> None:
        original_path = os.environ.get("PATH")
        try:
            os.environ["PATH"] = ""
            with self.assertRaisesRegex(
                BaselineValidationError, "Ruby Psych is required"
            ):
                load_baseline_document(
                    valid_baseline(),
                    expected_id="BL-v1",
                    known_requirements=self.known,
                )
        finally:
            if original_path is None:
                os.environ.pop("PATH", None)
            else:
                os.environ["PATH"] = original_path


if __name__ == "__main__":
    unittest.main()
