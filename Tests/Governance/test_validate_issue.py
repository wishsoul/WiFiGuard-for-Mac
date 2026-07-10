from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

from scripts.governance.validate_issue import (
    IssueValidationContext,
    validate_issue_body,
)


FIXTURES = Path(__file__).parent / "fixtures"


def valid_baseline() -> str:
    return (
        "id: BL-v0.3\n"
        'created_at: "2026-07-10T00:00:00Z"\n'
        f"prd_commit: {'a' * 40}\n"
        f"ux_commit: {'b' * 40}\n"
        f"architecture_commit: {'c' * 40}\n"
        "accepted_adrs: []\n"
        "requirements:\n"
        "  - FR-001\n"
        "  - NFR-SEC-004\n"
    )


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

    def test_requirement_metadata_grammar_rejects_invalid_lists(self) -> None:
        invalid_values = {
            "leftover": "FR-001, NOT-AN-ID",
            "duplicate": "FR-001, FR-001",
            "empty entry": "FR-001, , NFR-SEC-004",
            "trailing entry": "FR-001, NFR-SEC-004,",
        }
        for name, value in invalid_values.items():
            with self.subTest(case=name):
                body = self.body.replace("FR-001, NFR-SEC-004", value)
                self.assert_error_code(body, "invalid_requirement_metadata")

    def test_metadata_outside_product_baseline_is_ignored(self) -> None:
        body = self.body.replace(
            "- Baseline: BL-v0.3\n- Requirements: FR-001, NFR-SEC-004",
            "Current approved snapshot.",
        ).replace(
            "## Context\n",
            "## Context\n- Baseline: BL-v0.3\n"
            "- Requirements: FR-001, NFR-SEC-004\n\n",
        )
        result = validate_issue_body(body, self.context)
        codes = {error.code for error in result.errors}
        self.assertIn("missing_baseline", codes)
        self.assertIn("missing_requirements", codes)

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
        with tempfile.TemporaryDirectory() as directory:
            baselines = Path(directory) / "baselines"
            baselines.mkdir()
            (baselines / "BL-v0.3.yaml").write_text(
                valid_baseline(), encoding="utf-8"
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/governance/validate_issue.py",
                    "--body-file",
                    str(FIXTURES / "valid-issue.md"),
                    "--requirements-file",
                    str(FIXTURES / "requirements.yaml"),
                    "--baselines-dir",
                    str(baselines),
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
            root = Path(directory)
            states = root / "states.json"
            states.write_text("[]", encoding="utf-8")
            baselines = root / "baselines"
            baselines.mkdir()
            (baselines / "BL-v0.3.yaml").write_text(
                valid_baseline(), encoding="utf-8"
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/governance/validate_issue.py",
                    "--body-file",
                    str(FIXTURES / "valid-issue.md"),
                    "--requirements-file",
                    str(FIXTURES / "requirements.yaml"),
                    "--baselines-dir",
                    str(baselines),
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

    def test_live_cli_ignores_issue_references_outside_dependencies(self) -> None:
        body = self.body.replace(
            "The change is ready for implementation.",
            "The change is ready for implementation. Related discussion: #999.",
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_directory = root / "bin"
            baselines = root / "baselines"
            bin_directory.mkdir()
            baselines.mkdir()
            (baselines / "BL-v0.3.yaml").write_text(
                valid_baseline(), encoding="utf-8"
            )
            calls = root / "gh-calls.txt"
            gh = bin_directory / "gh"
            gh.write_text(
                "#!/usr/bin/env python3\n"
                "import json\n"
                "import os\n"
                "import sys\n"
                "with open(os.environ['GH_CALLS'], 'a', encoding='utf-8') as output:\n"
                "    output.write(' '.join(sys.argv[1:]) + '\\n')\n"
                "if sys.argv[1:4] == ['issue', 'view', '17']:\n"
                "    print(json.dumps({'body': os.environ['ISSUE_BODY']}))\n"
                "else:\n"
                "    print('unexpected dependency lookup', file=sys.stderr)\n"
                "    raise SystemExit(42)\n",
                encoding="utf-8",
            )
            gh.chmod(0o755)
            environment = os.environ.copy()
            environment.update(
                {
                    "GH_CALLS": str(calls),
                    "ISSUE_BODY": body,
                    "PATH": f"{bin_directory}:{environment['PATH']}",
                }
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/governance/validate_issue.py",
                    "--repository",
                    "wishsoul/WiFiGuard-for-Mac",
                    "--issue",
                    "17",
                    "--requirements-file",
                    str(FIXTURES / "requirements.yaml"),
                    "--baselines-dir",
                    str(baselines),
                    "--format",
                    "json",
                ],
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            call_lines = calls.read_text(encoding="utf-8").splitlines()

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(len(call_lines), 1)


if __name__ == "__main__":
    unittest.main()
