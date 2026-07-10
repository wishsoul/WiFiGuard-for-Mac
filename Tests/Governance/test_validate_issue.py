from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from scripts.governance.validate_issue import (
    IssueValidationContext,
    validate_issue_body,
)


FIXTURES = Path(__file__).parent / "fixtures"


class ValidateIssueTests(unittest.TestCase):
    def setUp(self) -> None:
        self.body = (FIXTURES / "valid-issue.md").read_text(encoding="utf-8")
        self.context = IssueValidationContext(
            known_baselines=frozenset({"BL-v0.3"}),
            known_requirements=frozenset({"FR-001", "NFR-SEC-004"}),
            dependency_states={12: "CLOSED", 18: "CLOSED"},
        )

    def assert_error_code(self, body: str, expected: str) -> None:
        result = validate_issue_body(body, self.context)
        self.assertIn(expected, [error.code for error in result.errors])

    def test_valid_issue_is_ready(self) -> None:
        self.assertTrue(validate_issue_body(self.body, self.context).ok)

    def test_missing_heading_is_rejected(self) -> None:
        body = self.body.replace("## Context\nThe change is ready for implementation.\n\n", "")
        self.assert_error_code(body, "missing_field")

    def test_missing_baseline_fixture_is_rejected(self) -> None:
        body = (FIXTURES / "missing-baseline-issue.md").read_text(encoding="utf-8")
        self.assert_error_code(body, "missing_baseline")

    def test_unknown_baseline_is_rejected(self) -> None:
        self.assert_error_code(self.body.replace("BL-v0.3", "BL-v9"), "unknown_baseline")

    def test_unknown_requirement_is_rejected(self) -> None:
        self.assert_error_code(self.body.replace("FR-001", "FR-999"), "unknown_requirement")

    def test_open_dependency_is_rejected(self) -> None:
        context = IssueValidationContext(
            known_baselines=self.context.known_baselines,
            known_requirements=self.context.known_requirements,
            dependency_states={12: "OPEN"},
        )
        body = self.body.replace("Blocked by: None", "Blocked by: #12")
        result = validate_issue_body(body, context)
        self.assertIn("open_dependency", [error.code for error in result.errors])

    def test_invalid_risk_is_rejected(self) -> None:
        self.assert_error_code(self.body.replace("## Risk\nMedium", "## Risk\nUnknown"), "invalid_risk")

    def test_empty_allowed_paths_are_rejected(self) -> None:
        body = self.body.replace("## Allowed paths\n- `docs/**`", "## Allowed paths\nNo paths")
        self.assert_error_code(body, "missing_allowed_paths")

    def test_acceptance_without_checkbox_is_rejected(self) -> None:
        body = self.body.replace("- [ ] The governed change is complete.", "The governed change is complete.")
        self.assert_error_code(body, "missing_acceptance_checkbox")

    def test_offline_cli_reports_valid_fixture_as_json(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "scripts/governance/validate_issue.py",
                "--body-file",
                str(FIXTURES / "valid-issue.md"),
                "--requirements-file",
                str(FIXTURES / "requirements.yaml"),
                "--baselines-dir",
                str(FIXTURES / "baselines"),
                "--dependency-state-file",
                str(FIXTURES / "dependency-states.json"),
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue(json.loads(completed.stdout)["ok"])

    def test_offline_cli_fails_closed_on_malformed_dependency_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            states = Path(directory) / "states.json"
            states.write_text("[]", encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/governance/validate_issue.py",
                    "--body-file",
                    str(FIXTURES / "valid-issue.md"),
                    "--requirements-file",
                    str(FIXTURES / "requirements.yaml"),
                    "--baselines-dir",
                    str(FIXTURES / "baselines"),
                    "--dependency-state-file",
                    str(states),
                    "--format",
                    "json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(completed.returncode, 1)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["errors"][0]["code"], "github_read_failed")


if __name__ == "__main__":
    unittest.main()
