from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

if __package__:
    from .baseline_loader import BaselineValidationError, load_baseline_ids
    from .governance_core import REQUIREMENT_ID_RE, ValidationResult
else:
    from baseline_loader import BaselineValidationError, load_baseline_ids
    from governance_core import REQUIREMENT_ID_RE, ValidationResult


REQUIRED_PATHS = (
    "README.md",
    "Makefile",
    "docs/test-plans/governance-bootstrap.md",
    "docs/github-setup.md",
    "Tests/Governance/test_security_boundaries.py",
    "docs/product/PRD.md",
    "docs/product/requirements.yaml",
    "docs/product/requirements.schema.json",
    "docs/product/changelog.md",
    "docs/ux/UX.md",
    "docs/architecture/architecture.md",
    "docs/architecture/dependency-rules.md",
    "docs/architecture/security-boundaries.md",
    "docs/adr/README.md",
    "docs/adr/TEMPLATE.md",
    "docs/adr/adr.schema.json",
    "docs/baselines/README.md",
    "docs/baselines/baseline.schema.json",
)

LEGACY_PATHS = (
    "PRD.md",
    "# WiFiGuard for Mac UX 设计方案.md",
    "# WiFiGuard for Mac 技术方案.md",
)

SECURITY_POLICY_PATHS = (
    "AGENTS.md",
    "docs/architecture/security-boundaries.md",
)

SECURITY_BOUNDARY_PATTERNS = (
    ("public IP scanning", r"public[- ]IP scanning"),
    ("public-WiFi client scanning", r"scanning of other clients on public WiFi"),
    ("password guessing", r"password guessing"),
    ("WPS attempts", r"WPS attempts"),
    ("deauthentication", r"deauthentication"),
    ("ARP spoofing", r"ARP spoofing"),
    ("DNS spoofing", r"DNS spoofing"),
    ("exploit execution", r"exploit execution"),
    ("arbitrary Nmap", r"arbitrary Nmap arguments"),
    (
        "arbitrary shell",
        r"arbitrary shell(?:/rule code| or rule-code) execution",
    ),
    ("data upload", r"data upload"),
)

REQUIREMENT_REGISTRY_KEYS = frozenset(("schema_version", "requirements"))
REQUIREMENT_ITEM_KEYS = frozenset(("id", "title", "status", "source"))
REQUIREMENT_STATUSES = frozenset(("Active", "Deprecated", "Superseded"))
REQUIREMENT_SOURCE = "docs/product/PRD.md"

RUBY_PARSE_YAML_AS_JSON = (
    "path = ARGV.fetch(0); "
    "yaml = File.read(path); "
    "document_count = YAML.parse_stream(yaml).children.length; "
    "if document_count != 1; "
    "STDERR.write(\"requirements YAML must contain exactly one document; "
    "found #{document_count}\"); exit 2; end; "
    "data = YAML.safe_load(yaml, permitted_classes: [], "
    "permitted_symbols: [], aliases: false, filename: path); "
    "STDOUT.write(JSON.generate(data))"
)

RUBY_PARSE_TEMPLATE_YAML_AS_JSON = (
    "path = ARGV.fetch(0); "
    "yaml = File.read(path); "
    "document_count = YAML.parse_stream(yaml).children.length; "
    "if document_count != 1; exit 2; end; "
    "data = YAML.safe_load(yaml, permitted_classes: [], "
    "permitted_symbols: [], aliases: false, filename: path); "
    "STDOUT.write(JSON.generate(data))"
)

