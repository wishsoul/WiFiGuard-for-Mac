from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import subprocess
from typing import Literal

if __package__:
    from .governance_core import parse_requirement_ids
else:
    from governance_core import parse_requirement_ids


REQUIREMENT_PATTERN = r"(?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*\d{3}"
MARKDOWN_REQUIREMENT_RE = re.compile(
    rf"(?ms)^###\s+({REQUIREMENT_PATTERN})\b[^\n]*\n.*?(?=^###\s+|\Z)"
)
REGISTRY_REQUIREMENT_RE = re.compile(
    rf"(?ms)^  - id:\s+({REQUIREMENT_PATTERN})\s*$\n?.*?(?=^  - id:\s+|\Z)"
)
GOVERNED_PREFIXES = (
    "docs/product/",
    "docs/ux/",
    "docs/architecture/",
    "docs/adr/",
    "docs/baselines/",
)
HIGH_RISK_PATHS = frozenset(
    (
        "docs/architecture/security-boundaries.md",
        "docs/architecture/dependency-rules.md",
    )
)


@dataclass(frozen=True)
class RequirementChange:
    requirement_id: str
    kind: Literal["added", "removed", "modified"]


@dataclass(frozen=True)
class SpecImpact:
    changes: tuple[RequirementChange, ...]
    requires_full_revalidation: bool


def _normalize_block(block: str) -> str:
    return "\n".join(line.rstrip() for line in block.splitlines()).strip()


def _extract_requirement_blocks(text: str) -> dict[str, str]:
    blocks: dict[str, str] = {}
    for pattern in (MARKDOWN_REQUIREMENT_RE, REGISTRY_REQUIREMENT_RE):
        for match in pattern.finditer(text.replace("\r\n", "\n")):
            blocks[match.group(1)] = _normalize_block(match.group(0))
    return blocks


def compare_requirement_blocks(
    base_text: str, head_text: str
) -> tuple[RequirementChange, ...]:
    base = _extract_requirement_blocks(base_text)
    head = _extract_requirement_blocks(head_text)
    changes: list[RequirementChange] = []
    for requirement_id in sorted(base.keys() | head.keys()):
        if requirement_id not in base:
            kind: Literal["added", "removed", "modified"] = "added"
        elif requirement_id not in head:
            kind = "removed"
        elif base[requirement_id] != head[requirement_id]:
            kind = "modified"
        else:
            continue
        changes.append(RequirementChange(requirement_id, kind))
    return tuple(changes)


def detect_spec_impact(documents: Mapping[str, tuple[str, str]]) -> SpecImpact:
    by_id: dict[str, RequirementChange] = {}
    requires_full = False
    for path, (base_text, head_text) in sorted(documents.items()):
        if base_text == head_text:
            continue
        if path in HIGH_RISK_PATHS or path.startswith(
            ("docs/adr/", "docs/baselines/")
        ):
            requires_full = True
        elif path in {"docs/product/PRD.md", "docs/product/requirements.yaml"}:
            block_changes = compare_requirement_blocks(base_text, head_text)
            for change in block_changes:
                by_id[change.requirement_id] = change
            if not block_changes:
                requires_full = True
        elif path.startswith(GOVERNED_PREFIXES):
            explicit_ids = set(parse_requirement_ids(base_text + "\n" + head_text))
            if explicit_ids:
                for requirement_id in sorted(explicit_ids):
                    by_id[requirement_id] = RequirementChange(
                        requirement_id, "modified"
                    )
            else:
                requires_full = True
    return SpecImpact(tuple(by_id[key] for key in sorted(by_id)), requires_full)


def _run_git(arguments: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *arguments], capture_output=True, text=True, check=False
    )


def _git_text(ref: str, path: str) -> str:
    completed = _run_git(["show", f"{ref}:{path}"])
    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        raise ValueError(detail)
    return completed.stdout


def _git_path_exists(ref: str, path: str) -> bool:
    completed = _run_git(["ls-tree", "-z", "--name-only", ref, "--", path])
    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        raise ValueError(detail)
    return completed.stdout.rstrip("\0") == path


def _load_git_documents(base: str, head: str) -> dict[str, tuple[str, str]]:
    changed = _run_git(["diff", "--no-renames", "--name-only", "-z", base, head])
    if changed.returncode != 0:
        detail = changed.stderr.strip() or f"exit status {changed.returncode}"
        raise ValueError(detail)
    changed_paths = sorted(
        path
        for path in changed.stdout.split("\0")
        if path.startswith(GOVERNED_PREFIXES)
    )
    documents: dict[str, tuple[str, str]] = {}
    for path in changed_paths:
        base_text = _git_text(base, path) if _git_path_exists(base, path) else ""
        head_text = _git_text(head, path) if _git_path_exists(head, path) else ""
        documents[path] = (base_text, head_text)
    return documents


def _impact_dict(impact: SpecImpact) -> dict[str, object]:
    return {
        "changes": [asdict(change) for change in impact.changes],
        "requires_full_revalidation": impact.requires_full_revalidation,
    }


def _print_impact(impact: SpecImpact, output_format: str) -> None:
    if output_format == "json":
        print(json.dumps(_impact_dict(impact), sort_keys=True))
        return
    for change in impact.changes:
        print(f"{change.requirement_id}: {change.kind}")
    print(f"requires_full_revalidation: {str(impact.requires_full_revalidation).lower()}")


def _print_error(code: str, message: str, output_format: str) -> None:
    if output_format == "json":
        print(json.dumps({"error": {"code": code, "message": message}}, sort_keys=True))
    else:
        print(f"ERROR {code}: {message}")


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Detect specification impact")
    parser.add_argument("--base")
    parser.add_argument("--head")
    parser.add_argument("--base-file", type=Path)
    parser.add_argument("--head-file", type=Path)
    parser.add_argument("--path", default="docs/product/PRD.md")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    git_mode = args.base is not None and args.head is not None
    file_mode = args.base_file is not None and args.head_file is not None
    partial_git = (args.base is None) != (args.head is None)
    partial_files = (args.base_file is None) != (args.head_file is None)
    if git_mode == file_mode or partial_git or partial_files:
        _print_error(
            "git_read_failed",
            "Use exactly one complete Git-ref or file pair",
            args.format,
        )
        return 1
    try:
        if git_mode:
            documents = _load_git_documents(args.base, args.head)
        else:
            documents = {
                args.path: (
                    args.base_file.read_text(encoding="utf-8"),
                    args.head_file.read_text(encoding="utf-8"),
                )
            }
    except (OSError, UnicodeError, ValueError) as error:
        code = "git_read_failed" if git_mode else "file_read_failed"
        _print_error(code, str(error), args.format)
        return 1
    _print_impact(detect_spec_impact(documents), args.format)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
