from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

if __package__:
    from .governance_core import REQUIREMENT_ID_RE, ValidationResult
else:
    from governance_core import REQUIREMENT_ID_RE, ValidationResult


REQUIRED_PATHS = (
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

SECURITY_BOUNDARY_PHRASES = (
    "public IP",
    "public WiFi",
    "password",
    "WPS",
    "deauthentication",
    "ARP spoofing",
    "DNS spoofing",
    "exploit",
    "arbitrary Nmap",
    "arbitrary shell",
    "data upload",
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

PRD_REQUIREMENT_HEADING_RE = re.compile(
    r"(?m)^###\s+"
    r"((?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*\d{3})"
    r"\s+([^\r\n]+)$"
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


def validate_repository(root: Path) -> ValidationResult:
    result = ValidationResult()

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

    try:
        registry_requirements = _load_registered_requirements(
            root / "docs/product/requirements.yaml"
        )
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

    for path in sorted((root / "docs/baselines").glob("BL-*.yaml")):
        result.error(
            "premature_baseline",
            str(path.relative_to(root)),
            "Bootstrap PR cannot create a concrete Baseline",
        )

    security_path = root / "docs/architecture/security-boundaries.md"
    security_text = (
        security_path.read_text(encoding="utf-8") if security_path.is_file() else ""
    )
    for phrase in SECURITY_BOUNDARY_PHRASES:
        if phrase.casefold() not in security_text.casefold():
            result.error(
                "missing_security_boundary",
                "docs/architecture/security-boundaries.md",
                phrase,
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
