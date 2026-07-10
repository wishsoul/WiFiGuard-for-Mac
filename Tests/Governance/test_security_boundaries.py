from __future__ import annotations

from pathlib import Path
import re
import tempfile
import unittest

from scripts.governance import validate_repository as repository_validator


ROOT = Path(__file__).resolve().parents[2]

POLICY_PATHS = (
    "AGENTS.md",
    "docs/architecture/security-boundaries.md",
)

PROHIBITION_PATTERNS = (
    r"public[- ]IP scanning",
    r"scanning of other clients on public WiFi",
    r"password guessing",
    r"WPS attempts",
    r"deauthentication",
    r"ARP spoofing",
    r"DNS spoofing",
    r"exploit execution",
    r"arbitrary Nmap arguments",
    r"arbitrary shell(?:/rule code| or rule-code) execution",
    r"data upload",
)

FORBIDDEN_WORKFLOW_PATTERNS = (
    r"(?m)^\s*pull_request_target\s*:",
    r"(?m)^\s*workflow_run\s*:",
    r"(?m)^\s*permissions\s*:\s*write-all\s*$",
    r"(?m)^\s*(?:actions|contents|id-token|packages|security-events)\s*:\s*write\s*$",
    r"(?m)^\s*runs-on\s*:.*\bself-hosted\b",
)

TASK_12_REQUIRED_PATHS = {
    "README.md",
    "Makefile",
    "docs/test-plans/governance-bootstrap.md",
    "docs/github-setup.md",
    "Tests/Governance/test_security_boundaries.py",
}


class SecurityBoundaryTests(unittest.TestCase):
    def test_both_policies_explicitly_prohibit_every_unsafe_capability(self) -> None:
        for relative in POLICY_PATHS:
            text = (ROOT / relative).read_text(encoding="utf-8")
            for pattern in PROHIBITION_PATTERNS:
                with self.subTest(path=relative, pattern=pattern):
                    self.assertRegex(text, pattern)

    def test_every_workflow_excludes_forbidden_events_permissions_and_runners(self) -> None:
        workflows = sorted((ROOT / ".github/workflows").glob("*.yml"))
        self.assertTrue(workflows, "No governance workflows found")
        for workflow in workflows:
            text = workflow.read_text(encoding="utf-8")
            for pattern in FORBIDDEN_WORKFLOW_PATTERNS:
                with self.subTest(workflow=workflow.name, pattern=pattern):
                    self.assertIsNone(re.search(pattern, text), pattern)

    def test_repository_contract_requires_task_12_operator_artifacts(self) -> None:
        self.assertTrue(
            TASK_12_REQUIRED_PATHS <= set(repository_validator.REQUIRED_PATHS),
            TASK_12_REQUIRED_PATHS - set(repository_validator.REQUIRED_PATHS),
        )

    def test_validator_fails_closed_when_either_policy_loses_a_prohibition(self) -> None:
        validator = getattr(repository_validator, "validate_security_boundaries", None)
        self.assertIsNotNone(validator, "validate_security_boundaries is missing")

        for relative in POLICY_PATHS:
            with self.subTest(path=relative), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for policy in POLICY_PATHS:
                    destination = root / policy
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_text(
                        (ROOT / policy).read_text(encoding="utf-8"),
                        encoding="utf-8",
                    )
                path = root / relative
                path.write_text(
                    re.sub(
                        PROHIBITION_PATTERNS[0],
                        "removed capability",
                        path.read_text(encoding="utf-8"),
                    ),
                    encoding="utf-8",
                )

                result = validator(root)

                errors = [
                    error
                    for error in result.errors
                    if error.code == "missing_security_boundary"
                ]
                self.assertEqual(len(errors), 1, result.to_dict())
                self.assertEqual(errors[0].field, relative)


if __name__ == "__main__":
    unittest.main()
