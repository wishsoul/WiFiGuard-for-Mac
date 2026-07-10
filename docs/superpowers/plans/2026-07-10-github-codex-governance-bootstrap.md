# WiFiGuard GitHub × Codex Governance Bootstrap Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the governance-only WiFiGuard repository foundation, verify it locally, and deliver it through a linked GitHub Bootstrap Issue and Draft PR without implementing product code.

**Architecture:** Keep policy in versioned Markdown/YAML/JSON contracts, put deterministic parsing and validation in Python standard-library modules, and let narrowly permissioned GitHub Actions perform explicit state transitions. Pure validators remain offline and fixture-testable; GitHub reads and mutations stay at CLI/workflow boundaries.

**Tech Stack:** Git/GitHub CLI 2.92+, Markdown, GitHub Issue Forms, GitHub Actions YAML, Python 3.11+ standard library, `unittest`, JSON Schema documents, Ruby 2.6+ standard-library Psych for YAML syntax parsing, Make.

## Global Constraints

- Repository: public `wishsoul/WiFiGuard-for-Mac`.
- Product owner and CODEOWNER: `@wishsoul`.
- Working branch: `codex/WG-0001-governance-bootstrap`; never push governance implementation directly to `main`.
- Preserve the behavior and wording of the three supplied source documents while moving them into canonical paths.
- Preserve existing `FR-*` IDs; do not assign IDs to currently unnumbered non-functional requirements.
- Do not create a concrete Product Baseline before the governance PR is merged to a stable `main` commit.
- Use Python standard library only; add no package manager dependency or lockfile.
- Do not create Swift, Xcode, Package.swift, Helper, Entitlement, scanner, network, cloud, telemetry, signing, or release-secret artifacts.
- Every validator must fail closed on malformed, missing, inaccessible, or unknown governance input.
- Workflows must declare minimum permissions and must not use `contents: write`, `pull_request_target`, self-hosted runners, or Release Environment secrets.
- Workflows may prepare an ADR artifact but must never commit an ADR directly to `main`.
- Stop at a Draft PR. Do not approve, mark ready, merge, configure Project/Ruleset/Required Checks/Environment, or publish a release.

## Locked File Map

