from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re

if __package__:
    from .governance_core import extract_markdown_section
else:
    from governance_core import extract_markdown_section


NOT_SPECIFIED = "Not specified by Decision Issue"


@dataclass(frozen=True)
class DecisionRecord:
    issue_number: int
    issue_title: str
    option: str
    owner: str
    decided_at: str
    context: str
    decision: str
    consequences: str
    baseline_impact: str
    security_impact: str


def parse_decision(
    issue: dict[str, object],
    comment: dict[str, object],
    expected_owner: str,
) -> DecisionRecord:
    number = issue.get("number")
    title = issue.get("title")
    body = issue.get("body")
    if (
        type(number) is not int
        or number <= 0
        or not isinstance(title, str)
        or not title.strip()
        or not isinstance(body, str)
    ):
        raise ValueError("invalid_decision_issue: malformed Decision Issue")

    author = comment.get("author")
    if not isinstance(author, dict):
        author = comment.get("user")
    login = author.get("login") if isinstance(author, dict) else None
    if login != expected_owner:
        raise ValueError("owner_mismatch: Decision comment author is not the owner")
    response = comment.get("body")
    match = (
        re.fullmatch(r"DECISION: ([A-Z0-9_-]+)", response)
        if isinstance(response, str)
        else None
    )
    if match is None:
        raise ValueError("invalid_decision: expected an exact DECISION response")
    decided_at = comment.get("createdAt")
    if decided_at is None:
        decided_at = comment.get("created_at")
    if not isinstance(decided_at, str) or not decided_at:
        raise ValueError("invalid_decision: missing decision timestamp")

    option = match.group(1)
    decision = extract_markdown_section(body, f"Option {option}")
    if not decision:
        raise ValueError("invalid_decision: selected option is missing from the Issue")

    def section(name: str) -> str:
        return extract_markdown_section(body, name) or NOT_SPECIFIED

    return DecisionRecord(
        issue_number=number,
        issue_title=title.strip(),
        option=option,
        owner=login,
        decided_at=decided_at,
        context=section("Context"),
        decision=decision,
        consequences=section("Consequences"),
        baseline_impact=section("Baseline impact"),
        security_impact=section("Security impact"),
    )


def candidate_filename(record: DecisionRecord) -> str:
    return f"ADR-DRAFT-ISSUE-{record.issue_number}.md"


def _metadata_scalar(value: str) -> str:
    reserved = {
        "null",
        "true",
        "false",
        "yes",
        "no",
        "on",
        "off",
        "~",
        ".nan",
        ".inf",
        "-.inf",
        "+.inf",
    }
    numeric = re.fullmatch(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", value)
    if (
        re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._:/-]*", value)
        and value.casefold() not in reserved
        and numeric is None
        and ": " not in value
    ):
        return value
    return json.dumps(value, ensure_ascii=False)


def render_adr(record: DecisionRecord) -> str:
    metadata = (
        f"id: ADR-DRAFT-ISSUE-{record.issue_number}",
        "status: Proposed",
        f"decision_issue: {record.issue_number}",
        f"decided_by: {_metadata_scalar(record.owner)}",
        f"decided_at: {_metadata_scalar(record.decided_at)}",
        f"decision: {_metadata_scalar(record.decision)}",
        f"consequences: {_metadata_scalar(record.consequences)}",
        f"baseline_impact: {_metadata_scalar(record.baseline_impact)}",
        f"security_impact: {_metadata_scalar(record.security_impact)}",
    )
    return "\n".join(
        (
            "---",
            *metadata,
            "---",
            "",
            f"# ADR candidate: {record.issue_title}",
            "",
            "## Context",
            "",
            record.context,
            "",
            "## Decision",
            "",
            f"Option {record.option}: {record.decision}",
            "",
            "## Consequences",
            "",
            record.consequences,
            "",
            "## Baseline impact",
            "",
            record.baseline_impact,
            "",
            "## Security impact",
            "",
            record.security_impact,
            "",
        )
    )


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate an ADR candidate")
    parser.add_argument("--issue-json", type=Path, required=True)
    parser.add_argument("--comment-json", type=Path, required=True)
    parser.add_argument("--expected-owner", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    try:
        issue = json.loads(args.issue_json.read_text(encoding="utf-8"))
        comment = json.loads(args.comment_json.read_text(encoding="utf-8"))
        if not isinstance(issue, dict) or not isinstance(comment, dict):
            raise ValueError("invalid_input: JSON inputs must be objects")
        if not args.output_dir.is_dir():
            raise ValueError("invalid_input: output directory does not exist")
        record = parse_decision(issue, comment, args.expected_owner)
        output = args.output_dir / candidate_filename(record)
        try:
            with output.open("x", encoding="utf-8") as handle:
                handle.write(render_adr(record))
        except FileExistsError:
            print(f"duplicate_adr_candidate: {output}")
            return 1
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        print(str(error) if ":" in str(error) else f"invalid_input: {error}")
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
