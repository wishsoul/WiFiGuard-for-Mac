from __future__ import annotations

import argparse
from collections.abc import Sequence
import json
from pathlib import Path
import re
import subprocess

if __package__:
    from .baseline_loader import load_baseline_ids
    from .governance_core import (
        BASELINE_ID_RE,
        REQUIREMENT_ID_RE,
        ValidationResult,
        extract_markdown_section,
        normalize_repo_path,
        parse_strict_metadata_list,
        path_matches,
    )
    from .validate_repository import load_registered_requirement_ids
else:
    from baseline_loader import load_baseline_ids
    from governance_core import (
        BASELINE_ID_RE,
        REQUIREMENT_ID_RE,
        ValidationResult,
        extract_markdown_section,
        normalize_repo_path,
        parse_strict_metadata_list,
        path_matches,
    )
    from validate_repository import load_registered_requirement_ids


def _section_rules(body: str, heading: str) -> list[str]:
    section = extract_markdown_section(body, heading) or ""
    rules = re.findall(r"(?m)^\s*[-*]\s+(.+?)\s*$", section)
    return [normalize_repo_path(rule.strip("`")) for rule in rules if rule.strip()]


def validate_pr_contract(
    pr_body: str,
    issue_body: str,
    changed_paths: Sequence[str],
    known_baselines: frozenset[str],
    known_requirements: frozenset[str],
) -> ValidationResult:
    result = ValidationResult()
    if re.search(
        r"(?mi)^\s*(?:Closes|Fixes|Resolves)\s+#\d+\s*$", pr_body
    ) is None:
        result.error(
            "missing_issue_link", "Linked issue", "PR must close exactly one Issue"
        )

    pr_product_baseline = extract_markdown_section(pr_body, "Product baseline") or ""
    pr_requirement_section = extract_markdown_section(pr_body, "Requirement IDs") or ""
    issue_product_baseline = (
        extract_markdown_section(issue_body, "Product baseline") or ""
    )
    try:
        pr_baselines = parse_strict_metadata_list(
            pr_product_baseline, "Baseline", BASELINE_ID_RE
        )
        issue_baselines = parse_strict_metadata_list(
            issue_product_baseline, "Baseline", BASELINE_ID_RE
        )
    except ValueError as error:
        result.error("invalid_baseline_metadata", "Product baseline", str(error))
        pr_baselines = []
        issue_baselines = []
    if len(pr_baselines) != 1 or pr_baselines != issue_baselines:
        result.error(
            "baseline_mismatch",
            "Product baseline",
            "PR and Issue Baseline must match",
        )
    elif pr_baselines[0] not in known_baselines:
        result.error("unknown_baseline", "Product baseline", pr_baselines[0])

    try:
        pr_requirements = parse_strict_metadata_list(
            pr_requirement_section, "Requirements", REQUIREMENT_ID_RE
        )
        issue_requirements = parse_strict_metadata_list(
            issue_product_baseline, "Requirements", REQUIREMENT_ID_RE
        )
    except ValueError as error:
        result.error("invalid_requirement_metadata", "Requirement IDs", str(error))
        pr_requirements = []
        issue_requirements = []
    if pr_requirements != issue_requirements:
        result.error(
            "requirement_mismatch",
            "Requirement IDs",
            "PR and Issue IDs must match in order",
        )
    for requirement_id in pr_requirements:
        if requirement_id not in known_requirements:
            result.error("unknown_requirement", "Requirement IDs", requirement_id)

    pr_risk = extract_markdown_section(pr_body, "Risk")
    issue_risk = extract_markdown_section(issue_body, "Risk")
    if pr_risk != issue_risk:
        result.error("risk_mismatch", "Risk", "PR and Issue Risk must match")
    pr_gate = extract_markdown_section(pr_body, "Human gate")
    issue_gate = extract_markdown_section(issue_body, "Human gate")
    if pr_gate != issue_gate:
        result.error(
            "human_gate_mismatch",
            "Human gate",
            "PR and Issue Human gate must match",
        )

    try:
        allowed = _section_rules(issue_body, "Allowed paths")
        forbidden = _section_rules(issue_body, "Forbidden paths")
    except ValueError as error:
        result.error("invalid_path", "Paths", str(error))
        allowed = []
        forbidden = []
    for raw_path in changed_paths:
        try:
            path = normalize_repo_path(raw_path)
        except ValueError as error:
            result.error("invalid_path", str(raw_path), str(error))
            continue
        if any(path_matches(path, rule) for rule in forbidden):
            result.error("forbidden_path", path, f"Forbidden path changed: {path}")
        elif not any(path_matches(path, rule) for rule in allowed):
            result.error(
                "path_not_allowed", path, f"Path is outside Allowed Paths: {path}"
            )
    return result


