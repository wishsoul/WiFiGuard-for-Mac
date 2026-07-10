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


def load_registered_requirement_ids(path: Path) -> set[str]:
    ids = re.findall(
        r"(?m)^\s*-?\s*id:\s*((?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*\d{3})\s*$",
        path.read_text(encoding="utf-8"),
    )
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate requirement id")
    return set(ids)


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
        registry_ids = load_registered_requirement_ids(
            root / "docs/product/requirements.yaml"
        )
        prd_ids = set(
            REQUIREMENT_ID_RE.findall(
                (root / "docs/product/PRD.md").read_text(encoding="utf-8")
            )
        )
        if registry_ids != prd_ids:
            result.error(
                "registry_mismatch",
                "docs/product/requirements.yaml",
                "Registry IDs must equal PRD IDs",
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
            completed = subprocess.run(
                [ruby, "-ryaml", "-e", "YAML.parse_file(ARGV.fetch(0))", str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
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