WORKFLOW_CONTRACTS = {
    "issue-intake.yml": {
        "on": {"issues": {"types": ["opened"]}},
        "permissions": {"contents": "read", "issues": "write"},
        "job_ids": {"intake"},
        "uses": {"actions/github-script@v7"},
        "required_strings": {"<!-- wifiguard-issue-intake -->"},
    },
    "issue-ready-validation.yml": {
        "on": {"issues": {"types": ["labeled"]}},
        "permissions": {"contents": "read", "issues": "write"},
        "job_ids": {"validate-ready-issue"},
        "uses": {"actions/checkout@v5", "actions/github-script@v7"},
        "required_strings": {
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
        "job_ids": {"validate-pull-request"},
        "uses": {"actions/checkout@v5", "actions/github-script@v7"},
        "required_strings": {
            "<!-- wifiguard-pr-governance -->",
            "validate_pr.py",
            "validate_traceability.py",
        },
    },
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
        "job_ids": {"detect-specification-impact"},
        "uses": {"actions/checkout@v5", "actions/github-script@v7"},
        "required_strings": {
            "detect_spec_impact.py",
            "spec:revalidation-required",
            "requires_full_revalidation",
            "<!-- wifiguard-spec-impact -->",
            "head.repo.full_name",
            "External-fork specification impact is report-only.",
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
        "job_ids": {"notify-product-owner", "approve-decision"},
        "uses": {
            "actions/checkout@v5",
            "actions/github-script@v7",
            "actions/upload-artifact@v4",
        },
        "required_strings": {
            "decision:required",
            "decision:approved",
            "DECISION:",
            "vars.PRODUCT_OWNER_LOGIN",
            "wishsoul",
            "create_adr.py",
            "<!-- wifiguard-decision-required -->",
            "<!-- wifiguard-decision-approved -->",
            "independent ADR pull request",
        },
    },
    "decision-digest.yml": {
        "on": {
            "schedule": [{"cron": "0 1 * * *"}],
            "workflow_dispatch": {},
        },
        "permissions": {"contents": "read", "issues": "write"},
        "job_ids": {"update-development-inbox"},
        "uses": {"actions/github-script@v7"},
        "required_strings": {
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
        "concurrency": {
            "group": "ci-${{ github.ref }}",
            "cancel-in-progress": True,
        },
        "job_ids": {"governance-tests"},
        "uses": {"actions/checkout@v5"},
        "required_strings": {
            "python3 -m unittest discover -s Tests/Governance",
            "validate_repository.py",
            "python3 -m compileall scripts Tests",
            "git diff --check",
            "governance-tests",
        },
    },
}

FORBIDDEN_WORKFLOW_STRINGS = (
    "pull_request_target",
    "self-hosted",
    "secrets.",
    "gh pr merge",
    "gh pr review --approve",
    "gh release create",
)

PRD_REQUIREMENT_HEADING_RE = re.compile(
    r"(?m)^###\s+"
    r"((?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*\d{3})"
    r"\s+([^\r\n]+)$"
)

MARKDOWN_FENCE_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})")
PROMPT_HEADING_RE = re.compile(r"(?m)^##[ \t]+(.+?)[ \t]*$")

TEMPLATE_FORM_FILES = frozenset(
    (
        "feature.yml",
        "engineering-task.yml",
        "bug.yml",
        "decision.yml",
        "change-request.yml",
        "security-review.yml",
    )
)

RISK_OPTIONS = ("Low", "Medium", "High", "Critical")
HUMAN_GATE_OPTIONS = (
    "None",
    "Product",
    "UX",
    "Security",
    "Architecture",
    "Release",
)

COMMON_FORM_FIELD_SPECS = {
    "objective": ("textarea", "Objective", True, None),
    "baseline": ("input", "Product baseline", True, None),
    "requirements": ("input", "Requirements", True, None),
    "context": ("textarea", "Context", True, None),
    "in_scope": ("textarea", "In scope", True, None),
    "out_of_scope": ("textarea", "Out of scope", True, None),
    "acceptance": ("textarea", "Acceptance criteria", True, None),
    "tests": ("textarea", "Test requirements", True, None),
    "allowed_paths": ("textarea", "Allowed paths", True, None),
    "forbidden_paths": ("textarea", "Forbidden paths", True, None),
    "dependencies": ("textarea", "Dependencies", True, None),
    "risk": ("dropdown", "Risk", True, RISK_OPTIONS),
    "human_gate": ("dropdown", "Human gate", True, HUMAN_GATE_OPTIONS),
    "completion_evidence": ("textarea", "Completion evidence", True, None),
    "authorization_confirmation": (
        "checkboxes",
        "Authorization confirmation",
        False,
        None,
    ),
    "scope_confirmation": ("checkboxes", "Scope confirmation", False, None),
}

CHANGE_REQUEST_FIELD_SPECS = {
    "changed_requirements": ("input", "Changed Requirement IDs", True, None),
    "impacted_baseline": ("input", "Impacted Baseline", True, None),
}

