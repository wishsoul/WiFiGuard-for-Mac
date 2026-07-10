from pathlib import Path
import unittest

from scripts.governance.validate_pr import validate_pr_contract


FIXTURES = Path(__file__).parent / "fixtures"


class ValidatePRTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pr_body = (FIXTURES / "valid-pr.md").read_text(encoding="utf-8")
        self.issue_body = (FIXTURES / "valid-issue.md").read_text(encoding="utf-8")
        self.baselines = frozenset({"BL-v0.3"})
        self.requirements = frozenset({"FR-001", "NFR-SEC-004"})

    def validate(self, pr_body: str, issue_body: str, paths: list[str]):
        return validate_pr_contract(
            pr_body,
            issue_body,
            paths,
            self.baselines,
            self.requirements,
        )

    def assert_error(self, result, code: str) -> None:
        self.assertIn(code, [error.code for error in result.errors])

    def test_valid_allowed_path_pr_passes(self) -> None:
        self.assertTrue(
            self.validate(self.pr_body, self.issue_body, ["docs/product/PRD.md"]).ok
        )

    def test_missing_closing_issue_link_is_rejected(self) -> None:
        result = self.validate(
            self.pr_body.replace("Closes #17\n\n", ""),
            self.issue_body,
            ["docs/README.md"],
        )
        self.assert_error(result, "missing_issue_link")

    def test_baseline_mismatch_is_rejected(self) -> None:
        result = self.validate(
            self.pr_body.replace("BL-v0.3", "BL-v0.4"),
            self.issue_body,
            ["docs/README.md"],
        )
        self.assert_error(result, "baseline_mismatch")

    def test_requirement_mismatch_is_rejected(self) -> None:
        result = self.validate(
            self.pr_body.replace("FR-001, ", ""),
            self.issue_body,
            ["docs/README.md"],
        )
        self.assert_error(result, "requirement_mismatch")

    def test_requirement_metadata_grammar_rejects_invalid_lists(self) -> None:
        invalid_values = {
            "leftover": "FR-001, NOT-AN-ID",
            "duplicate": "FR-001, FR-001",
            "empty entry": "FR-001, , NFR-SEC-004",
            "trailing entry": "FR-001, NFR-SEC-004,",
        }
        for name, value in invalid_values.items():
            with self.subTest(case=name):
                pr_body = self.pr_body.replace("FR-001, NFR-SEC-004", value)
                issue_body = self.issue_body.replace("FR-001, NFR-SEC-004", value)
                result = self.validate(pr_body, issue_body, ["docs/README.md"])
                self.assert_error(result, "invalid_requirement_metadata")

    def test_metadata_outside_canonical_pr_sections_is_ignored(self) -> None:
        pr_body = self.pr_body.replace(
            "- Baseline: BL-v0.3", "Current approved snapshot."
        ).replace(
            "- Requirements: FR-001, NFR-SEC-004", "See linked Issue."
        )
        pr_body += (
            "\n\n## Scope\n- Baseline: BL-v0.3\n"
            "- Requirements: FR-001, NFR-SEC-004\n"
        )
        result = self.validate(pr_body, self.issue_body, ["docs/README.md"])
        codes = {error.code for error in result.errors}
        self.assertIn("baseline_mismatch", codes)
        self.assertIn("requirement_mismatch", codes)

    def test_path_outside_allowed_rules_is_rejected(self) -> None:
        result = self.validate(self.pr_body, self.issue_body, ["Package.swift"])
        self.assert_error(result, "path_not_allowed")

    def test_forbidden_rule_takes_precedence(self) -> None:
        result = self.validate(self.pr_body, self.issue_body, [".github/workflows/test.yml"])
        self.assert_error(result, "forbidden_path")
        self.assertNotIn("path_not_allowed", [error.code for error in result.errors])

    def test_unknown_requirement_is_rejected(self) -> None:
        pr_body = self.pr_body.replace("FR-001", "FR-999")
        issue_body = self.issue_body.replace("FR-001", "FR-999")
        self.assert_error(
            self.validate(pr_body, issue_body, ["docs/README.md"]),
            "unknown_requirement",
        )

    def test_risk_and_human_gate_must_match_issue(self) -> None:
        risk = self.validate(
            self.pr_body.replace("## Risk\nMedium", "## Risk\nHigh"),
            self.issue_body,
            ["docs/README.md"],
        )
        gate = self.validate(
            self.pr_body.replace("## Human gate\nNone", "## Human gate\nSecurity"),
            self.issue_body,
            ["docs/README.md"],
        )
        self.assert_error(risk, "risk_mismatch")
        self.assert_error(gate, "human_gate_mismatch")

    def test_unsafe_changed_path_fails_closed(self) -> None:
        result = self.validate(self.pr_body, self.issue_body, ["docs/../Package.swift"])
        self.assert_error(result, "invalid_path")


if __name__ == "__main__":
    unittest.main()
