from __future__ import annotations

from dataclasses import asdict, dataclass
import fnmatch
from pathlib import PurePosixPath
import re

REQUIREMENT_ID_RE = re.compile(r"\b(?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*\d{3}\b")
BASELINE_ID_RE = re.compile(r"BL-v[0-9]+(?:\.[0-9]+)*")


@dataclass(frozen=True)
class ValidationMessage:
    code: str
    field: str
    message: str


class ValidationResult:
    def __init__(self) -> None:
        self.errors: list[ValidationMessage] = []
        self.warnings: list[ValidationMessage] = []

    @property
    def ok(self) -> bool:
        return not self.errors

    def error(self, code: str, field: str, message: str) -> None:
        self.errors.append(ValidationMessage(code, field, message))

    def warning(self, code: str, field: str, message: str) -> None:
        self.warnings.append(ValidationMessage(code, field, message))

    def to_dict(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "errors": [asdict(item) for item in self.errors],
            "warnings": [asdict(item) for item in self.warnings],
        }


def extract_markdown_section(body: str, heading: str) -> str | None:
    pattern = re.compile(
        rf"(?ms)^##\s+{re.escape(heading)}\s*$\n(.*?)(?=^##\s+|\Z)"
    )
    match = pattern.search(body.replace("\r\n", "\n"))
    return match.group(1).strip() if match else None


def parse_metadata_values(body: str, label: str) -> list[str]:
    values = re.findall(
        rf"(?mi)^\s*(?:[-*]\s*)?{re.escape(label)}\s*:\s*(.+?)\s*$", body
    )
    return [value.strip() for value in values if value.strip()]


def parse_requirement_ids(value: str) -> list[str]:
    return list(dict.fromkeys(REQUIREMENT_ID_RE.findall(value)))


def parse_strict_metadata_list(
    section: str, label: str, token_pattern: re.Pattern[str]
) -> list[str]:
    values = re.findall(
        rf"(?mi)^\s*(?:[-*]\s*)?{re.escape(label)}\s*:\s*([^\r\n]*)$",
        section,
    )
    if not values:
        return []
    if len(values) != 1:
        raise ValueError(f"{label} metadata must appear exactly once")
    items = [item.strip() for item in values[0].split(",")]
    if any(not item for item in items):
        raise ValueError(f"{label} metadata contains an empty entry")
    if any(token_pattern.fullmatch(item) is None for item in items):
        raise ValueError(f"{label} metadata contains an invalid token")
    if len(set(items)) != len(items):
        raise ValueError(f"{label} metadata contains a duplicate entry")
    return items


def normalize_repo_path(raw: str) -> str:
    normalized = raw.strip().replace("\\", "/").lstrip("/")
    path = PurePosixPath(normalized)
    if not normalized or ".." in path.parts:
        raise ValueError(f"unsafe repository path: {raw}")
    return str(path)


def path_matches(path: str, pattern: str) -> bool:
    candidate = normalize_repo_path(path)
    rule = normalize_repo_path(pattern)
    if rule.endswith("/**"):
        prefix = rule[:-3].rstrip("/")
        return candidate == prefix or candidate.startswith(prefix + "/")
    return fnmatch.fnmatchcase(candidate, rule)