def _run_gh_json(arguments: list[str]) -> object:
    completed = subprocess.run(
        ["gh", *arguments], capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        raise ValueError(detail)
    return json.loads(completed.stdout)


def _load_changed_paths(path: Path) -> list[str]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, list) or any(
        not isinstance(item, str) or not item for item in document
    ):
        raise ValueError("changed paths fixture must be a JSON string array")
    return document


def _load_live_pr(repository: str, number: int) -> tuple[str, str, list[str]]:
    document = _run_gh_json(
        [
            "pr",
            "view",
            str(number),
            "--repo",
            repository,
            "--json",
            "body,files,closingIssuesReferences",
        ]
    )
    if not isinstance(document, dict) or not isinstance(document.get("body"), str):
        raise ValueError("GitHub PR response is missing body")
    files = document.get("files")
    issues = document.get("closingIssuesReferences")
    if not isinstance(files, list) or any(
        not isinstance(item, dict) or not isinstance(item.get("path"), str)
        for item in files
    ):
        raise ValueError("GitHub PR response has invalid files")
    if (
        not isinstance(issues, list)
        or len(issues) != 1
        or not isinstance(issues[0], dict)
        or type(issues[0].get("number")) is not int
    ):
        raise ValueError("GitHub PR must close exactly one Issue")
    issue = _run_gh_json(
        [
            "issue",
            "view",
            str(issues[0]["number"]),
            "--repo",
            repository,
            "--json",
            "body",
        ]
    )
    if not isinstance(issue, dict) or not isinstance(issue.get("body"), str):
        raise ValueError("GitHub Issue response is missing body")
    return document["body"], issue["body"], [item["path"] for item in files]


def _print_result(result: ValidationResult, output_format: str) -> None:
    if output_format == "json":
        print(json.dumps(result.to_dict(), sort_keys=True))
    elif result.ok:
        print("OK")
    else:
        for error in result.errors:
            print(f"ERROR {error.code} [{error.field}] {error.message}")


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate a PR governance contract")
    parser.add_argument("--repository")
    parser.add_argument("--pr", type=int)
    parser.add_argument("--pr-body-file", type=Path)
    parser.add_argument("--issue-body-file", type=Path)
    parser.add_argument("--changed-paths-file", type=Path)
    parser.add_argument("--baselines-dir", type=Path, default=Path("docs/baselines"))
    parser.add_argument(
        "--requirements-file",
        type=Path,
        default=Path("docs/product/requirements.yaml"),
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    result = ValidationResult()
    live = args.repository is not None and args.pr is not None
    fixture_values = (
        args.pr_body_file,
        args.issue_body_file,
        args.changed_paths_file,
    )
    offline = all(value is not None for value in fixture_values)
    if (
        live == offline
        or (args.repository is None) != (args.pr is None)
        or (any(value is not None for value in fixture_values) and not offline)
    ):
        result.error(
            "github_read_failed",
            "Input",
            "Use live PR arguments or all three fixture files",
        )
        _print_result(result, args.format)
        return 1
    try:
        known_requirements = frozenset(
            load_registered_requirement_ids(args.requirements_file)
        )
        known_baselines = load_baseline_ids(args.baselines_dir, known_requirements)
        if live:
            pr_body, issue_body, changed_paths = _load_live_pr(
                args.repository, args.pr
            )
        else:
            pr_body = args.pr_body_file.read_text(encoding="utf-8")
            issue_body = args.issue_body_file.read_text(encoding="utf-8")
            changed_paths = _load_changed_paths(args.changed_paths_file)
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as error:
        result.error("github_read_failed", "Input", str(error))
        _print_result(result, args.format)
        return 1
    result = validate_pr_contract(
        pr_body,
        issue_body,
        changed_paths,
        known_baselines,
        known_requirements,
    )
    _print_result(result, args.format)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
