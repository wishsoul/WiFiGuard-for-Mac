from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
from typing import Mapping

if __package__:
    from .governance_core import (
        ValidationResult,
        extract_markdown_section,
        normalize_repo_path,
        parse_metadata_values,
        parse_requirement_ids,
    )
    from .validate_repository import load_registered_requirement_ids
else:
    from governance_core import (
        ValidationResult,
        extract_markdown_section,
        normalize_repo_path,
        parse_metadata_values,
        parse_requirement_ids,
    )
    from validate_repository import load_registered_requirement_ids


@dataclass(frozen=True)
class IssueValidationContext:
    known_baselines: frozenset[str]
    known_requirements: frozenset[str]
    dependency_states: Mapping[int, str]


REQUIRED_HEADINGS = (
    "Objective",
    "Product baseline",
    "Context",
    "In scope",
    "Out of scope",
    "Acceptance criteria",
    "Test requirements",
    "Allowed paths",
    "Forbidden paths",
    "Dependencies",
    "Risk",
    "Human gate",
    "Completion evidence",
)


def _list_items(section: str) -> list[str]:
    return re.findall(r"(?m)^\s*[-*]\s+(.+?)\s*$", section)


def validate_issue_body(body: str, context: IssueValidationContext) -> ValidationResult:
    result = ValidationResult()
    sections = {
        name: extract_markdown_section(body, name) for name in REQUIRED_HEADINGS
    }
    for name, value in sections.items():
        if not value:
            result.error("missing_field", name, f"{name} is required")

    baselines = parse_metadata_values(body, "Baseline")
    if len(baselines) != 1:
        result.error(
            "missing_baseline", "Product baseline", "Exactly one Baseline is required"
        )
    elif baselines[0] not in context.known_baselines:
        result.error("unknown_baseline", "Product baseline", baselines[0])

    requirement_values = parse_metadata_values(body, "Requirements")
    requirement_ids = parse_requirement_ids(",".join(requirement_values))
    if not requirement_ids:
        result.error(
            "missing_requirements",
            "Product baseline",
            "At least one Requirement ID is required",
        )
    for requirement_id in requirement_ids:
        if requirement_id not in context.known_requirements:
            result.error("unknown_requirement", "Product baseline", requirement_id)

    acceptance = sections.get("Acceptance criteria") or ""
    if re.search(r"(?m)^\s*-\s*\[[ xX]\]\s+\S", acceptance) is None:
        result.error(
            "missing_acceptance_checkbox",
            "Acceptance criteria",
            "At least one checkbox is required",
        )

    allowed_paths = _list_items(sections.get("Allowed paths") or "")
    if not allowed_paths:
        result.error(
            "missing_allowed_paths",
            "Allowed paths",
            "At least one allowed path is required",
        )
    path_items = allowed_paths + _list_items(sections.get("Forbidden paths") or "")
    for path in path_items:
        try:
            normalize_repo_path(path.strip("`"))
        except ValueError as error:
            result.error("invalid_path", "Paths", str(error))

    dependency_section = sections.get("Dependencies") or ""
    if dependency_section.strip() != "Blocked by: None":
        dependency_numbers = [
            int(value) for value in re.findall(r"#(\d+)", dependency_section)
        ]
        if not dependency_numbers:
            result.error(
                "missing_dependencies",
                "Dependencies",
                "Use Blocked by: None or Issue numbers",
            )
        for number in dependency_numbers:
            state = context.dependency_states.get(number)
            if state is None:
                result.error(
                    "unknown_dependency",
                    "Dependencies",
                    f"Issue #{number} state is unknown",
                )
            elif state != "CLOSED":
                result.error(
                    "open_dependency", "Dependencies", f"Issue #{number} is {state}"
                )

    risk = (sections.get("Risk") or "").strip()
    if risk not in {"Low", "Medium", "High", "Critical"}:
        result.error("invalid_risk", "Risk", risk)
    human_gate = (sections.get("Human gate") or "").strip()
    if human_gate not in {
        "None",
        "Product",
        "UX",
        "Security",
        "Architecture",
        "Release",
    }:
        result.error("invalid_human_gate", "Human gate", human_gate)
    return result