SECURITY_REVIEW_FIELD_SPECS = {
    "permission_impact": ("textarea", "Permission impact", True, None),
    "data_impact": ("textarea", "Data impact", True, None),
    "scan_scope_impact": ("textarea", "Scan scope impact", True, None),
    "dependency_impact": ("textarea", "Dependency impact", True, None),
    "release_impact": ("textarea", "Release impact", True, None),
}

DECISION_FIELD_SPECS = {
    "decision_question": ("textarea", "Decision question", True, None),
    "why_now": ("textarea", "Why now", True, None),
    "blocked_work": ("textarea", "Blocked work", True, None),
    "option_a": ("textarea", "Option A", True, None),
    "option_b": ("textarea", "Option B", True, None),
    "option_c": ("textarea", "Option C", True, None),
    "recommendation": ("textarea", "Recommendation", True, None),
    "owner_response": ("textarea", "Owner response", False, None),
}

FORM_FIELD_SPECS = {
    "feature.yml": dict(COMMON_FORM_FIELD_SPECS),
    "engineering-task.yml": dict(COMMON_FORM_FIELD_SPECS),
    "bug.yml": dict(COMMON_FORM_FIELD_SPECS),
    "change-request.yml": COMMON_FORM_FIELD_SPECS | CHANGE_REQUEST_FIELD_SPECS,
    "security-review.yml": COMMON_FORM_FIELD_SPECS | SECURITY_REVIEW_FIELD_SPECS,
    "decision.yml": DECISION_FIELD_SPECS,
}

SCOPE_CONFIRMATION = "I confirm the work must stay inside In scope and Allowed paths."
CHECKBOX_OPTION_LABELS = {
    "feature.yml": {
        "authorization_confirmation": (
            "I confirm this work and any affected permissions are authorized."
        ),
        "scope_confirmation": SCOPE_CONFIRMATION,
    },
    "engineering-task.yml": {
        "authorization_confirmation": (
            "I confirm this work and any affected permissions are authorized."
        ),
        "scope_confirmation": SCOPE_CONFIRMATION,
    },
    "bug.yml": {
        "authorization_confirmation": (
            "I confirm this work and any affected permissions are authorized."
        ),
        "scope_confirmation": SCOPE_CONFIRMATION,
    },
    "change-request.yml": {
        "authorization_confirmation": (
            "I confirm the requested contract change is authorized for review."
        ),
        "scope_confirmation": SCOPE_CONFIRMATION,
    },
    "security-review.yml": {
        "authorization_confirmation": (
            "I confirm this review does not authorize prohibited scanning or "
            "permissions by itself."
        ),
        "scope_confirmation": SCOPE_CONFIRMATION,
    },
}

DECISION_OWNER_RESPONSE_HELP = (
    "Respond in a comment with DECISION: A, DECISION: B, or DECISION: C; "
    "only wishsoul can approve."
)
DISCUSSIONS_URL = "https://github.com/wishsoul/WiFiGuard-for-Mac/discussions"

REQUIRED_AGENT_HEADINGS = (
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
)

REQUIRED_AGENT_MARKERS = (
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
)

REQUIRED_PROMPT_HEADINGS = (
    "Inputs",
    "Preflight",
    "Allowed actions",
    "Forbidden actions",
    "Validation",
    "Escalation",
    "Output",
)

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

REQUIRED_PR_HEADINGS = (
    "Linked issue",
    "Product baseline",
    "Requirement IDs",
    "Risk",
    "Human gate",
    "Scope",
    "Test evidence",
    "Limitations",
    "Decisions",
)

REQUIRED_CODEOWNER_LINES = frozenset(
    (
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
    )
)


