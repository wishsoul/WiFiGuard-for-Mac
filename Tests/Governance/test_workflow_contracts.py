from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from scripts.governance.validate_repository import validate_repository


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_ROOT = ROOT / ".github/workflows"

RUBY_PARSE_WORKFLOW_AS_JSON = (
    "path = ARGV.fetch(0); "
    "yaml = File.read(path); "
    "documents = YAML.parse_stream(yaml).children; "
    "if documents.length != 1; exit 2; end; "
    "data = YAML.safe_load(yaml, permitted_classes: [], "
    "permitted_symbols: [], aliases: false, filename: path); "
    "STDOUT.write(JSON.generate(data))"
)

TASK_10_CONTRACTS = {
    "issue-intake.yml": {
        "on": {"issues": {"types": ["opened"]}},
        "permissions": {"contents": "read", "issues": "write"},
        "uses": {"actions/github-script@v7"},
        "markers": {"<!-- wifiguard-issue-intake -->"},
    },
    "issue-ready-validation.yml": {
        "on": {"issues": {"types": ["labeled"]}},
        "permissions": {"contents": "read", "issues": "write"},
        "uses": {"actions/checkout@v5", "actions/github-script@v7"},
        "markers": {
            "<!-- wifiguard-issue-ready-validation -->",
            "validate_issue.py",
            "codex:ready",
            "codex:queued",
            "codex:blocked",
        },
    },
    "pr-governance.yml": {
        "on": {
            "pull_request": {
                "types": ["opened", "edited", "synchronize", "ready_for_review"]
            }
        },
        "permissions": {
            "contents": "read",
            "issues": "read",
            "pull-requests": "write",
        },
        "uses": {"actions/checkout@v5", "actions/github-script@v7"},
        "markers": {
            "<!-- wifiguard-pr-governance -->",
            "validate_pr.py",
            "validate_traceability.py",
        },
    },
}

TASK_11_CONTRACTS = {
    "spec-impact.yml": {
        "on": {
            "pull_request": {
                "types": ["opened", "reopened", "synchronize"],
                "paths": [
                    "docs/product/**",
                    "docs/ux/**",
                    "docs/architecture/**",
                    "docs/adr/**",
                    "docs/baselines/**",
                ],
            }
        },
        "permissions": {
            "contents": "read",
            "issues": "write",
            "pull-requests": "write",
        },
        "uses": {"actions/checkout@v5", "actions/github-script@v7"},
        "markers": {
            "detect_spec_impact.py",
            "spec:revalidation-required",
            "requires_full_revalidation",
            "<!-- wifiguard-spec-impact -->",
            "head.repo.full_name",
        },
    },
    "decision-gate.yml": {
        "on": {
            "issues": {"types": ["labeled"]},
            "issue_comment": {"types": ["created"]},
        },
        "permissions": {
            "contents": "read",
            "issues": "write",
            "pull-requests": "read",
        },
        "uses": {
            "actions/checkout@v5",
            "actions/github-script@v7",
            "actions/upload-artifact@v4",
        },
        "markers": {
            "decision:required",
            "decision:approved",
            "DECISION:",
            "vars.PRODUCT_OWNER_LOGIN",
            "wishsoul",
            "create_adr.py",
            "<!-- wifiguard-decision-required -->",
            "<!-- wifiguard-decision-approved -->",
        },
    },
    "decision-digest.yml": {
        "on": {
            "schedule": [{"cron": "0 1 * * *"}],
            "workflow_dispatch": {},
        },
        "permissions": {"contents": "read", "issues": "write"},
        "uses": {"actions/github-script@v7"},
        "markers": {
            "<!-- wifiguard-ai-development-inbox -->",
            "decision:required",
            "human:review-required",
            "human:debug-required",
            "spec:revalidation-required",
            "codex:ready",
            "release:approval-required",
        },
    },
    "ci.yml": {
        "on": {"pull_request": {}, "push": {"branches": ["main"]}},
        "permissions": {"contents": "read"},
        "uses": {"actions/checkout@v5"},
        "markers": {
            "python3 -m unittest discover -s Tests/Governance",
            "validate_repository.py",
            "python3 -m compileall scripts Tests",
            "git diff --check",
            "cancel-in-progress",
            "governance-tests",
        },
    },
}