def _load_baseline_ids(directory: Path) -> frozenset[str]:
    if not directory.is_dir():
        raise ValueError(f"baseline directory is missing: {directory}")
    baseline_ids: set[str] = set()
    for path in sorted(directory.glob("BL-*.yaml")):
        text = path.read_text(encoding="utf-8")
        matches = re.findall(r"(?m)^id:\s*(\S+)\s*$", text)
        if len(matches) != 1 or path.stem != matches[0]:
            raise ValueError(f"invalid baseline identity: {path}")
        if matches[0] in baseline_ids:
            raise ValueError(f"duplicate baseline id: {matches[0]}")
        baseline_ids.add(matches[0])
    return frozenset(baseline_ids)


def _load_dependency_states(path: Path) -> dict[int, str]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("dependency state file must be a JSON object")
    states: dict[int, str] = {}
    for raw_number, state in document.items():
        if not isinstance(raw_number, str) or not raw_number.isdigit():
            raise ValueError("dependency state keys must be Issue numbers")
        if not isinstance(state, str) or not state:
            raise ValueError("dependency states must be non-empty strings")
        states[int(raw_number)] = state
    return states


def _run_gh_json(arguments: list[str]) -> object:
    completed = subprocess.run(
        ["gh", *arguments], capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        raise ValueError(detail)
    return json.loads(completed.stdout)


def _load_live_issue(repository: str, issue: int) -> tuple[str, dict[int, str]]:
    document = _run_gh_json(
        ["issue", "view", str(issue), "--repo", repository, "--json", "body"]
    )
    if not isinstance(document, dict) or not isinstance(document.get("body"), str):
        raise ValueError("GitHub Issue response is missing body")
    body = document["body"]
    states: dict[int, str] = {}
    for number in sorted({int(value) for value in re.findall(r"#(\d+)", body)}):
        dependency = _run_gh_json(
            ["issue", "view", str(number), "--repo", repository, "--json", "state"]
        )
        if not isinstance(dependency, dict) or not isinstance(
            dependency.get("state"), str
        ):
            raise ValueError(f"GitHub Issue #{number} response is missing state")
        states[number] = dependency["state"]
    return body, states


def _print_result(result: ValidationResult, output_format: str) -> None:
    if output_format == "json":
        print(json.dumps(result.to_dict(), sort_keys=True))
        return
    if result.ok:
        print("OK")
        return
    for error in result.errors:
        print(f"ERROR {error.code} [{error.field}] {error.message}")


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate Definition of Ready")
    parser.add_argument("--body-file", type=Path)
    parser.add_argument("--repository")
    parser.add_argument("--issue", type=int)
    parser.add_argument("--baselines-dir", type=Path, default=Path("docs/baselines"))
    parser.add_argument(
        "--requirements-file",
        type=Path,
        default=Path("docs/product/requirements.yaml"),
    )
    parser.add_argument("--dependency-state-file", type=Path)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    result = ValidationResult()
    offline = args.body_file is not None
    live = args.repository is not None and args.issue is not None
    if offline == live or (args.repository is None) != (args.issue is None):
        result.error(
            "github_read_failed",
            "Input",
            "Use exactly one of --body-file or --repository with --issue",
        )
        _print_result(result, args.format)
        return 1

    try:
        known_baselines = _load_baseline_ids(args.baselines_dir)
        known_requirements = frozenset(
            load_registered_requirement_ids(args.requirements_file)
        )
        if offline:
            body = args.body_file.read_text(encoding="utf-8")
            states = (
                _load_dependency_states(args.dependency_state_file)
                if args.dependency_state_file is not None
                else {}
            )
        else:
            body, states = _load_live_issue(args.repository, args.issue)
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as error:
        result.error("github_read_failed", "Input", str(error))
        _print_result(result, args.format)
        return 1

    context = IssueValidationContext(
        known_baselines=known_baselines,
        known_requirements=known_requirements,
        dependency_states=states,
    )
    result = validate_issue_body(body, context)
    _print_result(result, args.format)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
