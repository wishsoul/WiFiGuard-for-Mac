from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch

import scripts.governance.validate_repository as repository_validator


ROOT = Path(__file__).resolve().parents[2]

FORM_FILES = {
    "feature.yml",
    "engineering-task.yml",
    "bug.yml",
    "decision.yml",
    "change-request.yml",
    "security-review.yml",
}

DEVELOPMENT_FORM_FILES = FORM_FILES - {"decision.yml"}

REQUIRED_DEVELOPMENT_IDS = {
    "objective",
    "baseline",
    "requirements",
    "context",
    "in_scope",
    "out_of_scope",
    "acceptance",
    "tests",
    "allowed_paths",
    "forbidden_paths",
    "dependencies",
    "risk",
    "human_gate",
    "completion_evidence",
}

DEVELOPMENT_LABELS = {
    "objective": "Objective",
    "baseline": "Product baseline",
    "requirements": "Requirements",
    "context": "Context",
    "in_scope": "In scope",
    "out_of_scope": "Out of scope",
    "acceptance": "Acceptance criteria",
    "tests": "Test requirements",
    "allowed_paths": "Allowed paths",
    "forbidden_paths": "Forbidden paths",
    "dependencies": "Dependencies",
    "risk": "Risk",
    "human_gate": "Human gate",
    "completion_evidence": "Completion evidence",
}

REQUIRED_DECISION_IDS = {
    "decision_question",
    "why_now",
    "blocked_work",
    "option_a",
    "option_b",
    "option_c",
    "recommendation",
    "owner_response",
}

CONFIRMATION_IDS = {"authorization_confirmation", "scope_confirmation"}
SPECIALIZED_IDS = {
    "change-request.yml": {"changed_requirements", "impacted_baseline"},
    "security-review.yml": {
        "permission_impact",
        "data_impact",
        "scan_scope_impact",
        "dependency_impact",
        "release_impact",
    },
}

EXPECTED_FORM_IDS = {
    filename: REQUIRED_DEVELOPMENT_IDS
    | CONFIRMATION_IDS
    | SPECIALIZED_IDS.get(filename, set())
    for filename in DEVELOPMENT_FORM_FILES
}
EXPECTED_FORM_IDS["decision.yml"] = REQUIRED_DECISION_IDS

REQUIRED_PR_HEADINGS = {
    "Linked issue",
    "Product baseline",
    "Requirement IDs",
    "Risk",
    "Human gate",
    "Scope",
    "Test evidence",
    "Limitations",
    "Decisions",
}

REQUIRED_AGENT_HEADINGS = {
    "Source of truth priority",
    "Required task protocol",
    "Mandatory decision escalation",
    "Security boundaries",
    "Allowed behavior",
    "Forbidden behavior",
    "AI loop limits",
    "Completion commands",
    "Pull request rules",
    "Codebase Knowledge Graph",
}

REQUIRED_AGENT_MARKERS = {
    "Current Issue",
    "referenced Product Baseline",
    "accepted ADRs",
    "fail closed",
    "Do not weaken, delete, skip, or bypass tests",
    "at most two automated repair attempts",
    "same root cause",
    "human:debug-required",
    "Do not approve or merge your own pull request",
    "Do not publish a release",
    "docs/architecture/security-boundaries.md",
    "<!-- codebase-memory-mcp:start -->",
    "1. `search_graph`",
    "2. `trace_path`",
    "3. `get_code_snippet`",
    "4. `query_graph`",
    "5. `get_architecture`",
    "<!-- codebase-memory-mcp:end -->",
}

REQUIRED_PROMPT_HEADINGS = {
    "Inputs",
    "Preflight",
    "Allowed actions",
    "Forbidden actions",
    "Validation",
    "Escalation",
    "Output",
}

PROMPT_MARKERS = {
    "issue-implementation.md": (
        "<ISSUE-URL>",
        "Allowed Paths",
        "Decision Issue",
        "Draft PR",
    ),
    "pull-request-review.md": (
        "P0",
        "P1",
        "Product Baseline",
        "public IP scanning",
    ),
    "ci-repair.md": (
        "<PR-URL>",
        "third",
        "human:debug-required",
        "Do not delete",
    ),
    "spec-impact-review.md": (
        "Requirement ID",
        "Needs Revalidation",
        "do not decide",
    ),
    "release-review.md": (
        "<VERSION>",
        "Go / No-Go",
        "No-Go",
        "do not release",
    ),
}

