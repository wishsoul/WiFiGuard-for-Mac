from __future__ import annotations

import argparse
from collections.abc import Mapping
import json
from pathlib import Path
import re
import subprocess

if __package__:
    from .governance_core import ValidationResult, normalize_repo_path, parse_requirement_ids
    from .validate_repository import load_registered_requirement_ids
else:
    from governance_core import ValidationResult, normalize_repo_path, parse_requirement_ids
    from validate_repository import load_registered_requirement_ids


def validate_traceability(
    changed_paths: set[str],
    baseline_documents: Mapping[str, str] | None = None,
    known_requirements: frozenset[str] = frozenset(),
) -> ValidationResult:
    result = ValidationResult()
    documents = baseline_documents or {}
    normalized_paths: set[str] = set()
    for raw_path in sorted(changed_paths):
        try:
            normalized_paths.add(normalize_repo_path(raw_path))
        except ValueError as error:
            result.error("invalid_path", raw_path, str(error))

    if "docs/product/PRD.md" in normalized_paths:
        required = {
            "docs/product/requirements.yaml",
            "docs/product/changelog.md",
        }
        for missing in sorted(required - normalized_paths):
            result.error(
                "missing_traceability_change", missing, f"PRD changes require {missing}"
            )
    if (
        "docs/product/requirements.yaml" in normalized_paths
        and "docs/product/changelog.md" not in normalized_paths
    ):
        result.error(
            "missing_traceability_change",
            "docs/product/changelog.md",
            "Registry changes require changelog",
        )
    if (
        {"docs/ux/UX.md", "docs/architecture/architecture.md"} & normalized_paths
        and "docs/product/changelog.md" not in normalized_paths
    ):
        result.error(
            "missing_traceability_change",
            "docs/product/changelog.md",
            "UX or Architecture changes require changelog",
        )
    baseline_paths = sorted(
        item
        for item in normalized_paths
        if re.fullmatch(r"docs/baselines/BL-.+\.yaml", item)
    )
    for path in baseline_paths:
        text = documents.get(path, "")
        required_fields = (
            "id",
            "created_at",
            "prd_commit",
            "ux_commit",
            "architecture_commit",
            "accepted_adrs",
            "requirements",
        )
        if any(
            re.search(rf"(?m)^{re.escape(field)}:", text) is None
            for field in required_fields
        ):
            result.error(
                "invalid_baseline",
                path,
                "Concrete Baseline is missing required fields",
            )
        for requirement_id in parse_requirement_ids(text):
            if requirement_id not in known_requirements:
                result.error("unknown_requirement", path, requirement_id)
    return result


def _run_git(arguments: list[str], *, allow_failure: bool = False) -> str | None:
    completed = subprocess.run(
        ["git", *arguments], capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        if allow_failure:
            return None
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        raise ValueError(detail)
    return completed.stdout


def _print_result(result: ValidationResult, output_format: str) -> None:
    if output_format == "json":
        print(json.dumps(result.to_dict(), sort_keys=True))
    elif result.ok:
        print("OK")
    else:
        for error in result.errors:
            print(f"ERROR {error.code} [{error.field}] {error.message}")


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate specification traceability")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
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
    try:
        output = _run_git(["diff", "--name-only", args.base, args.head])
        if output is None:
            raise ValueError("git diff returned no output")
        changed_paths = {line for line in output.splitlines() if line}
        known_requirements = frozenset(
            load_registered_requirement_ids(args.requirements_file)
        )
        baseline_documents: dict[str, str] = {}
        for path in sorted(
            item
            for item in changed_paths
            if re.fullmatch(r"docs/baselines/BL-.+\.yaml", item)
        ):
            text = _run_git(["show", f"{args.head}:{path}"], allow_failure=True)
            baseline_documents[path] = text or ""
    except (OSError, UnicodeError, ValueError) as error:
        result.error("git_read_failed", "Input", str(error))
        _print_result(result, args.format)
        return 1
    result = validate_traceability(
        changed_paths, baseline_documents, known_requirements
    )
    _print_result(result, args.format)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