def _load_workflow(path: Path) -> object:
    ruby = shutil.which("ruby")
    if ruby is None:
        raise AssertionError("Ruby Psych is required for workflow contract tests")
    completed = subprocess.run(
        [ruby, "-ryaml", "-rjson", "-e", RUBY_PARSE_WORKFLOW_AS_JSON, str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(f"{path}: workflow YAML could not be safely parsed")
    return json.loads(completed.stdout)


def _all_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        strings: list[str] = []
        for key, item in value.items():
            strings.extend(_all_strings(key))
            strings.extend(_all_strings(item))
        return strings
    if isinstance(value, list):
        strings = []
        for item in value:
            strings.extend(_all_strings(item))
        return strings
    return []


def _workflow_uses(document: dict[str, object]) -> set[str]:
    uses: set[str] = set()
    jobs = document.get("jobs")
    if not isinstance(jobs, dict):
        return uses
    for job in jobs.values():
        if not isinstance(job, dict):
            continue
        steps = job.get("steps")
        if not isinstance(steps, list):
            continue
        for step in steps:
            if isinstance(step, dict) and isinstance(step.get("uses"), str):
                uses.add(step["uses"])
    return uses


class WorkflowContractTests(unittest.TestCase):
    def _mutated_repository(self, directory: str) -> Path:
        root = Path(directory)
        shutil.copytree(ROOT / "docs", root / "docs")
        shutil.copytree(ROOT / ".github", root / ".github")
        shutil.copy2(ROOT / "AGENTS.md", root / "AGENTS.md")
        return root

    def _assert_invalid_workflow(self, result: object, relative: str) -> None:
        errors = getattr(result, "errors")
        self.assertTrue(
            any(error.code == "invalid_workflow" and error.field == relative for error in errors),
            getattr(result, "to_dict")(),
        )

    def _assert_contract(self, filename: str, contract: dict[str, object]) -> None:
        path = WORKFLOW_ROOT / filename
        self.assertTrue(path.is_file(), f"missing workflow: {filename}")
        document = _load_workflow(path)
        self.assertIsInstance(document, dict, filename)
        assert isinstance(document, dict)

        self.assertIn("on", document, f"{filename}: top-level on must be a string key")
        self.assertEqual(document.get("on"), contract["on"], filename)
        self.assertEqual(document.get("permissions"), contract["permissions"], filename)
        self.assertEqual(_workflow_uses(document), contract["uses"], filename)

        jobs = document.get("jobs")
        self.assertIsInstance(jobs, dict, filename)
        assert isinstance(jobs, dict)
        self.assertTrue(jobs, filename)
        for job_name, job in jobs.items():
            self.assertIsInstance(job, dict, f"{filename}:{job_name}")
            assert isinstance(job, dict)
            self.assertEqual(job.get("runs-on"), "ubuntu-latest", filename)

        strings = _all_strings(document)
        for marker in contract["markers"]:
            self.assertTrue(
                any(marker in value for value in strings),
                f"{filename}: missing decoded marker {marker}",
            )
        lowered = "\n".join(strings).casefold()
        for forbidden in (
            "contents: write",
            "pull_request_target",
            "self-hosted",
            "secrets.",
            "gh pr merge",
            "gh pr review --approve",
            "gh release create",
        ):
            self.assertNotIn(forbidden, lowered, filename)

    def test_task_10_workflows_match_decoded_contracts(self) -> None:
        for filename, contract in TASK_10_CONTRACTS.items():
            with self.subTest(workflow=filename):
                self._assert_contract(filename, contract)

    def test_task_11_workflows_match_decoded_contracts(self) -> None:
        for filename, contract in TASK_11_CONTRACTS.items():
            with self.subTest(workflow=filename):
                self._assert_contract(filename, contract)

    def test_repository_validator_decodes_permissions_instead_of_comments(self) -> None:
        relative = ".github/workflows/issue-intake.yml"
        with tempfile.TemporaryDirectory() as directory:
            root = self._mutated_repository(directory)
            path = root / relative
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "  issues: write\n",
                    "  issues: read\n  # issues: write\n",
                    1,
                ),
                encoding="utf-8",
            )
            result = validate_repository(root)
        self._assert_invalid_workflow(result, relative)

    def test_repository_validator_decodes_triggers_instead_of_comments(self) -> None:
        relative = ".github/workflows/issue-intake.yml"
        with tempfile.TemporaryDirectory() as directory:
            root = self._mutated_repository(directory)
            path = root / relative
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "  issues:\n    types: [opened]\n",
                    "  issue_comment:\n    types: [created]\n"
                    "  # issues: {types: [opened]}\n",
                    1,
                ),
                encoding="utf-8",
            )
            result = validate_repository(root)
        self._assert_invalid_workflow(result, relative)

    def test_repository_validator_decodes_ci_concurrency_instead_of_comments(self) -> None:
        relative = ".github/workflows/ci.yml"
        with tempfile.TemporaryDirectory() as directory:
            root = self._mutated_repository(directory)
            path = root / relative
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "  cancel-in-progress: true\n",
                    "  cancel-in-progress: false\n  # cancel-in-progress: true\n",
                    1,
                ),
                encoding="utf-8",
            )
            result = validate_repository(root)
        self._assert_invalid_workflow(result, relative)


if __name__ == "__main__":
    unittest.main()
