from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.governance.validate_repository import (
    load_registered_requirement_ids,
    validate_repository,
)


ROOT = Path(__file__).resolve().parents[2]

EXPECTED_REQUIREMENTS = {
    "FR-001": "首次启动介绍",
    "FR-002": "权限检查",
    "FR-003": "授权承诺",
    "FR-010": "WiFi 基础信息",
    "FR-011": "网络类型判断",
    "FR-012": "网络身份记录",
    "FR-020": "WiFi 安全协议检测",
    "FR-021": "本机共享服务检查",
    "FR-022": "防护状态检查",
    "FR-023": "Captive Portal 检查",
    "FR-024": "网络异常迹象",
    "FR-030": "扫描范围确认",
    "FR-031": "设备发现",
    "FR-032": "设备识别",
    "FR-033": "常见端口检测",
    "FR-034": "服务识别",
    "FR-035": "路由器检查",
    "FR-036": "陌生设备识别",
    "FR-040": "本机监听服务",
    "FR-041": "macOS 共享配置",
    "FR-042": "一键跳转修复",
    "FR-050": "服务标准化",
    "FR-051": "CVE 数据查询",
    "FR-052": "CVE 匹配",
    "FR-053": "CVE 结果置信度",
    "FR-060": "Finding 分类",
    "FR-061": "严重等级",
    "FR-062": "风险详情",
    "FR-063": "风险评分",
    "FR-064": "网络安全分数",
    "FR-070": "修复内容",
    "FR-071": "修复分类",
    "FR-072": "路由器品牌模板",
    "FR-073": "修复复测",
    "FR-080": "知识解释",
    "FR-081": "检测过程展示",
    "FR-082": "原始证据",
    "FR-090": "扫描历史",
    "FR-091": "差异对比",
    "FR-092": "报告导出",
}


def _valid_future_baseline() -> str:
    requirements = "\n".join(f"  - {item}" for item in sorted(EXPECTED_REQUIREMENTS))
    return (
        "id: BL-v1\n"
        'created_at: "2026-07-10T00:00:00Z"\n'
        f"prd_commit: {'a' * 40}\n"
        f"ux_commit: {'b' * 40}\n"
        f"architecture_commit: {'c' * 40}\n"
        "accepted_adrs: []\n"
        "requirements:\n"
        f"{requirements}\n"
    )

CANONICAL_DOCUMENT_HASHES = {
    "docs/product/PRD.md": "4c70bfc09768c524a2f6f0a2782a19b1f2b06550a1944cce1b7ac2f0483c160b",
    "docs/ux/UX.md": "99814735ac5654991f3f6e40e401d7221cef40a086c717115dc942e427aaedd3",
    "docs/architecture/architecture.md": "4c18d23a105868a67f2151afd38ce09df3a7ecb1103343347b65be41179bf0e0",
}

PROHIBITED_CAPABILITY_GROUPS = (
    "public-IP scanning",
    "cross-subnet scanning",
    "active scanning of other clients on public WiFi",
    "password guessing",
    "WPS attempts",
    "WPA handshake capture/cracking",
    "deauthentication",
    "ARP spoofing",
    "DNS spoofing",
    "Evil Twin",
    "exploit execution",
    "default-credential testing",
    "arbitrary Nmap arguments",
    "arbitrary shell/rule code execution",
    "unapproved Helper/daemon/Network Extension/raw socket/packet capture",
    "unapproved external executable",
    "unapproved telemetry/data upload/cloud analysis",
    "storage of others' communication content",
    "scanning outside the current authorized private network",
)