CODEOWNER_LINES = {
    "* @wishsoul",
    "/docs/product/** @wishsoul",
    "/docs/baselines/** @wishsoul",
    "/docs/adr/** @wishsoul",
    "/docs/ux/** @wishsoul",
    "/docs/architecture/security-boundaries.md @wishsoul",
    "/Packages/ScanPolicy/** @wishsoul",
    "/Packages/SecurityFoundation/** @wishsoul",
    "/Helpers/** @wishsoul",
    "/.github/** @wishsoul",
    "/AGENTS.md @wishsoul",
    "/Package.swift @wishsoul",
}


def _field_ids(text: str) -> set[str]:
    return set(re.findall(r"(?m)^\s+id:\s*([a-z0-9_]+)\s*$", text))


def _field_block(text: str, field_id: str) -> str:
    for block in re.findall(r"(?ms)^  - type:.*?(?=^  - type:|\Z)", text):
        if re.search(rf"(?m)^\s+id:\s*{re.escape(field_id)}\s*$", block):
            return block
    return ""


class TemplateContractTests(unittest.TestCase):
    def _validate_mutation(self, relative: str, mutate: Callable[[str], str]):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / ".github", root / ".github")
            shutil.copy2(ROOT / "AGENTS.md", root / "AGENTS.md")
            path = root / relative
            original = path.read_text(encoding="utf-8")
            mutated = mutate(original)
            self.assertNotEqual(mutated, original)
            path.write_text(mutated, encoding="utf-8")
            return repository_validator.validate_template_contracts(root)

    def _assert_rejected(
        self, result: repository_validator.ValidationResult, code: str, field: str
    ) -> None:
        self.assertFalse(result.ok, result.to_dict())
        matches = [
            error
            for error in result.errors
            if error.code == code and error.field == field
        ]
        self.assertTrue(matches, result.to_dict())

    def test_all_six_issue_forms_exist(self) -> None:
        directory = ROOT / ".github/ISSUE_TEMPLATE"
        actual = {path.name for path in directory.glob("*.yml")} - {"config.yml"}
        self.assertEqual(actual, FORM_FILES)

    def test_issue_config_disables_blank_issues_and_links_repository_help(self) -> None:
        path = ROOT / ".github/ISSUE_TEMPLATE/config.yml"
        self.assertTrue(path.is_file(), str(path))
        text = path.read_text(encoding="utf-8")
        self.assertIn("blank_issues_enabled: false", text)
        self.assertIn(
            "https://github.com/wishsoul/WiFiGuard-for-Mac/discussions", text
        )

    def test_development_forms_have_stable_required_fields_and_options(self) -> None:
        for filename in DEVELOPMENT_FORM_FILES:
            with self.subTest(form=filename):
                path = ROOT / ".github/ISSUE_TEMPLATE" / filename
                self.assertTrue(path.is_file(), str(path))
                text = path.read_text(encoding="utf-8")
                self.assertEqual(_field_ids(text), EXPECTED_FORM_IDS[filename])
                for field_id, label in DEVELOPMENT_LABELS.items():
                    self.assertIn(f"label: {label}", _field_block(text, field_id))
                for option in ("Low", "Medium", "High", "Critical"):
                    self.assertIn(f"- {option}", _field_block(text, "risk"))
                for option in (
                    "None",
                    "Product",
                    "UX",
                    "Security",
                    "Architecture",
                    "Release",
                ):
                    self.assertIn(f"- {option}", _field_block(text, "human_gate"))
                for checkbox_id in (
                    "authorization_confirmation",
                    "scope_confirmation",
                ):
                    block = _field_block(text, checkbox_id)
                    self.assertIn("type: checkboxes", block)
                    self.assertRegex(block, r"(?m)^\s+required:\s+true\s*$")

    def test_decision_form_has_stable_ids_and_owner_only_response_protocol(self) -> None:
        path = ROOT / ".github/ISSUE_TEMPLATE/decision.yml"
        self.assertTrue(path.is_file(), str(path))
        text = path.read_text(encoding="utf-8")
        self.assertEqual(_field_ids(text), REQUIRED_DECISION_IDS)
        for response in ("DECISION: A", "DECISION: B", "DECISION: C"):
            self.assertIn(response, text)
        self.assertIn("only wishsoul can approve", text)

    def test_specialized_forms_require_change_and_security_impact_fields(self) -> None:
        change = (
            ROOT / ".github/ISSUE_TEMPLATE/change-request.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("label: Changed Requirement IDs", change)
        self.assertIn("label: Impacted Baseline", change)

        security = (
            ROOT / ".github/ISSUE_TEMPLATE/security-review.yml"
        ).read_text(encoding="utf-8")
        for label in (
            "Permission impact",
            "Data impact",
            "Scan scope impact",
            "Dependency impact",
            "Release impact",
        ):
            self.assertIn(f"label: {label}", security)

    def test_agent_policy_contains_required_sections_and_nonnegotiable_rules(self) -> None:
        path = ROOT / "AGENTS.md"
        self.assertTrue(path.is_file(), str(path))
        text = path.read_text(encoding="utf-8")
        for heading in REQUIRED_AGENT_HEADINGS:
            self.assertIn(f"## {heading}", text)
        for marker in REQUIRED_AGENT_MARKERS:
            self.assertIn(marker, text)

    def test_codex_prompts_have_bounded_protocols(self) -> None:
        directory = ROOT / ".github/codex/prompts"
        for filename, markers in PROMPT_MARKERS.items():
            with self.subTest(prompt=filename):
                path = directory / filename
                self.assertTrue(path.is_file(), str(path))
                text = repository_validator._active_markdown_text(
                    path.read_text(encoding="utf-8")
                )
                headings = set(re.findall(r"(?m)^##\s+(.+?)\s*$", text))
                self.assertTrue(REQUIRED_PROMPT_HEADINGS <= headings)
                for marker in markers:
                    self.assertIn(marker, text)

    def test_pr_template_preserves_canonical_headings_and_metadata_labels(self) -> None:
        path = ROOT / ".github/PULL_REQUEST_TEMPLATE.md"
        self.assertTrue(path.is_file(), str(path))
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("Closes #"))
        headings = set(re.findall(r"(?m)^##\s+(.+?)\s*$", text))
        self.assertTrue(REQUIRED_PR_HEADINGS <= headings)
        self.assertRegex(text, r"(?ms)^## Product baseline\s*$.*^Baseline:\s*$")
        self.assertRegex(text, r"(?ms)^## Requirement IDs\s*$.*^Requirements:\s*$")
        self.assertRegex(text, r"(?ms)^## Risk\s*$.*^Risk:\s*$")
        self.assertRegex(text, r"(?ms)^## Human gate\s*$.*^Human gate:\s*$")

    def test_codeowners_assigns_every_protected_path_to_wishsoul(self) -> None:
        path = ROOT / ".github/CODEOWNERS"
        self.assertTrue(path.is_file(), str(path))
        lines = {
            line.strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        self.assertEqual(lines, CODEOWNER_LINES)

    def test_repository_template_validator_accepts_canonical_contracts(self) -> None:
        validator = getattr(repository_validator, "validate_template_contracts", None)
        self.assertIsNotNone(validator, "validate_template_contracts is missing")
        result = validator(ROOT)
        self.assertTrue(result.ok, result.to_dict())

    def test_missing_template_marker_has_stable_error(self) -> None:
        validator = getattr(repository_validator, "validate_template_contracts", None)
        self.assertIsNotNone(validator, "validate_template_contracts is missing")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / ".github", root / ".github")
            shutil.copy2(ROOT / "AGENTS.md", root / "AGENTS.md")
            path = root / ".github/PULL_REQUEST_TEMPLATE.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace("## Limitations", ""),
                encoding="utf-8",
            )

            result = validator(root)

        missing = [error for error in result.errors if error.code == "missing_marker"]
        self.assertEqual(len(missing), 1, result.to_dict())
        self.assertEqual(missing[0].field, ".github/PULL_REQUEST_TEMPLATE.md")
        self.assertEqual(missing[0].message, "Required marker is missing: ## Limitations")

    def test_repository_validator_rejects_missing_prompt_marker(self) -> None:
        relative = ".github/codex/prompts/issue-implementation.md"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace("Decision Issue", "Decision request"),
        )
        self._assert_rejected(result, "missing_marker", relative)

    def test_repository_validator_rejects_missing_prompt_heading(self) -> None:
        relative = ".github/codex/prompts/release-review.md"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace("## Escalation", "Escalation", 1),
        )
        self._assert_rejected(result, "missing_marker", relative)

    def test_repository_validator_rejects_unknown_prompt(self) -> None:
        relative = ".github/codex/prompts/unexpected.md"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / ".github", root / ".github")
            shutil.copy2(ROOT / "AGENTS.md", root / "AGENTS.md")
            (root / relative).write_text("# Unexpected prompt\n", encoding="utf-8")

            result = repository_validator.validate_template_contracts(root)

        self._assert_rejected(result, "unexpected_path", relative)

    def test_prompt_heading_comment_cannot_satisfy_contract(self) -> None:
        relative = ".github/codex/prompts/release-review.md"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                "## Escalation", "<!-- ## Escalation -->", 1
            ),
        )
        self._assert_rejected(result, "missing_marker", relative)

    def test_prompt_marker_comment_cannot_satisfy_contract(self) -> None:
        relative = ".github/codex/prompts/release-review.md"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                "**do not release**", "<!-- do not release -->", 1
            ),
        )
        self._assert_rejected(result, "missing_marker", relative)

    def test_prompt_heading_fence_cannot_satisfy_contract(self) -> None:
        relative = ".github/codex/prompts/release-review.md"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                "## Escalation", "```\n## Escalation\n```", 1
            ),
        )
        self._assert_rejected(result, "missing_marker", relative)

    def test_malformed_yaml_cannot_pass_using_visible_markers(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative, lambda text: text + "\nunterminated: [\n"
        )
        self._assert_rejected(result, "invalid_yaml", relative)

    def test_issue_form_must_contain_exactly_one_yaml_document(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative, lambda text: text + "\n---\nname: smuggled\n"
        )
        self._assert_rejected(result, "invalid_yaml", relative)

    def test_config_false_comment_cannot_override_true_value(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/config.yml"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                "blank_issues_enabled: false",
                "blank_issues_enabled: true\n# blank_issues_enabled: false",
                1,
            ),
        )
        self._assert_rejected(result, "invalid_config", relative)

    def test_comment_cannot_smuggle_expected_field_label(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                "    attributes: {label: Objective, description: State the user-visible outcome.}",
                "    attributes:\n"
                "      label: Wrong objective\n"
                "      description: State the user-visible outcome.\n"
                "      # label: Objective",
                1,
            ),
        )
        self._assert_rejected(result, "invalid_field", relative)

    def test_risk_option_prefix_is_not_an_exact_option(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace("        - Low\n", "        - Lowish\n", 1),
        )
        self._assert_rejected(result, "invalid_field", relative)

    def test_unknown_field_id_is_rejected(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative,
            lambda text: text
            + "\n"
            + "  - type: input\n"
            + "    id: unexpected\n"
            + "    attributes: {label: Unexpected}\n"
            + "    validations:\n"
            + "      required: true\n",
        )
        self._assert_rejected(result, "unknown_field_id", relative)

    def test_duplicate_field_id_is_rejected(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative,
            lambda text: text
            + "\n"
            + "  - type: textarea\n"
            + "    id: objective\n"
            + "    attributes: {label: Objective}\n"
            + "    validations:\n"
            + "      required: true\n",
        )
        self._assert_rejected(result, "duplicate_field_id", relative)

    def test_required_true_comment_cannot_override_false_value(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                "      required: true\n",
                "      required: false\n      # required: true\n",
                1,
            ),
        )
        self._assert_rejected(result, "invalid_field", relative)

    def test_fields_outside_body_do_not_satisfy_form_contract(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/feature.yml"
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                "body:\n", "body: {}\nsmuggled_body:\n", 1
            ),
        )
        self._assert_rejected(result, "invalid_template", relative)

    def test_decision_comment_cannot_smuggle_owner_response_semantics(self) -> None:
        relative = ".github/ISSUE_TEMPLATE/decision.yml"
        valid_help = (
            '      description: "Respond in a comment with DECISION: A, DECISION: B, '
            'or DECISION: C; only wishsoul can approve."'
        )
        result = self._validate_mutation(
            relative,
            lambda text: text.replace(
                valid_help,
                "      description: Only another user can approve.\n"
                "      # Respond in a comment with DECISION: A, DECISION: B, or "
                "DECISION: C; only wishsoul can approve.",
                1,
            ),
        )
        self._assert_rejected(result, "invalid_field", relative)

    def test_missing_yaml_parser_is_a_stable_validation_error(self) -> None:
        with patch(
            "scripts.governance.validate_repository.shutil.which", return_value=None
        ):
            result = repository_validator.validate_template_contracts(ROOT)

        self._assert_rejected(result, "yaml_parser_missing", "ruby")
        parser_errors = [
            error for error in result.errors if error.code == "yaml_parser_missing"
        ]
        self.assertEqual(len(parser_errors), 1, result.to_dict())
        self.assertEqual(
            parser_errors[0].message,
            "Ruby Psych is required for Issue Form parsing",
        )


if __name__ == "__main__":
    unittest.main()