| Area | Files | Responsibility |
| --- | --- | --- |
| Source of truth | `docs/product/**`, `docs/ux/**`, `docs/architecture/**` | Approved product, UX, architecture, dependency, and security contracts |
| Decisions | `docs/adr/**`, `docs/baselines/**` | ADR and immutable Product Baseline schemas/templates |
| Agent policy | `AGENTS.md`, `.github/codex/prompts/**` | Scope, escalation, review, repair, and release instructions |
| Request contracts | `.github/ISSUE_TEMPLATE/**`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/CODEOWNERS` | Human/agent intake and ownership |
| Pure governance | `scripts/governance/governance_core.py`, validator CLIs | Offline parsing, validation, comparison, and ADR rendering |
| Automation | `.github/workflows/**` | Explicit GitHub event handling and state transitions |
| Verification | `Tests/Governance/**`, `Makefile`, `docs/test-plans/governance-bootstrap.md` | Fixtures, unit tests, repository checks, operator commands |
| Manual setup | `docs/github-setup.md` | GitHub UI actions deliberately outside automation |

---

### Task 1: Create the Bootstrap Issue and publish the approved plan

**Files:**
- Existing: `docs/superpowers/specs/2026-07-10-github-codex-governance-bootstrap-design.md`
- Existing: `docs/superpowers/plans/2026-07-10-github-codex-governance-bootstrap.md`

**Interfaces:**
- Consumes: GitHub repository `wishsoul/WiFiGuard-for-Mac`, current branch `codex/WG-0001-governance-bootstrap`.
- Produces: GitHub Issue `#1` with stable marker `<!-- wifiguard-bootstrap-issue -->` and a remotely visible plan commit.

- [ ] **Step 1: Verify the bootstrap preconditions**

Run:

```bash
test "$(git branch --show-current)" = "codex/WG-0001-governance-bootstrap"
test "$(gh api user --jq .login)" = "wishsoul"
test "$(gh repo view wishsoul/WiFiGuard-for-Mac --json visibility --jq .visibility)" = "PUBLIC"
test "$(gh issue list --repo wishsoul/WiFiGuard-for-Mac --state all --json number --jq length)" = "0"
```

Expected: all four commands exit `0` without output.

- [ ] **Step 2: Push the design and plan commits to the governance branch**

Run:

```bash
git push -u origin codex/WG-0001-governance-bootstrap
```

Expected: GitHub reports a new remote branch; `main` remains at the GitHub-generated initial commit.

- [ ] **Step 3: Create the Bootstrap Issue with the exact governance exception**

Run:

```bash
gh issue create \
  --repo wishsoul/WiFiGuard-for-Mac \
  --title "[WG-0001] Bootstrap GitHub and Codex governance" \
  --body-file - <<'EOF'
<!-- wifiguard-bootstrap-issue -->
## Objective

Establish the governance-only repository foundation described by the approved WiFiGuard GitHub × Codex bootstrap design.

## Bootstrap exception

This issue establishes the Baseline schema, Requirement Registry, Issue Forms, and governance workflows. Those controls do not exist on `main` yet, so this single bootstrap issue cannot be validated by them retroactively. The exception expires when the bootstrap pull request is merged.

## Product baseline

- Baseline: Bootstrap exception; the first immutable baseline must reference a stable post-merge `main` commit.
- Requirements: Governance-only work; no WiFiGuard product Requirement ID is implemented or changed.
- ADRs: None.

## In scope

- Canonical product, UX, architecture, ADR, baseline, and test-plan directories.
- Agent policy, Issue Forms, PR template, CODEOWNERS, and Codex prompts.
- Deterministic governance scripts, fixtures, tests, and minimum-permission workflows.
- GitHub manual setup documentation.

## Out of scope

- Swift/Xcode product implementation and network capabilities.
- Product requirement changes or renumbering.
- GitHub Project, Ruleset, Required Checks, Environment, Secrets, Codex Cloud connection, PR approval, or merge.

## Acceptance criteria

- [ ] Existing source documents are moved without product-behavior edits.
- [ ] Every Prompt 0 governance artifact is present and reviewable.
- [ ] Governance scripts use only the Python standard library.
- [ ] Negative-path and positive-path governance tests pass.
- [ ] Workflows use minimum permissions and never write directly to `main`.
- [ ] A linked Draft PR reports verification evidence and manual setup work.

## Test requirements

- [ ] Python unit and fixture tests.
- [ ] Repository contract and workflow permission tests.
- [ ] Governance CLI smoke tests.
- [ ] GitHub Actions check inspection.

## Allowed paths

- AGENTS.md
- README.md
- Makefile
- docs/**
- scripts/governance/**
- Tests/Governance/**
- .github/**

## Forbidden paths

- Apps/**
- Packages/**
- Helpers/**
- Resources/**
- Package.swift
- WiFiGuard.xcodeproj/**

## Dependencies

Blocked by: None

## Risk

Medium

## Human gate

Architecture

## Completion evidence

- Full local verification transcript.
- Draft PR check summary.
- Manual GitHub setup checklist.
EOF
```

Expected: output URL ends in `/issues/1`.

- [ ] **Step 4: Post the approved implementation plan before implementation**

Run:

```bash
gh issue comment 1 \
  --repo wishsoul/WiFiGuard-for-Mac \
  --body "Implementation plan: https://github.com/wishsoul/WiFiGuard-for-Mac/blob/codex/WG-0001-governance-bootstrap/docs/superpowers/plans/2026-07-10-github-codex-governance-bootstrap.md\n\nExecution will remain governance-only and stop at a Draft PR."
```

Expected: output URL points to the first comment on Issue `#1`.

- [ ] **Step 5: Verify Issue ownership and scope evidence**

Run:

```bash
gh issue view 1 --repo wishsoul/WiFiGuard-for-Mac --json title,state,body,url
```

Expected: state is `OPEN`, title starts with `[WG-0001]`, and body contains `wifiguard-bootstrap-issue`.

---

### Task 2: Build the pure governance core with TDD

**Files:**
- Create: `scripts/__init__.py`
- Create: `scripts/governance/__init__.py`
- Create: `scripts/governance/governance_core.py`
- Create: `Tests/Governance/__init__.py`
- Create: `Tests/Governance/test_governance_core.py`

**Interfaces:**
- Consumes: Markdown bodies, comma-separated IDs, repository-relative POSIX paths.
- Produces: `ValidationMessage`, `ValidationResult`, `extract_markdown_section`, `parse_metadata_values`, `parse_requirement_ids`, `normalize_repo_path`, and `path_matches`.

- [ ] **Step 1: Write the failing core tests**

Create `Tests/Governance/test_governance_core.py` with these cases:

```python
import unittest

from scripts.governance.governance_core import (
    ValidationResult,
    extract_markdown_section,
    normalize_repo_path,
    parse_metadata_values,
    parse_requirement_ids,
    path_matches,
)


class GovernanceCoreTests(unittest.TestCase):
    def test_extracts_exact_markdown_section(self) -> None:
        body = "## Objective\nBuild it.\n\n## Risk\nMedium\n"
        self.assertEqual(extract_markdown_section(body, "Objective"), "Build it.")

    def test_metadata_values_support_bullets(self) -> None:
        body = "## Product baseline\n- Baseline: BL-v0.3\n- Requirements: FR-001, NFR-SEC-004\n"
        self.assertEqual(parse_metadata_values(body, "Baseline"), ["BL-v0.3"])

    def test_requirement_parser_preserves_order_and_deduplicates(self) -> None:
        value = "FR-001, FR-WIFI-001, NFR-SEC-004, FR-001"
        self.assertEqual(
            parse_requirement_ids(value),
            ["FR-001", "FR-WIFI-001", "NFR-SEC-004"],
        )

    def test_repo_path_rejects_parent_traversal(self) -> None:
        with self.assertRaises(ValueError):
            normalize_repo_path("docs/../AGENTS.md")

    def test_directory_glob_matches_descendants(self) -> None:
        self.assertTrue(path_matches("docs/product/PRD.md", "docs/**"))
        self.assertFalse(path_matches("Package.swift", "docs/**"))

    def test_validation_result_serializes_stably(self) -> None:
        result = ValidationResult()
        result.error("missing_field", "Objective", "Objective is required")
        self.assertFalse(result.ok)
        self.assertEqual(result.to_dict()["errors"][0]["code"], "missing_field")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test and verify the expected failure**

Run:

```bash
python3 -m unittest Tests.Governance.test_governance_core -v
```

Expected: import failure for `scripts.governance.governance_core`.

- [ ] **Step 3: Implement the minimal standard-library core**

Create package marker files and implement these exact signatures in `governance_core.py`:

```python
from __future__ import annotations

from dataclasses import asdict, dataclass
import fnmatch
from pathlib import PurePosixPath
import re

REQUIREMENT_ID_RE = re.compile(r"\b(?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*\d{3}\b")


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
```

- [ ] **Step 4: Run the core tests**

Run:

```bash
python3 -m unittest Tests.Governance.test_governance_core -v
```

Expected: six tests pass and output ends with `OK`.

- [ ] **Step 5: Commit the core**

```bash
git add scripts/__init__.py scripts/governance/__init__.py scripts/governance/governance_core.py Tests/Governance/__init__.py Tests/Governance/test_governance_core.py
git commit -m "test(governance): add deterministic validation core"
```

---

### Task 3: Establish canonical source documents, registries, and schemas

**Files:**
- Move: `PRD.md` → `docs/product/PRD.md`
- Move: `# WiFiGuard for Mac UX 设计方案.md` → `docs/ux/UX.md`
- Move: `# WiFiGuard for Mac 技术方案.md` → `docs/architecture/architecture.md`
- Create: `docs/product/requirements.yaml`
- Create: `docs/product/requirements.schema.json`
- Create: `docs/product/changelog.md`
- Create: `docs/architecture/dependency-rules.md`
- Create: `docs/architecture/security-boundaries.md`
- Create: `docs/adr/README.md`
- Create: `docs/adr/TEMPLATE.md`
- Create: `docs/adr/adr.schema.json`
- Create: `docs/baselines/README.md`
- Create: `docs/baselines/baseline.schema.json`
- Create: `scripts/governance/validate_repository.py`
- Create: `Tests/Governance/test_repository_contract.py`

**Interfaces:**
- Consumes: `ValidationResult`, repository root `Path`.
- Produces: `validate_repository(root: Path) -> ValidationResult`, `load_registered_requirement_ids(path: Path) -> set[str]`.

- [ ] **Step 1: Write failing repository-contract tests**

Test the canonical paths, absence of the three legacy paths, exact 40 existing FR IDs, JSON schema readability, no concrete baseline file, and required security statements:

```python
class RepositoryContractTests(unittest.TestCase):
    def test_canonical_source_documents_exist(self) -> None:
        for path in (
            "docs/product/PRD.md",
            "docs/ux/UX.md",
            "docs/architecture/architecture.md",
        ):
            self.assertTrue((ROOT / path).is_file(), path)

    def test_registry_contains_exact_existing_ids(self) -> None:
        expected = {
            "FR-001", "FR-002", "FR-003", "FR-010", "FR-011", "FR-012",
            "FR-020", "FR-021", "FR-022", "FR-023", "FR-024", "FR-030",
            "FR-031", "FR-032", "FR-033", "FR-034", "FR-035", "FR-036",
            "FR-040", "FR-041", "FR-042", "FR-050", "FR-051", "FR-052",
            "FR-053", "FR-060", "FR-061", "FR-062", "FR-063", "FR-064",
            "FR-070", "FR-071", "FR-072", "FR-073", "FR-080", "FR-081",
            "FR-082", "FR-090", "FR-091", "FR-092",
        }
        self.assertEqual(load_registered_requirement_ids(ROOT / "docs/product/requirements.yaml"), expected)

    def test_no_concrete_baseline_is_created(self) -> None:
        concrete = list((ROOT / "docs/baselines").glob("BL-*.yaml"))
        self.assertEqual(concrete, [])

    def test_repository_contract_passes(self) -> None:
        self.assertTrue(validate_repository(ROOT).ok)
```

- [ ] **Step 2: Run tests and verify missing-path failures**

Run:

```bash
python3 -m unittest Tests.Governance.test_repository_contract -v
```

Expected: import or missing-file failures for the repository validator and canonical paths.

- [ ] **Step 3: Move the three source documents without changing content**

Run:

```bash
prd_sha=$(shasum -a 256 PRD.md | awk '{print $1}')
ux_sha=$(shasum -a 256 '# WiFiGuard for Mac UX 设计方案.md' | awk '{print $1}')
architecture_sha=$(shasum -a 256 '# WiFiGuard for Mac 技术方案.md' | awk '{print $1}')
mkdir -p docs/product docs/ux docs/architecture docs/adr docs/baselines
git add PRD.md '# WiFiGuard for Mac UX 设计方案.md' '# WiFiGuard for Mac 技术方案.md'
git mv PRD.md docs/product/PRD.md
git mv '# WiFiGuard for Mac UX 设计方案.md' docs/ux/UX.md
git mv '# WiFiGuard for Mac 技术方案.md' docs/architecture/architecture.md
test "$prd_sha" = "$(shasum -a 256 docs/product/PRD.md | awk '{print $1}')"
test "$ux_sha" = "$(shasum -a 256 docs/ux/UX.md | awk '{print $1}')"
test "$architecture_sha" = "$(shasum -a 256 docs/architecture/architecture.md | awk '{print $1}')"
```

Expected: all three `test` commands exit `0`; record the three SHA-256 values in the Issue completion comment.

- [ ] **Step 4: Create the registry with the exact source IDs and titles**

Write `schema_version: 1` and 40 entries with `id`, `title`, `status: Active`, and `source: docs/product/PRD.md`. Use exactly these pairs:

```text
FR-001|首次启动介绍          FR-002|权限检查              FR-003|授权承诺
FR-010|WiFi 基础信息         FR-011|网络类型判断          FR-012|网络身份记录
FR-020|WiFi 安全协议检测     FR-021|本机共享服务检查      FR-022|防护状态检查
FR-023|Captive Portal 检查   FR-024|网络异常迹象          FR-030|扫描范围确认
FR-031|设备发现              FR-032|设备识别              FR-033|常见端口检测
FR-034|服务识别              FR-035|路由器检查            FR-036|陌生设备识别
FR-040|本机监听服务          FR-041|macOS 共享配置        FR-042|一键跳转修复
FR-050|服务标准化            FR-051|CVE 数据查询          FR-052|CVE 匹配
FR-053|CVE 结果置信度        FR-060|Finding 分类         FR-061|严重等级
FR-062|风险详情              FR-063|风险评分              FR-064|网络安全分数
FR-070|修复内容              FR-071|修复分类              FR-072|路由器品牌模板
FR-073|修复复测              FR-080|知识解释              FR-081|检测过程展示
FR-082|原始证据              FR-090|扫描历史              FR-091|差异对比
FR-092|报告导出
```

The registry must contain no newly invented NFR ID.

- [ ] **Step 5: Create exact schema and policy contracts**

Use JSON Schema draft 2020-12. Required fields:

```text
requirements.schema.json: schema_version, requirements[].id/title/status/source
baseline.schema.json: id, created_at, prd_commit, ux_commit, architecture_commit, accepted_adrs, requirements
adr.schema.json: id, status, decision_issue, decided_by, decided_at, decision, consequences, baseline_impact, security_impact
```

Set `additionalProperties: false` at the root and item levels. Requirement status enum is `Active`, `Deprecated`, `Superseded`; ADR status enum is `Proposed`, `Accepted`, `Deprecated`, `Superseded`. Baseline IDs match `^BL-v[0-9]+(?:\\.[0-9]+)*$`; commit fields match `^[0-9a-f]{40}$`.

Write `dependency-rules.md` with the mandatory dependency direction `App → Application → Policy Gateway → Collectors/Scanners → Evidence → Rule/Risk → Storage/Reporting`, and explicitly forbid collectors/scanners from bypassing Policy Gateway. Write `security-boundaries.md` with these exact prohibited capability groups: public-IP scanning; cross-subnet scanning; active scanning of other clients on public WiFi; password guessing; WPS attempts; WPA handshake capture/cracking; deauthentication; ARP spoofing; DNS spoofing; Evil Twin; exploit execution; default-credential testing; arbitrary Nmap arguments; arbitrary shell/rule code execution; unapproved Helper/daemon/Network Extension/raw socket/packet capture; unapproved external executable; unapproved telemetry/data upload/cloud analysis; storage of others' communication content; scanning outside the current authorized private network.

- [ ] **Step 6: Implement the repository validator**

Implement:

```python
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


def load_registered_requirement_ids(path: Path) -> set[str]:
    ids = re.findall(r"(?m)^\s*-?\s*id:\s*((?:FR|NFR)-(?:[A-Z][A-Z0-9]*-)*\d{3})\s*$", path.read_text())
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate requirement id")
    return set(ids)


def validate_repository(root: Path) -> ValidationResult:
    result = ValidationResult()
    for relative in REQUIRED_PATHS:
        if not (root / relative).is_file():
            result.error("missing_path", relative, f"Required file is missing: {relative}")
    for relative in (
        "docs/product/requirements.schema.json",
        "docs/baselines/baseline.schema.json",
        "docs/adr/adr.schema.json",
    ):
        path = root / relative
        try:
            json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as error:
            result.error("invalid_json", relative, str(error))

    for legacy in (
        "PRD.md",
        "# WiFiGuard for Mac UX 设计方案.md",
        "# WiFiGuard for Mac 技术方案.md",
    ):
        if (root / legacy).exists():
            result.error("legacy_path", legacy, f"Legacy source path still exists: {legacy}")

    try:
        registry_ids = load_registered_requirement_ids(root / "docs/product/requirements.yaml")
        prd_ids = set(REQUIREMENT_ID_RE.findall((root / "docs/product/PRD.md").read_text()))
        if registry_ids != prd_ids:
            result.error("registry_mismatch", "docs/product/requirements.yaml", "Registry IDs must equal PRD IDs")
    except (OSError, ValueError) as error:
        result.error("invalid_registry", "docs/product/requirements.yaml", str(error))

    for path in sorted((root / "docs/baselines").glob("BL-*.yaml")):
        result.error("premature_baseline", str(path.relative_to(root)), "Bootstrap PR cannot create a concrete Baseline")

    security_text = (root / "docs/architecture/security-boundaries.md").read_text() if (root / "docs/architecture/security-boundaries.md").is_file() else ""
    for phrase in ("public IP", "public WiFi", "password", "WPS", "deauthentication", "ARP spoofing", "DNS spoofing", "exploit", "arbitrary Nmap", "arbitrary shell", "data upload"):
        if phrase.casefold() not in security_text.casefold():
            result.error("missing_security_boundary", "docs/architecture/security-boundaries.md", phrase)

    ruby = shutil.which("ruby")
    if ruby is None:
        result.error("yaml_parser_missing", "ruby", "Ruby Psych is required for YAML syntax checks")
    else:
        for path in sorted((root / ".github").rglob("*.yml")):
            completed = subprocess.run(
                [ruby, "-ryaml", "-e", "YAML.parse_file(ARGV.fetch(0))", str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
            if completed.returncode != 0:
                result.error("invalid_yaml", str(path.relative_to(root)), completed.stderr.strip())
    return result
```

Import `json`, `re`, `shutil`, `subprocess`, and `Path` from the Python standard library. The CLI arguments are `--root` and `--format {text,json}`. Print `ValidationResult.to_dict()` in JSON mode, print one line per error in text mode, and exit `0` only when `result.ok` is true.

- [ ] **Step 7: Run repository tests and CLI**

Run:

```bash
python3 -m unittest Tests.Governance.test_repository_contract -v
python3 scripts/governance/validate_repository.py --root . --format json
```

Expected: tests end with `OK`; CLI returns JSON containing `"ok": true`.

- [ ] **Step 8: Commit canonical documents and schemas**

```bash
git add docs/product docs/ux docs/architecture docs/adr docs/baselines scripts/governance/validate_repository.py Tests/Governance/test_repository_contract.py
git commit -m "docs(governance): establish source-of-truth contracts"
```

---

### Task 4: Add Agent Policy, request templates, and ownership contracts

**Files:**
- Create: `AGENTS.md`
- Create: `.github/ISSUE_TEMPLATE/config.yml`
- Create: `.github/ISSUE_TEMPLATE/feature.yml`
- Create: `.github/ISSUE_TEMPLATE/engineering-task.yml`
- Create: `.github/ISSUE_TEMPLATE/bug.yml`
- Create: `.github/ISSUE_TEMPLATE/decision.yml`
- Create: `.github/ISSUE_TEMPLATE/change-request.yml`
- Create: `.github/ISSUE_TEMPLATE/security-review.yml`
- Create: `.github/PULL_REQUEST_TEMPLATE.md`
- Create: `.github/CODEOWNERS`
- Create: `Tests/Governance/test_template_contracts.py`
- Modify: `scripts/governance/validate_repository.py`

**Interfaces:**
- Consumes: repository files.
- Produces: `validate_template_contracts(root: Path) -> ValidationResult`; exact headings consumed by Issue/PR validators.

- [ ] **Step 1: Write failing template-contract tests**

Create tests that require all six forms, `blank_issues_enabled: false`, contact link to the repository Discussions/Issues area, all canonical headings, `@wishsoul` ownership, and mandatory Agent Policy phrases:

```python
FORM_FILES = {
    "feature.yml", "engineering-task.yml", "bug.yml",
    "decision.yml", "change-request.yml", "security-review.yml",
}

REQUIRED_DEVELOPMENT_IDS = {
    "objective", "baseline", "requirements", "context", "in_scope",
    "out_of_scope", "acceptance", "tests", "allowed_paths",
    "forbidden_paths", "dependencies", "risk", "human_gate",
    "completion_evidence",
}

REQUIRED_PR_HEADINGS = {
    "Linked issue", "Product baseline", "Requirement IDs", "Risk",
    "Human gate", "Scope", "Test evidence", "Limitations", "Decisions",
}
```

Assert `validate_template_contracts(ROOT).ok` and assert a temporary workflow/template missing one marker returns a stable `missing_marker` error.

- [ ] **Step 2: Run and verify failure**

Run:

```bash
python3 -m unittest Tests.Governance.test_template_contracts -v
```

Expected: missing-form and missing-policy failures.

- [ ] **Step 3: Write `AGENTS.md` with the exact policy sections**

Required headings:

```text
Source of truth priority
Required task protocol
Mandatory decision escalation
Security boundaries
Allowed behavior
Forbidden behavior
AI loop limits
Completion commands
Pull request rules
Codebase Knowledge Graph
```

Include all source-priority, decision, security, retry, test, PR, no-self-approval, and no-release rules from the approved design. Preserve the user-provided codebase-memory MCP instruction block and its graph-first discovery order.

- [ ] **Step 4: Create all Issue Forms with stable field IDs**

All development forms use the exact IDs in `REQUIRED_DEVELOPMENT_IDS`, required checkboxes for authorization and scope, risk options `Low/Medium/High/Critical`, and human-gate options `None/Product/UX/Security/Architecture/Release`.

Map form IDs to rendered Markdown labels exactly as follows so validators consume stable headings:

```text
objective→Objective                 baseline→Product baseline
requirements→Requirements          context→Context
in_scope→In scope                  out_of_scope→Out of scope
acceptance→Acceptance criteria      tests→Test requirements
allowed_paths→Allowed paths        forbidden_paths→Forbidden paths
dependencies→Dependencies          risk→Risk
human_gate→Human gate              completion_evidence→Completion evidence
```

The Decision form uses exact IDs:

```text
decision_question, why_now, blocked_work, option_a, option_b,
option_c, recommendation, owner_response
```

Its response help text accepts `DECISION: A`, `DECISION: B`, or `DECISION: C` and states that only `wishsoul` can approve. The Change Request form requires changed Requirement IDs and impacted Baseline; Security Review requires permission, data, scan-scope, dependency, and release-impact fields.

- [ ] **Step 5: Create PR template and CODEOWNERS**

The PR template starts with `Closes #` and has every heading in `REQUIRED_PR_HEADINGS`. Under `Product baseline` it contains `Baseline: `; under `Requirement IDs` it contains `Requirements: `; Risk and Human Gate each use the same `Label: value` form. CODEOWNERS contains:

```text
* @wishsoul
/docs/product/** @wishsoul
/docs/baselines/** @wishsoul
/docs/adr/** @wishsoul
/docs/ux/** @wishsoul
/docs/architecture/security-boundaries.md @wishsoul
/Packages/ScanPolicy/** @wishsoul
/Packages/SecurityFoundation/** @wishsoul
/Helpers/** @wishsoul
/.github/** @wishsoul
/AGENTS.md @wishsoul
/Package.swift @wishsoul
```

- [ ] **Step 6: Extend repository validation and run tests**

Implement `validate_template_contracts` as deterministic UTF-8 marker/field-ID checks, call it from `validate_repository`, then run:

```bash
python3 -m unittest Tests.Governance.test_template_contracts -v
python3 scripts/governance/validate_repository.py --root .
```

Expected: all tests pass; repository validator exits `0`.

- [ ] **Step 7: Commit policy and request contracts**

```bash
git add AGENTS.md .github/ISSUE_TEMPLATE .github/PULL_REQUEST_TEMPLATE.md .github/CODEOWNERS scripts/governance/validate_repository.py Tests/Governance/test_template_contracts.py
git commit -m "feat(governance): add agent and request contracts"
```

---

### Task 5: Add the five versioned Codex prompts

**Files:**
- Create: `.github/codex/prompts/issue-implementation.md`
- Create: `.github/codex/prompts/pull-request-review.md`
- Create: `.github/codex/prompts/ci-repair.md`
- Create: `.github/codex/prompts/spec-impact-review.md`
- Create: `.github/codex/prompts/release-review.md`
- Modify: `Tests/Governance/test_template_contracts.py`
- Modify: `scripts/governance/validate_repository.py`

**Interfaces:**
- Consumes: Issue URL, PR URL, CI logs, spec diff, or milestone identifier.
- Produces: bounded instructions with explicit stop/escalation outputs.

- [ ] **Step 1: Add failing prompt-contract tests**

Require each prompt to contain its input placeholder, allowed work, forbidden work, validation evidence, and stop condition. Exact unique markers:

```python
PROMPT_MARKERS = {
    "issue-implementation.md": ("<ISSUE-URL>", "Allowed Paths", "Decision Issue", "Draft PR"),
    "pull-request-review.md": ("P0", "P1", "Product Baseline", "public IP scanning"),
    "ci-repair.md": ("<PR-URL>", "third", "human:debug-required", "Do not delete"),
    "spec-impact-review.md": ("Requirement ID", "Needs Revalidation", "do not decide"),
    "release-review.md": ("<VERSION>", "Go / No-Go", "No-Go", "do not release"),
}
```

Run the test and expect missing-file failures.

- [ ] **Step 2: Create each prompt with exact protocol phases**

Each prompt must contain `Inputs`, `Preflight`, `Allowed actions`, `Forbidden actions`, `Validation`, `Escalation`, and `Output` headings. Copy product/security constraints from the approved design without weakening them. CI repair allows at most two automated repair attempts; release review cannot approve or publish.

- [ ] **Step 3: Run contract tests and repository validation**

```bash
python3 -m unittest Tests.Governance.test_template_contracts -v
python3 scripts/governance/validate_repository.py --root .
```

Expected: tests and validator pass.

- [ ] **Step 4: Commit prompts**

```bash
git add .github/codex/prompts scripts/governance/validate_repository.py Tests/Governance/test_template_contracts.py
git commit -m "docs(codex): add bounded development prompts"
```

---

### Task 6: Implement Definition of Ready validation with TDD

**Files:**
- Create: `scripts/governance/validate_issue.py`
- Create: `Tests/Governance/fixtures/valid-issue.md`
- Create: `Tests/Governance/fixtures/missing-baseline-issue.md`
- Create: `Tests/Governance/fixtures/requirements.yaml`
- Create: `Tests/Governance/fixtures/baselines/BL-v0.3.yaml`
- Create: `Tests/Governance/fixtures/dependency-states.json`
- Create: `Tests/Governance/test_validate_issue.py`

**Interfaces:**
- Consumes: Issue Markdown, known Baseline IDs, known Requirement IDs, dependency state map.
- Produces: `IssueValidationContext`; `validate_issue_body(body: str, context: IssueValidationContext) -> ValidationResult`; CLI JSON and exit `0/1`.

- [ ] **Step 1: Write failing positive and negative tests**

Cover: valid issue, missing heading, unknown Baseline, unknown Requirement ID, open dependency, invalid Risk, empty Allowed Paths, and acceptance criteria without a checkbox. Use context:

```python
context = IssueValidationContext(
    known_baselines=frozenset({"BL-v0.3"}),
    known_requirements=frozenset({"FR-001", "NFR-SEC-004"}),
    dependency_states={12: "CLOSED", 18: "CLOSED"},
)
```

Assert exact error codes `missing_field`, `unknown_baseline`, `unknown_requirement`, `open_dependency`, `invalid_risk`, `missing_allowed_paths`, and `missing_acceptance_checkbox`.

Fixture `requirements.yaml` contains active `FR-001` and `NFR-SEC-004`. Fixture Baseline `BL-v0.3.yaml` contains 40-character zero hashes, no ADRs, and both fixture Requirement IDs. `dependency-states.json` is exactly `{"12":"CLOSED","18":"CLOSED"}`; the fixture loader converts JSON keys to integers.

- [ ] **Step 2: Run and verify import failure**

```bash
python3 -m unittest Tests.Governance.test_validate_issue -v
```

Expected: import failure for `scripts.governance.validate_issue`.

- [ ] **Step 3: Implement the pure validator**

Implement:

```python
@dataclass(frozen=True)
class IssueValidationContext:
    known_baselines: frozenset[str]
    known_requirements: frozenset[str]
    dependency_states: Mapping[int, str]


REQUIRED_HEADINGS = (
    "Objective", "Product baseline", "Context", "In scope", "Out of scope",
    "Acceptance criteria", "Test requirements", "Allowed paths",
    "Forbidden paths", "Dependencies", "Risk", "Human gate",
    "Completion evidence",
)


def validate_issue_body(body: str, context: IssueValidationContext) -> ValidationResult:
    result = ValidationResult()
    sections = {name: extract_markdown_section(body, name) for name in REQUIRED_HEADINGS}
    for name, value in sections.items():
        if not value:
            result.error("missing_field", name, f"{name} is required")

    baselines = parse_metadata_values(body, "Baseline")
    if len(baselines) != 1:
        result.error("missing_baseline", "Product baseline", "Exactly one Baseline is required")
    elif baselines[0] not in context.known_baselines:
        result.error("unknown_baseline", "Product baseline", baselines[0])

    requirement_values = parse_metadata_values(body, "Requirements")
    requirement_ids = parse_requirement_ids(",".join(requirement_values))
    if not requirement_ids:
        result.error("missing_requirements", "Product baseline", "At least one Requirement ID is required")
    for requirement_id in requirement_ids:
        if requirement_id not in context.known_requirements:
            result.error("unknown_requirement", "Product baseline", requirement_id)

    acceptance = sections.get("Acceptance criteria") or ""
    if re.search(r"(?m)^\s*-\s*\[[ xX]\]\s+\S", acceptance) is None:
        result.error("missing_acceptance_checkbox", "Acceptance criteria", "At least one checkbox is required")

    allowed_paths = _list_items(sections.get("Allowed paths") or "")
    if not allowed_paths:
        result.error("missing_allowed_paths", "Allowed paths", "At least one allowed path is required")
    for path in allowed_paths + _list_items(sections.get("Forbidden paths") or ""):
        try:
            normalize_repo_path(path.strip("`"))
        except ValueError as error:
            result.error("invalid_path", "Paths", str(error))

    dependency_section = sections.get("Dependencies") or ""
    if dependency_section.strip() != "Blocked by: None":
        dependency_numbers = [int(value) for value in re.findall(r"#(\d+)", dependency_section)]
        if not dependency_numbers:
            result.error("missing_dependencies", "Dependencies", "Use Blocked by: None or Issue numbers")
        for number in dependency_numbers:
            state = context.dependency_states.get(number)
            if state is None:
                result.error("unknown_dependency", "Dependencies", f"Issue #{number} state is unknown")
            elif state != "CLOSED":
                result.error("open_dependency", "Dependencies", f"Issue #{number} is {state}")

    risk = (sections.get("Risk") or "").strip()
    if risk not in {"Low", "Medium", "High", "Critical"}:
        result.error("invalid_risk", "Risk", risk)
    human_gate = (sections.get("Human gate") or "").strip()
    if human_gate not in {"None", "Product", "UX", "Security", "Architecture", "Release"}:
        result.error("invalid_human_gate", "Human gate", human_gate)
    return result
```

Define `_list_items(section: str) -> list[str]` as lines matching `^\s*[-*]\s+(.+?)\s*$`. `None` dependencies are valid only when the section is exactly `Blocked by: None`.

- [ ] **Step 4: Add offline and live CLI modes**

Arguments:

```text
--body-file PATH
--repository OWNER/REPO --issue NUMBER
--baselines-dir PATH (default docs/baselines)
--requirements-file PATH (default docs/product/requirements.yaml)
--dependency-state-file PATH
--format text|json
```

Live mode invokes `gh issue view` read-only for issue body and dependency states. Exactly one of `--body-file` or the live pair is required. GitHub/JSON errors become `github_read_failed`, print a result, and exit `1`.

- [ ] **Step 5: Run tests and CLI smoke tests**

```bash
python3 -m unittest Tests.Governance.test_validate_issue -v
python3 scripts/governance/validate_issue.py \
  --body-file Tests/Governance/fixtures/valid-issue.md \
  --requirements-file Tests/Governance/fixtures/requirements.yaml \
  --baselines-dir Tests/Governance/fixtures/baselines \
  --dependency-state-file Tests/Governance/fixtures/dependency-states.json \
  --format json
```

Expected: tests pass and smoke output contains `"ok": true`.

- [ ] **Step 6: Commit Issue validation**

```bash
git add scripts/governance/validate_issue.py Tests/Governance/fixtures Tests/Governance/test_validate_issue.py
git commit -m "feat(governance): validate ready issues"
```

---

### Task 7: Implement PR scope and traceability validation with TDD

**Files:**
- Create: `scripts/governance/validate_pr.py`
- Create: `scripts/governance/validate_traceability.py`
- Create: `Tests/Governance/fixtures/valid-pr.md`
- Create: `Tests/Governance/test_validate_pr.py`
- Create: `Tests/Governance/test_validate_traceability.py`

**Interfaces:**
- Consumes: PR body, linked Issue body, changed paths, registry, baseline set.
- Produces: `validate_pr_contract(pr_body: str, issue_body: str, changed_paths: Sequence[str], known_baselines: frozenset[str], known_requirements: frozenset[str]) -> ValidationResult`; `validate_traceability(changed_paths: set[str], baseline_documents: Mapping[str, str], known_requirements: frozenset[str]) -> ValidationResult`.

- [ ] **Step 1: Write failing PR-scope tests**

Cover exact cases:

```text
valid allowed-path PR → ok
missing Closes #N → missing_issue_link
PR Baseline differs from Issue → baseline_mismatch
PR Requirement IDs differ from Issue → requirement_mismatch
changed path outside Allowed Paths → path_not_allowed
changed path matching Forbidden Paths → forbidden_path
unknown Requirement ID → unknown_requirement
```

Use `docs/**` as allowed and `.github/**` as forbidden to prove forbidden precedence.

- [ ] **Step 2: Write failing traceability tests**

Require:

```python
self.assertFalse(validate_traceability({"docs/product/PRD.md"}).ok)
self.assertTrue(validate_traceability({
    "docs/product/PRD.md",
    "docs/product/requirements.yaml",
    "docs/product/changelog.md",
}).ok)
```

A `docs/baselines/BL-*.yaml` addition without PRD, UX, Architecture commit fields is validated separately through baseline parsing and returns `invalid_baseline`.

- [ ] **Step 3: Run and verify failures**

```bash
python3 -m unittest Tests.Governance.test_validate_pr Tests.Governance.test_validate_traceability -v
```

Expected: imports fail for both new modules.

- [ ] **Step 4: Implement pure PR validation**

Implement exact signature:

```python
def validate_pr_contract(
    pr_body: str,
    issue_body: str,
    changed_paths: Sequence[str],
    known_baselines: frozenset[str],
    known_requirements: frozenset[str],
) -> ValidationResult:
    result = ValidationResult()
    if re.search(r"(?mi)^\s*(?:Closes|Fixes|Resolves)\s+#\d+\s*$", pr_body) is None:
        result.error("missing_issue_link", "Linked issue", "PR must close exactly one Issue")

    pr_baselines = parse_metadata_values(pr_body, "Baseline")
    issue_baselines = parse_metadata_values(issue_body, "Baseline")
    if len(pr_baselines) != 1 or pr_baselines != issue_baselines:
        result.error("baseline_mismatch", "Product baseline", "PR and Issue Baseline must match")
    elif pr_baselines[0] not in known_baselines:
        result.error("unknown_baseline", "Product baseline", pr_baselines[0])

    pr_requirements = parse_requirement_ids(",".join(parse_metadata_values(pr_body, "Requirements")))
    issue_requirements = parse_requirement_ids(",".join(parse_metadata_values(issue_body, "Requirements")))
    if pr_requirements != issue_requirements:
        result.error("requirement_mismatch", "Requirement IDs", "PR and Issue IDs must match in order")
    for requirement_id in pr_requirements:
        if requirement_id not in known_requirements:
            result.error("unknown_requirement", "Requirement IDs", requirement_id)

    allowed = _section_rules(issue_body, "Allowed paths")
    forbidden = _section_rules(issue_body, "Forbidden paths")
    for raw_path in changed_paths:
        path = normalize_repo_path(raw_path)
        if any(path_matches(path, rule) for rule in forbidden):
            result.error("forbidden_path", path, f"Forbidden path changed: {path}")
        elif not any(path_matches(path, rule) for rule in allowed):
            result.error("path_not_allowed", path, f"Path is outside Allowed Paths: {path}")
    return result
```

Define `_section_rules` by extracting a section, accepting only non-empty `- path` list items, stripping backticks, and normalizing each rule. Also parse Risk and Human Gate and require exact equality between PR and Issue. Normalize every path before matching. Reject on any forbidden match even when an allowed rule also matches.

- [ ] **Step 5: Implement traceability co-change rules**

Implement:

```python
def validate_traceability(
    changed_paths: set[str],
    baseline_documents: Mapping[str, str],
    known_requirements: frozenset[str],
) -> ValidationResult:
    result = ValidationResult()
    if "docs/product/PRD.md" in changed_paths:
        required = {"docs/product/requirements.yaml", "docs/product/changelog.md"}
        for missing in sorted(required - changed_paths):
            result.error("missing_traceability_change", missing, f"PRD changes require {missing}")
    if "docs/product/requirements.yaml" in changed_paths and "docs/product/changelog.md" not in changed_paths:
        result.error("missing_traceability_change", "docs/product/changelog.md", "Registry changes require changelog")
    if ({"docs/ux/UX.md", "docs/architecture/architecture.md"} & changed_paths) and "docs/product/changelog.md" not in changed_paths:
        result.error("missing_traceability_change", "docs/product/changelog.md", "UX or Architecture changes require changelog")
    for path in sorted(item for item in changed_paths if re.fullmatch(r"docs/baselines/BL-.+\.yaml", item)):
        text = baseline_documents.get(path, "")
        required_fields = ("id", "created_at", "prd_commit", "ux_commit", "architecture_commit", "accepted_adrs", "requirements")
        if any(re.search(rf"(?m)^{field}:", text) is None for field in required_fields):
            result.error("invalid_baseline", path, "Concrete Baseline is missing required fields")
        for requirement_id in parse_requirement_ids(text):
            if requirement_id not in known_requirements:
                result.error("unknown_requirement", path, requirement_id)
    return result
```

The CLI reads every changed concrete Baseline from `HEAD` into `baseline_documents`; a missing document is an `invalid_baseline` error.

- [ ] **Step 6: Add live PR CLI adapters**

`validate_pr.py` accepts `--repository`, `--pr`, and optional fixture files. Live mode uses read-only `gh pr view --json body,files,closingIssuesReferences` and `gh issue view`. `validate_traceability.py` accepts `--base` and `--head`, obtains paths with `git diff --name-only`, and never modifies Git/GitHub state.

- [ ] **Step 7: Run tests and negative smoke tests**

```bash
python3 -m unittest Tests.Governance.test_validate_pr Tests.Governance.test_validate_traceability -v
python3 scripts/governance/validate_traceability.py --base origin/main --head HEAD --format json
```

Expected final state after Task 12: unit tests pass and traceability JSON contains `"ok": true`; no permanent bootstrap bypass is encoded into validator behavior.

- [ ] **Step 8: Commit PR governance**

```bash
git add scripts/governance/validate_pr.py scripts/governance/validate_traceability.py Tests/Governance/fixtures/valid-pr.md Tests/Governance/test_validate_pr.py Tests/Governance/test_validate_traceability.py
git commit -m "feat(governance): enforce PR scope and traceability"
```

---

### Task 8: Implement specification impact detection with TDD

**Files:**
- Create: `scripts/governance/detect_spec_impact.py`
- Create: `Tests/Governance/test_detect_spec_impact.py`

**Interfaces:**
- Consumes: base/head PRD, Requirement Registry, UX, and Architecture text.
- Produces: `RequirementChange`, `SpecImpact`, `compare_requirement_blocks`, `detect_spec_impact`; stable JSON.

- [ ] **Step 1: Write failing impact tests**

Use compact PRD fixtures and assert:

```python
self.assertEqual(kinds, {
    "FR-001": "modified",
    "FR-002": "removed",
    "FR-003": "added",
})
self.assertTrue(detect_spec_impact({"docs/ux/UX.md": ("old", "new")}).requires_full_revalidation)
```

Also assert no changes produce an empty ID list and `requires_full_revalidation == False`.

- [ ] **Step 2: Run and verify import failure**

```bash
python3 -m unittest Tests.Governance.test_detect_spec_impact -v
```

Expected: import failure for the impact module.

- [ ] **Step 3: Implement block comparison and conservative fallback**

Implement:

```python
@dataclass(frozen=True)
class RequirementChange:
    requirement_id: str
    kind: Literal["added", "removed", "modified"]


@dataclass(frozen=True)
class SpecImpact:
    changes: tuple[RequirementChange, ...]
    requires_full_revalidation: bool


def compare_requirement_blocks(base_text: str, head_text: str) -> tuple[RequirementChange, ...]:
    base = _extract_requirement_blocks(base_text)
    head = _extract_requirement_blocks(head_text)
    changes: list[RequirementChange] = []
    for requirement_id in sorted(base.keys() | head.keys()):
        if requirement_id not in base:
            kind = "added"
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
        if path in {"docs/product/PRD.md", "docs/product/requirements.yaml"}:
            for change in compare_requirement_blocks(base_text, head_text):
                by_id[change.requirement_id] = change
        elif path.startswith(("docs/ux/", "docs/architecture/", "docs/adr/", "docs/baselines/")):
            explicit_ids = set(parse_requirement_ids(base_text + "\n" + head_text))
            if explicit_ids:
                for requirement_id in sorted(explicit_ids):
                    by_id[requirement_id] = RequirementChange(requirement_id, "modified")
            else:
                requires_full = True
    return SpecImpact(tuple(by_id[key] for key in sorted(by_id)), requires_full)
```

Implement `_extract_requirement_blocks` with two explicit regexes: Markdown headings `^### <ID>` through the next level-three heading, and registry entries `^  - id: <ID>` through the next registry item. Normalize each block by trimming trailing whitespace on every line and surrounding blank lines. Any changed UX/Architecture/ADR/Baseline text with no explicit Requirement ID sets full revalidation instead of silently returning no impact.

- [ ] **Step 4: Add file and Git-ref CLI modes**

Support `--base`, `--head`, `--base-file`, `--head-file`, and `--format json`. Git-ref mode uses `git show REF:PATH`; missing base files are treated as empty only when the file is newly added. Other Git failures exit `1` with `git_read_failed`.

- [ ] **Step 5: Run tests and commit**

```bash
python3 -m unittest Tests.Governance.test_detect_spec_impact -v
git add scripts/governance/detect_spec_impact.py Tests/Governance/test_detect_spec_impact.py
git commit -m "feat(governance): detect specification impact"
```

Expected: tests pass and commit succeeds.

---

### Task 9: Implement safe ADR candidate generation with TDD

**Files:**
- Create: `scripts/governance/create_adr.py`
- Create: `Tests/Governance/test_create_adr.py`

**Interfaces:**
- Consumes: Decision Issue JSON, Decision comment JSON, expected owner.
- Produces: `DecisionRecord`, `parse_decision`, `render_adr`, one non-overwriting ADR candidate file.

- [ ] **Step 1: Write failing ADR tests**

Cover owner mismatch, invalid response, accepted option, deterministic filename, complete metadata, and duplicate-file rejection:

```python
record = parse_decision(
    issue={"number": 17, "title": "Decision required: storage", "body": "## Option A\nSQLite"},
    comment={"body": "DECISION: A", "author": {"login": "wishsoul"}, "createdAt": "2026-07-10T10:00:00Z"},
    expected_owner="wishsoul",
)
self.assertEqual(record.option, "A")
self.assertIn("decision_issue: 17", render_adr(record))
```

- [ ] **Step 2: Run and verify import failure**

```bash
python3 -m unittest Tests.Governance.test_create_adr -v
```

Expected: import failure for `create_adr`.

- [ ] **Step 3: Implement strict owner and response parsing**

Implement `DecisionRecord` with issue number/title, option, owner, decided_at, context, decision, consequences, baseline impact, and security impact. Accept only full-match `DECISION: ([A-Z0-9_-]+)` and exact owner login. Missing Issue sections remain explicit `Not specified by Decision Issue`; they are not inferred.

- [ ] **Step 4: Implement non-overwriting CLI output**

Arguments:

```text
--issue-json PATH
--comment-json PATH
--expected-owner wishsoul
--output-dir PATH
```

Output filename is `ADR-DRAFT-ISSUE-<number>.md`. If it exists, return `duplicate_adr_candidate` and exit `1`. The CLI never invokes Git or GitHub.

- [ ] **Step 5: Run tests and commit**

```bash
python3 -m unittest Tests.Governance.test_create_adr -v
git add scripts/governance/create_adr.py Tests/Governance/test_create_adr.py
git commit -m "feat(governance): generate safe ADR candidates"
```

Expected: tests pass and commit succeeds.

---

### Task 10: Add intake, ready-validation, and PR-governance workflows

**Files:**
- Create: `.github/workflows/issue-intake.yml`
- Create: `.github/workflows/issue-ready-validation.yml`
- Create: `.github/workflows/pr-governance.yml`
- Create: `Tests/Governance/test_workflow_contracts.py`
- Modify: `scripts/governance/validate_repository.py`

**Interfaces:**
- Consumes: GitHub issue/pull_request events and pure validator JSON.
- Produces: idempotent comments/labels and required failing checks; no content commits.

- [ ] **Step 1: Write failing static workflow tests**

Use exact contract:

```python
EXPECTED = {
    "issue-intake.yml": {"issues: write", "contents: read", "wifiguard-issue-intake"},
    "issue-ready-validation.yml": {"issues: write", "contents: read", "codex:ready", "codex:queued", "codex:blocked"},
    "pr-governance.yml": {"pull-requests: write", "issues: read", "contents: read", "validate_pr.py", "validate_traceability.py"},
}
FORBIDDEN = {"contents: write", "pull_request_target", "self-hosted", "secrets."}
```

Assert every expected marker exists and every forbidden marker is absent.

- [ ] **Step 2: Run and verify missing-workflow failures**

```bash
python3 -m unittest Tests.Governance.test_workflow_contracts -v
```

Expected: three missing-file failures.

- [ ] **Step 3: Implement idempotent issue intake**

Trigger `issues: [opened]`; set `contents: read`, `issues: write`. Before commenting, query existing comments for `<!-- wifiguard-issue-intake -->`. Post exactly one comment stating that Project status, Risk, Baseline, Requirements, dependencies, and Definition of Ready require triage. Do not assign priority or make a product decision.

- [ ] **Step 4: Implement fail-closed ready validation**

Trigger `issues: [labeled]` with job condition for `codex:ready`. Checkout `actions/checkout@v5`, run `validate_issue.py` in live mode, and persist JSON to `$RUNNER_TEMP/issue-validation.json`. On success replace `codex:ready` with `codex:queued`; on failure remove `codex:ready`, add `codex:blocked`, and post/update one marker comment containing error codes. Set workflow command failure after the mutation so the check remains red.

- [ ] **Step 5: Implement PR governance**

Trigger `pull_request: [opened, edited, synchronize, ready_for_review]`; set `contents: read`, `issues: read`, `pull-requests: write`. Checkout with `fetch-depth: 0`, run both PR validators, and post/update one `<!-- wifiguard-pr-governance -->` summary. Do not approve or merge.

- [ ] **Step 6: Run workflow and repository tests**

```bash
python3 -m unittest Tests.Governance.test_workflow_contracts -v
python3 scripts/governance/validate_repository.py --root .
```

Expected: tests pass and validator exits `0`.

- [ ] **Step 7: Commit the first workflow group**

```bash
git add .github/workflows/issue-intake.yml .github/workflows/issue-ready-validation.yml .github/workflows/pr-governance.yml Tests/Governance/test_workflow_contracts.py scripts/governance/validate_repository.py
git commit -m "ci(governance): validate issue and PR readiness"
```

---

### Task 11: Add spec-impact, decision, digest, and governance CI workflows

**Files:**
- Create: `.github/workflows/spec-impact.yml`
- Create: `.github/workflows/decision-gate.yml`
- Create: `.github/workflows/decision-digest.yml`
- Create: `.github/workflows/ci.yml`
- Modify: `Tests/Governance/test_workflow_contracts.py`
- Modify: `scripts/governance/validate_repository.py`

**Interfaces:**
- Consumes: PR spec diffs, Decision events/comments, scheduled/manual digest events, repository code.
- Produces: revalidation labels/report, ADR artifact, one digest Issue, CI result.

- [ ] **Step 1: Extend failing workflow contracts**

Add exact expectations:

```python
EXPECTED.update({
    "spec-impact.yml": {"detect_spec_impact.py", "spec:revalidation-required", "requires_full_revalidation"},
    "decision-gate.yml": {"decision:required", "DECISION:", "wishsoul", "create_adr.py", "actions/upload-artifact@v4"},
    "decision-digest.yml": {"schedule:", "workflow_dispatch:", "wifiguard-ai-development-inbox"},
    "ci.yml": {"python3 -m unittest", "validate_repository.py", "cancel-in-progress: true"},
})
```

Run and expect four missing-file failures.

- [ ] **Step 2: Implement conservative spec impact**

Trigger only for PR changes under `docs/product/**`, `docs/ux/**`, `docs/architecture/**`, `docs/adr/**`, or `docs/baselines/**`. For same-repository branches, query open Issues/PRs that reference each changed Requirement ID and add `spec:revalidation-required`; for external forks, generate the impact report without write operations. Full revalidation creates a marker comment requesting product-owner triage instead of guessing impacted IDs.

- [ ] **Step 3: Implement Decision notification and approval**

On `decision:required`, read `vars.PRODUCT_OWNER_LOGIN`, fail closed unless it equals `wishsoul`, then assign and mention that owner once. On comment, require exact author `vars.PRODUCT_OWNER_LOGIN` and prefix `DECISION:`. Generate the ADR candidate into `$RUNNER_TEMP/adr`, upload with `actions/upload-artifact@v4`, switch labels to `decision:approved`, and comment that an independent ADR PR is required. Permissions: `contents: read`, `issues: write`, `pull-requests: read`; no content write.

- [ ] **Step 4: Implement the idempotent daily digest**

Trigger at `0 1 * * *` UTC and `workflow_dispatch`. Search all Issues for marker `<!-- wifiguard-ai-development-inbox -->`; create one only if none exists, otherwise edit the existing Issue. Count exact labels: `decision:required`, `human:review-required`, `human:debug-required`, `spec:revalidation-required`, `codex:ready`, `release:approval-required`.

- [ ] **Step 5: Implement governance-only CI**

Trigger on pull requests and pushes to `main`; concurrency group `ci-${{ github.ref }}` with cancellation. Run on `ubuntu-latest`, checkout v5, compile Python, execute all Governance tests, run repository validation, and run `git diff --check`. Name the job `governance-tests`. Do not claim Swift build/test status.

- [ ] **Step 6: Run workflow tests and commit**

```bash
python3 -m unittest Tests.Governance.test_workflow_contracts -v
python3 scripts/governance/validate_repository.py --root .
git add .github/workflows/spec-impact.yml .github/workflows/decision-gate.yml .github/workflows/decision-digest.yml .github/workflows/ci.yml Tests/Governance/test_workflow_contracts.py scripts/governance/validate_repository.py
git commit -m "ci(governance): add decision and spec gates"
```

Expected: tests pass, validator passes, and commit succeeds.

---

### Task 12: Add operator documentation, Make targets, and full verification

**Files:**
- Modify: `README.md`
- Create: `Makefile`
- Create: `docs/test-plans/governance-bootstrap.md`
- Create: `docs/github-setup.md`
- Create: `Tests/Governance/test_security_boundaries.py`
- Modify: `scripts/governance/validate_repository.py`

**Interfaces:**
- Consumes: all governance files and local tools.
- Produces: `make format-check`, `make lint`, `make test`, `make test-security-boundaries`, `make build-ci`; manual GitHub configuration checklist.

- [ ] **Step 1: Write failing security-boundary tests**

Require every workflow to exclude forbidden permissions/events/runners and require both `AGENTS.md` and `security-boundaries.md` to contain explicit prohibitions for public IP scanning, public-WiFi client scanning, password/WPS attempts, deauthentication, spoofing, exploit execution, arbitrary Nmap, arbitrary shell, and data upload.

- [ ] **Step 2: Run and inspect failures**

```bash
python3 -m unittest Tests.Governance.test_security_boundaries -v
```

Expected: failures identify any missing phrase or unsafe workflow marker; fix the policy file responsible, never weaken the assertion.

- [ ] **Step 3: Create phase-aware Make targets**

Use exact targets:

```make
.PHONY: format-check lint test test-security-boundaries build-ci governance-check

format-check:
	git diff --check

lint:
	python3 -m compileall -q scripts/governance Tests/Governance
	python3 scripts/governance/validate_repository.py --root .

test:
	python3 -m unittest discover -s Tests/Governance -p 'test_*.py' -v

test-security-boundaries:
	python3 -m unittest Tests.Governance.test_security_boundaries -v

governance-check: format-check lint test test-security-boundaries

build-ci: governance-check
	@echo "Governance-only phase verified; no Swift/Xcode target exists."
```

- [ ] **Step 4: Write exact operator documentation**

`README.md` states governance-bootstrap status, links canonical PRD/UX/Architecture, gives local verification commands, and says no app exists yet. `governance-bootstrap.md` maps every acceptance criterion to test files/commands.

`docs/github-setup.md` contains unchecked manual steps for:

```text
Project fields and status options
labels used by workflows
repository variable PRODUCT_OWNER_LOGIN=wishsoul
main Ruleset and squash-only merge policy
Required Checks after the first PR exposes check names
CODEOWNER approval
Release Environment required reviewer and secrets boundary
Codex Cloud repository connection
Codex automatic code review
self-hosted Mac runner trust restrictions
first post-merge Product Baseline creation
```

For every item, include GitHub navigation path, exact expected value, verification method, and rollback/disable instruction.

- [ ] **Step 5: Run the full local gate**

```bash
make format-check
make lint
make test
make test-security-boundaries
make build-ci
```

Expected: every command exits `0`; unit output ends with `OK`; build output explicitly says the phase has no Swift/Xcode target.

- [ ] **Step 6: Run secret and product-scope scans**

```bash
git grep -nE '(gho_|github_pat_|AKIA|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY)' -- . ':!docs/superpowers/plans/*'
test -z "$(git ls-files 'Package.swift' '*.xcodeproj/**' 'Apps/**' 'Packages/**' 'Helpers/**')"
```

Expected: the secret scan prints nothing and returns `1` because there are no matches; the product-scope test exits `0`. Record the secret scan's no-match result without changing it to a false failure.

- [ ] **Step 7: Commit documentation and integration gate**

```bash
git add README.md Makefile docs/test-plans/governance-bootstrap.md docs/github-setup.md Tests/Governance/test_security_boundaries.py scripts/governance/validate_repository.py
git commit -m "docs(governance): add setup and verification guide"
```

---

### Task 13: Review, push, and create the Draft PR

**Files:**
- Review: all paths changed from `origin/main...HEAD`
- No new implementation file is introduced in this task.

**Interfaces:**
- Consumes: clean branch, Bootstrap Issue `#1`, complete verification evidence.
- Produces: remote branch, Draft PR linked with `Closes #1`, check summary, handoff report.

- [ ] **Step 1: Re-run the complete verification gate from a clean status**

```bash
git status --short
make governance-check
git diff --check origin/main...HEAD
python3 scripts/governance/validate_traceability.py --base origin/main --head HEAD --format json
```

Expected: `git status --short` prints nothing and every gate exits `0`; the Bootstrap Issue/PR metadata exception does not weaken repository traceability validation.

- [ ] **Step 2: Perform a scope and security review**

Run:

```bash
git diff --stat origin/main...HEAD
git diff --name-status origin/main...HEAD
git log --oneline origin/main..HEAD
```

Expected: changes are limited to `AGENTS.md`, `README.md`, `Makefile`, `docs/**`, `scripts/governance/**`, `Tests/Governance/**`, and `.github/**`; no product code or secret file appears.

- [ ] **Step 3: Push all commits**

```bash
git push origin codex/WG-0001-governance-bootstrap
```

Expected: remote branch advances; `origin/main` remains unchanged.

- [ ] **Step 4: Create the Draft PR with exact traceability language**

Run:

```bash
gh pr create \
  --repo wishsoul/WiFiGuard-for-Mac \
  --base main \
  --head codex/WG-0001-governance-bootstrap \
  --draft \
  --title "[WG-0001] Bootstrap GitHub and Codex governance" \
  --body-file - <<'EOF'
Closes #1

## Product baseline

Bootstrap exception: this PR establishes the Baseline schema. The first immutable Product Baseline must be created after merge from a stable `main` commit.

## Requirement IDs

Governance-only change. Existing `FR-*` IDs are registered without changing product behavior; no product Requirement is implemented.

## Risk

Medium

## Human gate

Architecture

## Scope

- Canonical source-of-truth document structure.
- Governance schemas, Agent Policy, Issue/PR contracts, Codex prompts.
- Deterministic validators, fixtures, tests, and minimum-permission workflows.
- Manual GitHub setup and verification documentation.

## Test evidence

- `make format-check`
- `make lint`
- `make test`
- `make test-security-boundaries`
- `make build-ci`

## Limitations

- No Swift/Xcode application exists in this PR.
- Project, Ruleset, Required Checks, Environment, labels, and Codex Cloud connection remain manual setup items.
- The bootstrap exception expires when this PR is merged.

## Decisions

No unresolved product or security decision. Product owner approved the public repository, bootstrap approach, content boundary, automation failure policy, validation strategy, and stop boundary.
EOF
```

Expected: output URL ends in `/pull/1`; PR is Draft.

- [ ] **Step 5: Inspect checks without merging**

```bash
gh pr view 1 --repo wishsoul/WiFiGuard-for-Mac --json isDraft,state,mergeStateStatus,url
gh pr checks 1 --repo wishsoul/WiFiGuard-for-Mac
```

Expected: `isDraft` is `true`, state is `OPEN`. Record every check result; if a workflow cannot run because labels/settings are intentionally manual, report that limitation rather than weakening the workflow.

- [ ] **Step 6: Post completion evidence to Issue `#1`**

Comment with the Draft PR URL, exact test totals, check status, changed-file summary, and a link to `docs/github-setup.md`. Do not close Issue `#1`; `Closes #1` acts only after an authorized merge.

- [ ] **Step 7: Stop at the approved boundary**

Verify:

```bash
test "$(gh pr view 1 --repo wishsoul/WiFiGuard-for-Mac --json isDraft --jq .isDraft)" = "true"
test "$(git rev-parse origin/main)" = "$(gh api repos/wishsoul/WiFiGuard-for-Mac/git/ref/heads/main --jq .object.sha)"
```

Expected: both commands exit `0`. Do not approve, mark ready, merge, or modify protected GitHub settings.

---

## Final Verification Matrix

| Requirement | Evidence |
| --- | --- |
| Source docs canonical and behavior-preserved | SHA-256 move evidence; repository-contract tests |
| Requirement IDs registered without renumbering | exact 40-ID test |
| No fake Baseline | no-`BL-*.yaml` test; baseline schema test |
| Templates and Agent Policy complete | template-contract tests |
| Deterministic governance scripts | unit tests and offline CLI smoke tests |
| Fail-closed negative paths | Issue/PR/spec/ADR negative fixtures |
| Minimum workflow permissions | workflow-contract and security-boundary tests |
| No product implementation | tracked-path scope assertion |
| Human GitHub configuration separated | `docs/github-setup.md` checklist |
| GitHub delivery without merge | Issue `#1`, Draft PR `#1`, unchanged `main` verification |