class RepositoryContractTests(unittest.TestCase):
    def _copy_contract_root(self, directory: str) -> Path:
        root = Path(directory)
        shutil.copytree(ROOT / "docs", root / "docs")
        return root

    def _copy_repository_root(self, directory: str) -> Path:
        root = Path(directory)
        shutil.copytree(
            ROOT,
            root,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__", "*.pyc"),
        )
        return root

    def test_canonical_source_documents_exist(self) -> None:
        for path in CANONICAL_DOCUMENT_HASHES:
            self.assertTrue((ROOT / path).is_file(), path)

    def test_canonical_source_documents_preserve_original_bytes(self) -> None:
        for relative, expected in CANONICAL_DOCUMENT_HASHES.items():
            actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, relative)

    def test_legacy_source_document_paths_are_absent(self) -> None:
        for path in (
            "PRD.md",
            "# WiFiGuard for Mac UX 设计方案.md",
            "# WiFiGuard for Mac 技术方案.md",
        ):
            self.assertFalse((ROOT / path).exists(), path)

    def test_registry_contains_exact_existing_ids(self) -> None:
        actual = load_registered_requirement_ids(
            ROOT / "docs/product/requirements.yaml"
        )
        self.assertEqual(actual, set(EXPECTED_REQUIREMENTS))

    def test_registry_contains_exact_titles_and_metadata(self) -> None:
        registry = (ROOT / "docs/product/requirements.yaml").read_text()
        entries = re.findall(
            r"(?m)^  - id: (FR-[0-9]{3})\n"
            r"    title: ([^\n]+)\n"
            r"    status: ([^\n]+)\n"
            r"    source: ([^\n]+)$",
            registry,
        )
        self.assertEqual(len(entries), 40)
        self.assertEqual({item[0]: item[1] for item in entries}, EXPECTED_REQUIREMENTS)
        self.assertTrue(all(item[2] == "Active" for item in entries))
        self.assertTrue(
            all(item[3] == "docs/product/PRD.md" for item in entries)
        )
        self.assertNotRegex(registry, r"(?m)^\s*-\s*id:\s*NFR-")

    def test_duplicate_registry_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "requirements.yaml"
            path.write_text(
                "schema_version: 1\n"
                "requirements:\n"
                "  - id: FR-001\n"
                "    title: First\n"
                "    status: Active\n"
                "    source: docs/product/PRD.md\n"
                "  - id: FR-001\n"
                "    title: Duplicate\n"
                "    status: Active\n"
                "    source: docs/product/PRD.md\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate requirement id"):
                load_registered_requirement_ids(path)

    def test_repository_validator_rejects_invalid_registry_contracts(self) -> None:
        canonical = (ROOT / "docs/product/requirements.yaml").read_text()
        invalid_registries = {
            "malformed YAML": "schema_version: 1\nrequirements: [\n",
            "unknown top-level key": canonical + "unknown: true\n",
            "unknown requirement item key": canonical.replace(
                "    source: docs/product/PRD.md\n",
                "    unknown: true\n    source: docs/product/PRD.md\n",
                1,
            ),
            "wrong schema version": canonical.replace(
                "schema_version: 1", "schema_version: 2", 1
            ),
            "missing title": canonical.replace("    title: 首次启动介绍\n", "", 1),
            "empty title": canonical.replace(
                "    title: 首次启动介绍", '    title: ""', 1
            ),
            "invalid status": canonical.replace(
                "    status: Active", "    status: Pending", 1
            ),
            "wrong source": canonical.replace(
                "    source: docs/product/PRD.md",
                "    source: docs/product/other.md",
                1,
            ),
            "missing source": canonical.replace(
                "    source: docs/product/PRD.md\n", "", 1
            ),
        }

        for name, registry in invalid_registries.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                root = self._copy_contract_root(directory)
                (root / "docs/product/requirements.yaml").write_text(registry)

                result = validate_repository(root)

                self.assertFalse(result.ok, name)
                self.assertIn(
                    "invalid_registry",
                    {error.code for error in result.errors},
                    result.to_dict(),
                )

    def test_repository_validator_reports_missing_yaml_parser(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = self._copy_contract_root(directory)
            with patch(
                "scripts.governance.validate_repository.shutil.which",
                return_value=None,
            ):
                result = validate_repository(root)

        self.assertFalse(result.ok)
        self.assertIn(
            "invalid_registry", {error.code for error in result.errors}
        )
        self.assertIn(
            "yaml_parser_missing", {error.code for error in result.errors}
        )

    def test_repository_validator_rejects_wrong_nonempty_title(self) -> None:
        canonical = (ROOT / "docs/product/requirements.yaml").read_text()
        wrong_title = canonical.replace(
            "    title: 首次启动介绍", "    title: 错误标题", 1
        )
        with tempfile.TemporaryDirectory() as directory:
            root = self._copy_contract_root(directory)
            (root / "docs/product/requirements.yaml").write_text(wrong_title)

            result = validate_repository(root)

        mismatches = [
            error for error in result.errors if error.code == "registry_mismatch"
        ]
        self.assertFalse(result.ok)
        self.assertEqual(len(mismatches), 1, result.to_dict())
        expected = {
            "extra": [],
            "missing": [],
            "title_mismatches": [
                {
                    "id": "FR-001",
                    "prd_title": "首次启动介绍",
                    "registry_title": "错误标题",
                }
            ],
        }
        self.assertEqual(
            mismatches[0].message,
            "Registry requirements differ from PRD headings: "
            + json.dumps(expected, ensure_ascii=False, sort_keys=True),
        )

    def test_repository_validator_rejects_additional_yaml_document(self) -> None:
        canonical = (ROOT / "docs/product/requirements.yaml").read_text()
        with tempfile.TemporaryDirectory() as directory:
            root = self._copy_contract_root(directory)
            (root / "docs/product/requirements.yaml").write_text(
                canonical + "---\nunknown: true\n"
            )

            result = validate_repository(root)

        self.assertFalse(result.ok)
        invalid = [
            error for error in result.errors if error.code == "invalid_registry"
        ]
        self.assertEqual(len(invalid), 1, result.to_dict())
        self.assertEqual(
            invalid[0].message,
            "invalid requirements YAML: requirements YAML must contain exactly "
            "one document; found 2",
        )

    def test_repository_validator_rejects_empty_yaml_stream(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = self._copy_contract_root(directory)
            (root / "docs/product/requirements.yaml").write_text("")

            result = validate_repository(root)

        invalid = [
            error for error in result.errors if error.code == "invalid_registry"
        ]
        self.assertFalse(result.ok)
        self.assertEqual(len(invalid), 1, result.to_dict())
        self.assertEqual(
            invalid[0].message,
            "invalid requirements YAML: requirements YAML must contain exactly "
            "one document; found 0",
        )

    def test_json_schemas_are_readable(self) -> None:
        for relative in (
            "docs/product/requirements.schema.json",
            "docs/baselines/baseline.schema.json",
            "docs/adr/adr.schema.json",
        ):
            with self.subTest(path=relative):
                self.assertIsInstance(
                    json.loads((ROOT / relative).read_text(encoding="utf-8")),
                    dict,
                )

    def test_requirement_schema_contract(self) -> None:
        schema = json.loads(
            (ROOT / "docs/product/requirements.schema.json").read_text()
        )
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(
            set(schema["required"]), {"schema_version", "requirements"}
        )
        item = schema["properties"]["requirements"]["items"]
        self.assertFalse(item["additionalProperties"])
        self.assertEqual(
            set(item["required"]), {"id", "title", "status", "source"}
        )
        self.assertEqual(
            item["properties"]["status"]["enum"],
            ["Active", "Deprecated", "Superseded"],
        )

    def test_baseline_schema_contract(self) -> None:
        schema = json.loads(
            (ROOT / "docs/baselines/baseline.schema.json").read_text()
        )
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(
            set(schema["required"]),
            {
                "id",
                "created_at",
                "prd_commit",
                "ux_commit",
                "architecture_commit",
                "accepted_adrs",
                "requirements",
            },
        )
        self.assertEqual(
            schema["properties"]["id"]["pattern"],
            r"^BL-v[0-9]+(?:\.[0-9]+)*$",
        )
        for key in ("prd_commit", "ux_commit", "architecture_commit"):
            self.assertEqual(schema["properties"][key]["pattern"], r"^[0-9a-f]{40}$")

    def test_adr_schema_contract(self) -> None:
        schema = json.loads((ROOT / "docs/adr/adr.schema.json").read_text())
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(
            set(schema["required"]),
            {
                "id",
                "status",
                "decision_issue",
                "decided_by",
                "decided_at",
                "decision",
                "consequences",
                "baseline_impact",
                "security_impact",
            },
        )
        self.assertEqual(
            schema["properties"]["status"]["enum"],
            ["Proposed", "Accepted", "Deprecated", "Superseded"],
        )

    def test_first_concrete_baseline_is_present_and_valid(self) -> None:
        expected = ROOT / "docs/baselines/BL-v1.yaml"
        concrete = list((ROOT / "docs/baselines").glob("BL-*.yaml"))
        self.assertEqual(concrete, [expected])
        result = validate_repository(ROOT)
        self.assertTrue(result.ok, result.to_dict())

    def test_repository_validator_accepts_a_valid_future_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = self._copy_repository_root(directory)
            (root / "docs/baselines/BL-v1.yaml").write_text(
                _valid_future_baseline(), encoding="utf-8"
            )
            result = validate_repository(root)
        self.assertTrue(result.ok, result.to_dict())

    def test_repository_validator_rejects_a_malformed_future_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = self._copy_repository_root(directory)
            (root / "docs/baselines/BL-v1.yaml").write_text(
                _valid_future_baseline() + "unknown: true\n", encoding="utf-8"
            )
            result = validate_repository(root)
        self.assertIn("invalid_baseline", {error.code for error in result.errors})

    def test_dependency_policy_enforces_gateway_direction(self) -> None:
        policy = (ROOT / "docs/architecture/dependency-rules.md").read_text()
        self.assertIn(
            "App → Application → Policy Gateway → Collectors/Scanners → Evidence → Rule/Risk → Storage/Reporting",
            policy,
        )
        self.assertIn(
            "Collectors and scanners MUST NOT bypass Policy Gateway", policy
        )

    def test_security_policy_lists_every_prohibited_capability_group(self) -> None:
        policy = (ROOT / "docs/architecture/security-boundaries.md").read_text()
        for phrase in PROHIBITED_CAPABILITY_GROUPS:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, policy)

    def test_repository_contract_passes(self) -> None:
        result = validate_repository(ROOT)
        self.assertTrue(result.ok, result.to_dict())

    def test_json_cli_reports_success(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/governance/validate_repository.py"),
                "--root",
                str(ROOT),
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue(json.loads(completed.stdout)["ok"])

    def test_text_cli_reports_contract_errors(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/governance/validate_repository.py"),
                    "--root",
                    directory,
                    "--format",
                    "text",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("missing_path", completed.stdout)


if __name__ == "__main__":
    unittest.main()
