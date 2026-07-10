from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess


BASELINE_ID_RE = re.compile(r"BL-v[0-9]+(?:\.[0-9]+)*")
COMMIT_RE = re.compile(r"[0-9a-f]{40}")
ADR_ID_RE = re.compile(r"ADR-[0-9]{4}")
REQUIREMENT_ID_RE = re.compile(r"(?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*[0-9]{3}")
CREATED_AT_RE = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})"
)
ROOT_KEYS = frozenset(
    (
        "id",
        "created_at",
        "prd_commit",
        "ux_commit",
        "architecture_commit",
        "accepted_adrs",
        "requirements",
    )
)

RUBY_PARSE_BASELINE_AS_JSON = (
    "yaml = STDIN.read; "
    "documents = YAML.parse_stream(yaml).children; "
    "if documents.length != 1; "
    "STDERR.write(\"Baseline YAML must contain exactly one document; "
    "found #{documents.length}\"); exit 2; end; "
    "root = documents.fetch(0).root; "
    "if root.is_a?(Psych::Nodes::Mapping); "
    "keys = root.children.each_slice(2).map { |key, _value| key.value }; "
    "if keys.uniq.length != keys.length; "
    "STDERR.write(\"Baseline root contains duplicate fields\"); exit 2; end; end; "
    "data = YAML.safe_load(yaml, permitted_classes: [Date, Time], "
    "permitted_symbols: [], aliases: false); "
    "normalize = lambda do |value| "
    "case value; when Time, Date; value.iso8601; "
    "when Array; value.map { |item| normalize.call(item) }; "
    "when Hash; value.to_h { |key, item| [key, normalize.call(item)] }; "
    "else value; end; end; "
    "STDOUT.write(JSON.generate(normalize.call(data)))"
)


class BaselineValidationError(ValueError):
    def __init__(self, message: str, *, code: str = "invalid_baseline") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Baseline:
    id: str
    created_at: str
    prd_commit: str
    ux_commit: str
    architecture_commit: str
    accepted_adrs: tuple[str, ...]
    requirements: tuple[str, ...]


def _parse_yaml(text: str) -> object:
    ruby = shutil.which("ruby")
    if ruby is None:
        raise BaselineValidationError("Ruby Psych is required for Baseline validation")
    try:
        completed = subprocess.run(
            [
                ruby,
                "-ryaml",
                "-rjson",
                "-rdate",
                "-rtime",
                "-e",
                RUBY_PARSE_BASELINE_AS_JSON,
            ],
            input=text,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        raise BaselineValidationError(f"Baseline YAML parser failed: {error}") from error
    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit status {completed.returncode}"
        raise BaselineValidationError(f"invalid Baseline YAML: {detail}")
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise BaselineValidationError(
            f"Baseline YAML parser returned invalid JSON: {error}"
        ) from error


def _string(document: dict[str, object], key: str, pattern: re.Pattern[str]) -> str:
    value = document[key]
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise BaselineValidationError(f"Baseline {key} has an invalid value")
    return value


def _unique_string_list(
    document: dict[str, object], key: str, pattern: re.Pattern[str], *, nonempty: bool
) -> tuple[str, ...]:
    value = document[key]
    if not isinstance(value, list) or (nonempty and not value):
        raise BaselineValidationError(f"Baseline {key} must be a string list")
    if any(
        not isinstance(item, str) or pattern.fullmatch(item) is None for item in value
    ):
        raise BaselineValidationError(f"Baseline {key} contains an invalid reference")
    items = tuple(value)
    if len(set(items)) != len(items):
        raise BaselineValidationError(f"Baseline {key} contains a duplicate reference")
    return items


def load_baseline_document(
    text: str,
    *,
    expected_id: str,
    known_requirements: frozenset[str],
) -> Baseline:
    raw = _parse_yaml(text)
    if not isinstance(raw, dict) or any(not isinstance(key, str) for key in raw):
        raise BaselineValidationError("Baseline root must be a mapping")
    document: dict[str, object] = raw
    keys = frozenset(document)
    if keys != ROOT_KEYS:
        missing = sorted(ROOT_KEYS - keys)
        unknown = sorted(keys - ROOT_KEYS)
        raise BaselineValidationError(
            f"Baseline root keys are invalid; missing={missing}; unknown={unknown}"
        )

    baseline_id = _string(document, "id", BASELINE_ID_RE)
    if baseline_id != expected_id:
        raise BaselineValidationError(
            f"Baseline id {baseline_id} does not match {expected_id}.yaml"
        )
    created_at = _string(document, "created_at", CREATED_AT_RE)
    try:
        parsed_date = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError as error:
        raise BaselineValidationError("Baseline created_at is not an ISO date-time") from error
    if parsed_date.tzinfo is None:
        raise BaselineValidationError("Baseline created_at must include a timezone")

    accepted_adrs = _unique_string_list(
        document, "accepted_adrs", ADR_ID_RE, nonempty=False
    )
    requirements = _unique_string_list(
        document, "requirements", REQUIREMENT_ID_RE, nonempty=True
    )
    for requirement_id in requirements:
        if requirement_id not in known_requirements:
            raise BaselineValidationError(
                f"Unknown Baseline Requirement: {requirement_id}",
                code="unknown_requirement",
            )

    return Baseline(
        id=baseline_id,
        created_at=created_at,
        prd_commit=_string(document, "prd_commit", COMMIT_RE),
        ux_commit=_string(document, "ux_commit", COMMIT_RE),
        architecture_commit=_string(document, "architecture_commit", COMMIT_RE),
        accepted_adrs=accepted_adrs,
        requirements=requirements,
    )


def load_baseline_ids(
    directory: Path, known_requirements: frozenset[str]
) -> frozenset[str]:
    if not directory.is_dir():
        raise BaselineValidationError(f"Baseline directory is missing: {directory}")
    baseline_ids: set[str] = set()
    for path in sorted(directory.glob("BL-*.yaml")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise BaselineValidationError(f"Cannot read Baseline {path}: {error}") from error
        baseline = load_baseline_document(
            text,
            expected_id=path.stem,
            known_requirements=known_requirements,
        )
        if baseline.id in baseline_ids:
            raise BaselineValidationError(f"Duplicate Baseline id: {baseline.id}")
        baseline_ids.add(baseline.id)
    return frozenset(baseline_ids)