def _load_registered_requirements(path: Path) -> dict[str, str]:
    ruby = shutil.which("ruby")
    if ruby is None:
        raise ValueError("Ruby Psych is required for requirements YAML parsing")

    try:
        completed = subprocess.run(
            [
                ruby,
                "-ryaml",
                "-rjson",
                "-e",
                RUBY_PARSE_YAML_AS_JSON,
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        raise ValueError(f"Ruby Psych failed: {error}") from error

    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        raise ValueError(f"invalid requirements YAML: {detail}")

    try:
        registry = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid Ruby Psych output: {error}") from error

    if not isinstance(registry, dict):
        raise ValueError("requirement registry must be an object")

    registry_keys = set(registry)
    if registry_keys != REQUIREMENT_REGISTRY_KEYS:
        missing = sorted(REQUIREMENT_REGISTRY_KEYS - registry_keys)
        unknown = sorted(registry_keys - REQUIREMENT_REGISTRY_KEYS)
        raise ValueError(
            f"invalid requirement registry keys; missing={missing}, unknown={unknown}"
        )

    schema_version = registry["schema_version"]
    if type(schema_version) is not int or schema_version != 1:
        raise ValueError("requirement registry schema_version must be 1")

    requirements = registry["requirements"]
    if not isinstance(requirements, list):
        raise ValueError("requirement registry requirements must be a list")

    registered: dict[str, str] = {}
    for index, item in enumerate(requirements):
        if not isinstance(item, dict):
            raise ValueError(f"requirement at index {index} must be an object")

        item_keys = set(item)
        if item_keys != REQUIREMENT_ITEM_KEYS:
            missing = sorted(REQUIREMENT_ITEM_KEYS - item_keys)
            unknown = sorted(item_keys - REQUIREMENT_ITEM_KEYS)
            raise ValueError(
                f"invalid requirement keys at index {index}; "
                f"missing={missing}, unknown={unknown}"
            )

        requirement_id = item["id"]
        if not isinstance(requirement_id, str) or REQUIREMENT_ID_RE.fullmatch(
            requirement_id
        ) is None:
            raise ValueError(f"invalid requirement id at index {index}")
        if requirement_id in registered:
            raise ValueError(f"duplicate requirement id: {requirement_id}")

        title = item["title"]
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"requirement title at index {index} must be non-empty")

        status = item["status"]
        if not isinstance(status, str) or status not in REQUIREMENT_STATUSES:
            raise ValueError(f"invalid requirement status at index {index}")

        if item["source"] != REQUIREMENT_SOURCE:
            raise ValueError(
                f"requirement source at index {index} must be {REQUIREMENT_SOURCE}"
            )

        registered[requirement_id] = title.strip()

    return registered


def load_registered_requirement_ids(path: Path) -> set[str]:
    return set(_load_registered_requirements(path))


def _load_prd_requirements(path: Path) -> dict[str, str]:
    requirements: dict[str, str] = {}
    text = path.read_text(encoding="utf-8")
    for requirement_id, title in PRD_REQUIREMENT_HEADING_RE.findall(text):
        if requirement_id in requirements:
            raise ValueError(f"duplicate PRD requirement heading: {requirement_id}")
        requirements[requirement_id] = title.strip()
    return requirements


def _read_contract_text(
    root: Path, relative: str, result: ValidationResult
) -> str | None:
    path = root / relative
    if not path.is_file():
        result.error(
            "missing_path", relative, f"Required template file is missing: {relative}"
        )
        return None
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        result.error("invalid_utf8", relative, str(error))
    except OSError as error:
        result.error("unreadable_path", relative, str(error))
    return None


def _require_marker(
    result: ValidationResult, relative: str, text: str, marker: str
) -> None:
    if marker not in text:
        result.error(
            "missing_marker", relative, f"Required marker is missing: {marker}"
        )


def _active_markdown_text(text: str) -> str:
    without_comments: list[str] = []
    cursor = 0
    while True:
        start = text.find("<!--", cursor)
        if start < 0:
            without_comments.append(text[cursor:])
            break
        without_comments.append(text[cursor:start])
        end = text.find("-->", start + 4)
        if end < 0:
            break
        cursor = end + 3

    active_lines: list[str] = []
    fence_character: str | None = None
    fence_length = 0
    for line in "".join(without_comments).splitlines():
        match = MARKDOWN_FENCE_RE.match(line)
        if match is not None:
            fence = match.group(1)
            if fence_character is None:
                fence_character = fence[0]
                fence_length = len(fence)
            elif fence[0] == fence_character and len(fence) >= fence_length:
                fence_character = None
                fence_length = 0
            continue
        if fence_character is None:
            active_lines.append(line)
    return "\n".join(active_lines)


def _parse_template_yaml(
    path: Path, relative: str, ruby: str, result: ValidationResult
) -> tuple[bool, object]:
    try:
        completed = subprocess.run(
            [
                ruby,
                "-ryaml",
                "-rjson",
                "-e",
                RUBY_PARSE_TEMPLATE_YAML_AS_JSON,
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        result.error(
            "yaml_parser_failure", relative, "Ruby Psych could not be executed"
        )
        return False, None

    if completed.returncode != 0:
        message = (
            "YAML must contain exactly one document"
            if completed.returncode == 2
            else "YAML could not be safely parsed"
        )
        result.error("invalid_yaml", relative, message)
        return False, None

    try:
        return True, json.loads(completed.stdout)
    except json.JSONDecodeError:
        result.error(
            "yaml_parser_failure", relative, "Ruby Psych returned invalid JSON"
        )
        return False, None


def _workflow_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        strings: list[str] = []
        for key, item in value.items():
            strings.extend(_workflow_strings(key))
            strings.extend(_workflow_strings(item))
        return strings
    if isinstance(value, list):
        strings = []
        for item in value:
            strings.extend(_workflow_strings(item))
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


def _contains_contents_write(value: object) -> bool:
    if isinstance(value, dict):
        if value.get("contents") == "write":
            return True
        return any(_contains_contents_write(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_contents_write(item) for item in value)
    return False


def validate_workflow_contracts(root: Path) -> ValidationResult:
    result = ValidationResult()
    ruby = shutil.which("ruby")
    if ruby is None:
        result.error(
            "yaml_parser_missing",
            "ruby",
            "Ruby Psych is required for workflow parsing",
        )
        return result

    for filename, contract in WORKFLOW_CONTRACTS.items():
        relative = f".github/workflows/{filename}"
        path = root / relative
        if not path.is_file():
            result.error("missing_workflow", relative, "Required workflow is missing")
            continue
        parsed, document = _parse_template_yaml(path, relative, ruby, result)
        if not parsed:
            continue
        if not isinstance(document, dict):
            result.error("invalid_workflow", relative, "Workflow must be an object")
            continue

        if document.get("on") != contract["on"]:
            result.error("invalid_workflow", relative, "Workflow trigger is not exact")
        if document.get("permissions") != contract["permissions"]:
            result.error("invalid_workflow", relative, "Workflow permissions are not exact")

        jobs = document.get("jobs")
        if not isinstance(jobs, dict) or not jobs:
            result.error("invalid_workflow", relative, "Workflow jobs must be an object")
        else:
            if set(jobs) != contract["job_ids"]:
                result.error("invalid_workflow", relative, "Workflow job IDs are not exact")
            for job_name, job in jobs.items():
                if not isinstance(job, dict):
                    result.error(
                        "invalid_workflow", relative, f"Job {job_name} must be an object"
                    )
                    continue
                if job.get("runs-on") != "ubuntu-latest":
                    result.error(
                        "invalid_workflow",
                        relative,
                        f"Job {job_name} must run on ubuntu-latest",
                    )
                if "permissions" in job:
                    result.error(
                        "invalid_workflow",
                        relative,
                        f"Job {job_name} must not override permissions",
                    )

        if _workflow_uses(document) != contract["uses"]:
            result.error("invalid_workflow", relative, "Workflow actions are not exact")
        if "concurrency" in contract and document.get("concurrency") != contract["concurrency"]:
            result.error("invalid_workflow", relative, "Workflow concurrency is not exact")
        if _contains_contents_write(document):
            result.error("invalid_workflow", relative, "contents: write is forbidden")

        strings = _workflow_strings(document)
        lowered = "\n".join(strings).casefold()
        for forbidden in FORBIDDEN_WORKFLOW_STRINGS:
            if forbidden.casefold() in lowered:
                result.error(
                    "invalid_workflow",
                    relative,
                    f"Forbidden workflow capability: {forbidden}",
                )
        for required in contract["required_strings"]:
            if not any(required in value for value in strings):
                result.error(
                    "invalid_workflow",
                    relative,
                    f"Missing decoded workflow contract: {required}",
                )

    return result


def _invalid_field(
    result: ValidationResult, relative: str, field_id: str, detail: str
) -> None:
    result.error("invalid_field", relative, f"{field_id}: {detail}")


def _validate_issue_config(
    relative: str, config: object, result: ValidationResult
) -> None:
    if not isinstance(config, dict):
        result.error("invalid_config", relative, "Issue config must be an object")
        return

    if config.get("blank_issues_enabled") is not False:
        result.error(
            "invalid_config",
            relative,
            "blank_issues_enabled must be the boolean false",
        )

    links = config.get("contact_links")
    if not isinstance(links, list) or not any(
        isinstance(link, dict) and link.get("url") == DISCUSSIONS_URL
        for link in links
    ):
        result.error(
            "invalid_config",
            relative,
            f"contact_links must include {DISCUSSIONS_URL}",
        )


def _validate_form_field(
    filename: str,
    relative: str,
    field_id: str,
    field: dict[str, object],
    spec: tuple[str, str, bool, tuple[str, ...] | None],
    result: ValidationResult,
) -> None:
    expected_type, expected_label, required, expected_options = spec
    if field.get("type") != expected_type:
        _invalid_field(result, relative, field_id, f"type must be {expected_type}")

    attributes = field.get("attributes")
    if not isinstance(attributes, dict):
        _invalid_field(result, relative, field_id, "attributes must be an object")
        return
    if attributes.get("label") != expected_label:
        _invalid_field(
            result, relative, field_id, f"label must be {expected_label}"
        )

    if expected_type == "checkboxes":
        expected_label_text = CHECKBOX_OPTION_LABELS[filename][field_id]
        expected_checkbox_options = [
            {"label": expected_label_text, "required": True}
        ]
        if attributes.get("options") != expected_checkbox_options:
            _invalid_field(
                result,
                relative,
                field_id,
                "checkbox option and required flag must match the contract",
            )
        if field.get("validations") not in (None, {}):
            _invalid_field(
                result, relative, field_id, "field-level validations are not allowed"
            )
        return

    validations = field.get("validations")
    if required:
        if (
            not isinstance(validations, dict)
            or validations.get("required") is not True
        ):
            _invalid_field(result, relative, field_id, "required must be true")
    elif validations not in (None, {}):
        _invalid_field(result, relative, field_id, "field must remain optional")

    if expected_options is not None and attributes.get("options") != list(
        expected_options
    ):
        _invalid_field(
            result,
            relative,
            field_id,
            "options must exactly match " + "/".join(expected_options),
        )

    if field_id == "owner_response" and attributes.get(
        "description"
    ) != DECISION_OWNER_RESPONSE_HELP:
        _invalid_field(
            result,
            relative,
            field_id,
            "description must preserve the wishsoul Decision response protocol",
        )


def _validate_issue_form(
    filename: str, relative: str, document: object, result: ValidationResult
) -> None:
    if not isinstance(document, dict):
        result.error("invalid_template", relative, "Issue Form must be an object")
        return

    body = document.get("body")
    if not isinstance(body, list):
        result.error("invalid_template", relative, "Issue Form body must be a list")
        return

    specs = FORM_FIELD_SPECS[filename]
    seen: set[str] = set()
    for index, field in enumerate(body):
        if not isinstance(field, dict):
            result.error(
                "invalid_template",
                relative,
                f"Issue Form field at index {index} must be an object",
            )
            continue

        field_id = field.get("id")
        if not isinstance(field_id, str) or not field_id:
            result.error(
                "missing_field_id",
                relative,
                f"Issue Form field at index {index} must have an id",
            )
            continue
        if field_id in seen:
            result.error(
                "duplicate_field_id", relative, f"Duplicate field id: {field_id}"
            )
            continue
        seen.add(field_id)

        spec = specs.get(field_id)
        if spec is None:
            result.error(
                "unknown_field_id", relative, f"Unknown field id: {field_id}"
            )
            continue
        _validate_form_field(
            filename, relative, field_id, field, spec, result
        )

    for field_id in sorted(set(specs) - seen):
        result.error(
            "missing_field_id", relative, f"Required field id is missing: {field_id}"
        )


def validate_template_contracts(root: Path) -> ValidationResult:
    result = ValidationResult()
    template_directory = root / ".github/ISSUE_TEMPLATE"
    actual_forms = {
        path.name for path in template_directory.glob("*.yml")
    } - {"config.yml"}
    for filename in sorted(actual_forms - TEMPLATE_FORM_FILES):
        relative = f".github/ISSUE_TEMPLATE/{filename}"
        result.error("unexpected_path", relative, f"Unexpected Issue Form: {relative}")

    prompt_directory = root / ".github/codex/prompts"
    try:
        actual_prompts = (
            {path.name for path in prompt_directory.iterdir()}
            if prompt_directory.is_dir()
            else set()
        )
    except OSError as error:
        actual_prompts = set()
        result.error(
            "unreadable_path",
            ".github/codex/prompts",
            str(error),
        )
    for filename in sorted(actual_prompts - set(PROMPT_MARKERS)):
        relative = f".github/codex/prompts/{filename}"
        result.error(
            "unexpected_path", relative, f"Unexpected Codex prompt: {relative}"
        )

    paths = (
        "AGENTS.md",
        ".github/ISSUE_TEMPLATE/config.yml",
        *(f".github/ISSUE_TEMPLATE/{name}" for name in sorted(TEMPLATE_FORM_FILES)),
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/CODEOWNERS",
        *(
            f".github/codex/prompts/{name}"
            for name in sorted(PROMPT_MARKERS)
        ),
    )
    texts = {
        relative: text
        for relative in paths
        if (text := _read_contract_text(root, relative, result)) is not None
    }

    config_relative = ".github/ISSUE_TEMPLATE/config.yml"
    form_relatives = {
        filename: f".github/ISSUE_TEMPLATE/{filename}"
        for filename in sorted(TEMPLATE_FORM_FILES)
    }
    yaml_relatives = (config_relative, *form_relatives.values())
    parsed_documents: dict[str, object] = {}
    if any(relative in texts for relative in yaml_relatives):
        ruby = shutil.which("ruby")
        if ruby is None:
            result.error(
                "yaml_parser_missing",
                "ruby",
                "Ruby Psych is required for Issue Form parsing",
            )
        else:
            for relative in yaml_relatives:
                if relative not in texts:
                    continue
                parsed, document = _parse_template_yaml(
                    root / relative, relative, ruby, result
                )
                if parsed:
                    parsed_documents[relative] = document

    if config_relative in parsed_documents:
        _validate_issue_config(
            config_relative, parsed_documents[config_relative], result
        )

    for filename, relative in form_relatives.items():
        if relative in parsed_documents:
            _validate_issue_form(
                filename, relative, parsed_documents[relative], result
            )

    if (agents := texts.get("AGENTS.md")) is not None:
        for heading in REQUIRED_AGENT_HEADINGS:
            _require_marker(result, "AGENTS.md", agents, f"## {heading}")
        for marker in REQUIRED_AGENT_MARKERS:
            _require_marker(result, "AGENTS.md", agents, marker)

    for filename, markers in PROMPT_MARKERS.items():
        relative = f".github/codex/prompts/{filename}"
        if (prompt := texts.get(relative)) is not None:
            active_prompt = _active_markdown_text(prompt)
            headings = set(PROMPT_HEADING_RE.findall(active_prompt))
            for heading in REQUIRED_PROMPT_HEADINGS:
                if heading not in headings:
                    _require_marker(result, relative, "", f"## {heading}")
            for marker in markers:
                _require_marker(result, relative, active_prompt, marker)

    pr_relative = ".github/PULL_REQUEST_TEMPLATE.md"
    if (pr_template := texts.get(pr_relative)) is not None:
        if not pr_template.startswith("Closes #"):
            _require_marker(result, pr_relative, "", "Closes #")
        for heading in REQUIRED_PR_HEADINGS:
            _require_marker(result, pr_relative, pr_template, f"## {heading}")
        for marker in ("Baseline:", "Requirements:", "Risk:", "Human gate:"):
            _require_marker(result, pr_relative, pr_template, marker)

    if (codeowners := texts.get(".github/CODEOWNERS")) is not None:
        lines = {
            line.strip()
            for line in codeowners.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        for line in sorted(REQUIRED_CODEOWNER_LINES - lines):
            _require_marker(result, ".github/CODEOWNERS", codeowners, line)
        for line in sorted(lines - REQUIRED_CODEOWNER_LINES):
            result.error(
                "unexpected_marker",
                ".github/CODEOWNERS",
                f"Unexpected CODEOWNERS entry: {line}",
            )

    return result


def validate_security_boundaries(root: Path) -> ValidationResult:
    result = ValidationResult()
    for relative in SECURITY_POLICY_PATHS:
        path = root / relative
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            result.error("missing_security_boundary", relative, str(error))
            continue
        for phrase, pattern in SECURITY_BOUNDARY_PATTERNS:
            if re.search(pattern, text, flags=re.IGNORECASE) is None:
                result.error("missing_security_boundary", relative, phrase)
    return result


def validate_repository(root: Path) -> ValidationResult:
    result = ValidationResult()

    template_result = validate_template_contracts(root)
    result.errors.extend(template_result.errors)
    result.warnings.extend(template_result.warnings)

    workflow_result = validate_workflow_contracts(root)
    result.errors.extend(workflow_result.errors)
    result.warnings.extend(workflow_result.warnings)

    security_result = validate_security_boundaries(root)
    result.errors.extend(security_result.errors)
    result.warnings.extend(security_result.warnings)

    for relative in REQUIRED_PATHS:
        if not (root / relative).is_file():
            result.error(
                "missing_path", relative, f"Required file is missing: {relative}"
            )

    for relative in (
        "docs/product/requirements.schema.json",
        "docs/baselines/baseline.schema.json",
        "docs/adr/adr.schema.json",
    ):
        path = root / relative
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            result.error("invalid_json", relative, str(error))

    for legacy in LEGACY_PATHS:
        if (root / legacy).exists():
            result.error(
                "legacy_path", legacy, f"Legacy source path still exists: {legacy}"
            )

    registry_requirement_ids: frozenset[str] | None = None
    try:
        registry_requirements = _load_registered_requirements(
            root / "docs/product/requirements.yaml"
        )
        registry_requirement_ids = frozenset(registry_requirements)
        prd_requirements = _load_prd_requirements(root / "docs/product/PRD.md")
        if registry_requirements != prd_requirements:
            missing_ids = sorted(prd_requirements.keys() - registry_requirements.keys())
            extra_ids = sorted(registry_requirements.keys() - prd_requirements.keys())
            common_ids = registry_requirements.keys() & prd_requirements.keys()
            mismatched_ids = sorted(
                requirement_id
                for requirement_id in common_ids
                if registry_requirements[requirement_id]
                != prd_requirements[requirement_id]
            )
            details = {
                "missing": [
                    {"id": requirement_id, "prd_title": prd_requirements[requirement_id]}
                    for requirement_id in missing_ids
                ],
                "extra": [
                    {
                        "id": requirement_id,
                        "registry_title": registry_requirements[requirement_id],
                    }
                    for requirement_id in extra_ids
                ],
                "title_mismatches": [
                    {
                        "id": requirement_id,
                        "prd_title": prd_requirements[requirement_id],
                        "registry_title": registry_requirements[requirement_id],
                    }
                    for requirement_id in mismatched_ids
                ],
            }
            result.error(
                "registry_mismatch",
                "docs/product/requirements.yaml",
                "Registry requirements differ from PRD headings: "
                + json.dumps(details, ensure_ascii=False, sort_keys=True),
            )
    except (OSError, ValueError) as error:
        result.error(
            "invalid_registry", "docs/product/requirements.yaml", str(error)
        )

    baseline_directory = root / "docs/baselines"
    if registry_requirement_ids is not None:
        try:
            load_baseline_ids(baseline_directory, registry_requirement_ids)
        except BaselineValidationError as error:
            result.error("invalid_baseline", "docs/baselines", str(error))
    elif any(baseline_directory.glob("BL-*.yaml")):
        result.error(
            "invalid_baseline",
            "docs/baselines",
            "Cannot validate Baselines without a valid Requirement registry",
        )

    ruby = shutil.which("ruby")
    if ruby is None:
        result.error(
            "yaml_parser_missing", "ruby", "Ruby Psych is required for YAML syntax checks"
        )
    else:
        for path in sorted((root / ".github").rglob("*.yml")):
            try:
                completed = subprocess.run(
                    [
                        ruby,
                        "-ryaml",
                        "-e",
                        "YAML.parse_file(ARGV.fetch(0))",
                        str(path),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
            except OSError as error:
                result.error(
                    "yaml_parser_failure", str(path.relative_to(root)), str(error)
                )
                continue
            if completed.returncode != 0:
                result.error(
                    "invalid_yaml",
                    str(path.relative_to(root)),
                    completed.stderr.strip(),
                )

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate repository contracts")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--format", choices=("text", "json"), default="text")
    arguments = parser.parse_args(argv)

    result = validate_repository(arguments.root)
    if arguments.format == "json":
        print(json.dumps(result.to_dict(), ensure_ascii=False, sort_keys=True))
    else:
        for error in result.errors:
            print(f"{error.code}: {error.field}: {error.message}")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
