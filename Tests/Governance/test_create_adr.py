from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from scripts.governance.create_adr import (
    candidate_filename,
    main,
    parse_decision,
    render_adr,
)


def decision_issue() -> dict[str, object]:
    return {
        "number": 17,
        "title": "Decision required: storage",
        "body": "## Option A\nSQLite",
    }


def decision_comment() -> dict[str, object]:
    return {
        "body": "DECISION: A",
        "author": {"login": "wishsoul"},
        "createdAt": "2026-07-10T10:00:00Z",
    }


def webhook_comment(login: str = "wishsoul") -> dict[str, object]:
    return {
        "body": "DECISION: A",
        "user": {"login": login},
        "created_at": "2026-07-10T10:00:00Z",
    }


class CreateADRTests(unittest.TestCase):
    def test_webhook_comment_is_accepted_without_weakening_owner_check(self) -> None:
        record = parse_decision(decision_issue(), webhook_comment(), "wishsoul")
        self.assertEqual(record.option, "A")
        self.assertEqual(record.owner, "wishsoul")
        self.assertEqual(record.decided_at, "2026-07-10T10:00:00Z")

        with self.assertRaisesRegex(ValueError, "owner_mismatch"):
            parse_decision(decision_issue(), webhook_comment("not-wishsoul"), "wishsoul")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            issue_path = root / "issue.json"
            comment_path = root / "comment.json"
            output = root / "adr"
            output.mkdir()
            issue_path.write_text(json.dumps(decision_issue()), encoding="utf-8")
            comment_path.write_text(json.dumps(webhook_comment()), encoding="utf-8")
            stdout = StringIO()
            with redirect_stdout(stdout):
                exit_code = main(
                    [
                        "--issue-json",
                        str(issue_path),
                        "--comment-json",
                        str(comment_path),
                        "--expected-owner",
                        "wishsoul",
                        "--output-dir",
                        str(output),
                    ]
                )
            self.assertEqual(exit_code, 0, stdout.getvalue())
            self.assertTrue((output / "ADR-DRAFT-ISSUE-17.md").is_file())

    def test_owner_mismatch_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "owner_mismatch"):
            parse_decision(decision_issue(), decision_comment(), "someone-else")

    def test_invalid_response_is_rejected(self) -> None:
        comment = decision_comment()
        comment["body"] = "Please use DECISION: A"
        with self.assertRaisesRegex(ValueError, "invalid_decision"):
            parse_decision(decision_issue(), comment, "wishsoul")

    def test_accepted_option_is_recorded(self) -> None:
        record = parse_decision(
            issue=decision_issue(),
            comment=decision_comment(),
            expected_owner="wishsoul",
        )
        self.assertEqual(record.option, "A")
        self.assertEqual(record.decision, "SQLite")
        self.assertIn("decision_issue: 17", render_adr(record))

    def test_candidate_filename_is_deterministic(self) -> None:
        record = parse_decision(decision_issue(), decision_comment(), "wishsoul")
        self.assertEqual(candidate_filename(record), "ADR-DRAFT-ISSUE-17.md")

    def test_rendered_candidate_has_complete_metadata_and_explicit_unknowns(self) -> None:
        text = render_adr(
            parse_decision(decision_issue(), decision_comment(), "wishsoul")
        )
        for field in (
            "status: Proposed",
            "decision_issue: 17",
            "decided_by: wishsoul",
            "decided_at: 2026-07-10T10:00:00Z",
            "decision: SQLite",
            "consequences: Not specified by Decision Issue",
            "baseline_impact: Not specified by Decision Issue",
            "security_impact: Not specified by Decision Issue",
        ):
            self.assertIn(field, text)
        self.assertIn("## Context\n\nNot specified by Decision Issue", text)

    def test_multiline_decision_cannot_inject_frontmatter(self) -> None:
        issue = decision_issue()
        issue["body"] = "## Option A\nSQLite\nstatus: Accepted"
        text = render_adr(parse_decision(issue, decision_comment(), "wishsoul"))
        self.assertIn('decision: "SQLite\\nstatus: Accepted"', text)
        self.assertNotIn("\ndecision: SQLite\nstatus: Accepted\n", text)

    def test_yaml_reserved_decision_is_quoted_as_a_string(self) -> None:
        issue = decision_issue()
        issue["body"] = "## Option A\nnull"
        text = render_adr(parse_decision(issue, decision_comment(), "wishsoul"))
        self.assertIn('decision: "null"', text)

    def test_cli_rejects_duplicate_candidate_without_overwriting(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            issue_path = root / "issue.json"
            comment_path = root / "comment.json"
            output_dir = root / "output"
            output_dir.mkdir()
            issue_path.write_text(json.dumps(decision_issue()), encoding="utf-8")
            comment_path.write_text(json.dumps(decision_comment()), encoding="utf-8")
            candidate = output_dir / "ADR-DRAFT-ISSUE-17.md"
            candidate.write_text("existing", encoding="utf-8")
            stdout = StringIO()
            with redirect_stdout(stdout):
                exit_code = main(
                    [
                        "--issue-json",
                        str(issue_path),
                        "--comment-json",
                        str(comment_path),
                        "--expected-owner",
                        "wishsoul",
                        "--output-dir",
                        str(output_dir),
                    ]
                )
            self.assertEqual(exit_code, 1)
            self.assertIn("duplicate_adr_candidate", stdout.getvalue())
            self.assertEqual(candidate.read_text(encoding="utf-8"), "existing")


if __name__ == "__main__":
    unittest.main()
