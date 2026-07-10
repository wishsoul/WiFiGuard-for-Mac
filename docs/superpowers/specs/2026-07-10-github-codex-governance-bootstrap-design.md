# WiFiGuard GitHub × Codex 治理系统引导设计

**状态：** 已获产品所有者批准  
**日期：** 2026-07-10  
**目标仓库：** `wishsoul/WiFiGuard-for-Mac`  
**实施范围：** EPIC-00 的首次治理引导（附件 Prompt 0）

## 1. 背景与现状

本地工作区开始时只有三份未纳入 Git 管理的产品资料：

- `PRD.md`
- `# WiFiGuard for Mac UX 设计方案.md`
- `# WiFiGuard for Mac 技术方案.md`

项目没有 Git 元数据、GitHub 远端、Issue、Baseline、Requirement Registry、治理脚本或 Workflow。产品所有者已批准创建公开仓库，并批准采用“GitHub 生成最小 `main`，所有治理实现通过分支和 Draft PR 进入”的引导方案。

## 2. 目标

本次引导建立一个可运行、可测试、默认拒绝不完整输入的研发治理底座：

1. 将 GitHub 建立为后续研发的唯一事实源。
2. 将现有 PRD、UX 和技术方案迁入固定文档目录，内容不做产品行为改写。
3. 建立 Requirement、Baseline、ADR、Issue、PR 和代码变更之间的追踪契约。
4. 建立 Issue 就绪校验、PR 治理、规格影响、决策门禁、摘要和 CI 骨架。
5. 为治理脚本提供可重复执行的本地测试和 fixture。
6. 将仍需产品所有者在 GitHub UI 完成的设置写成明确清单。

## 3. 非目标

本次引导不创建或实现以下内容：

- Swift Package、Xcode 工程或 WiFiGuard 产品代码。
- WiFi、局域网、扫描、Helper、Entitlement 或网络权限能力。
- 新第三方依赖、云服务、遥测、数据上传或发布流程凭据。
- GitHub Project、Ruleset、Required Checks、Environment、Secrets 或 Codex Cloud 连接的远端配置。
- PR 合并、正式 Product Baseline 的伪造提交哈希或产品需求重编号。

## 4. 首次引导决策

### 4.1 选定方案

GitHub 先生成仅含最小 README 的公开 `main`。本地从 `origin/main` 建立 `codex/WG-0001-governance-bootstrap` 分支，治理实现只推送到该分支，并通过 Draft PR 接受人工审查。

### 4.2 Bootstrap Issue

在远端创建一个 Bootstrap Issue，用于关联首次 Draft PR。Issue 必须显式说明：当前 PR 正在建立 Baseline、Issue Form 和 Workflow，因此无法被尚不存在的门禁反向验证。该例外只适用于首次治理 PR；合并后所有工作必须遵循新门禁。

### 4.3 停止边界

Codex 可以创建公开仓库、Bootstrap Issue、工作分支和 Draft PR，但不能：

- 直接推送治理实现到 `main`。
- 配置远端保护规则或发布凭据。
- 批准或合并自己的 PR。
- 将首次引导例外延伸到后续 Issue 或 PR。

## 5. 仓库内容架构

```text
WiFiGuard-for-Mac/
├── AGENTS.md
├── README.md
├── Makefile
├── docs/
│   ├── product/
│   │   ├── PRD.md
│   │   ├── requirements.yaml
│   │   ├── requirements.schema.json
│   │   └── changelog.md
│   ├── ux/
│   │   └── UX.md
│   ├── architecture/
│   │   ├── architecture.md
│   │   ├── dependency-rules.md
│   │   └── security-boundaries.md
│   ├── adr/
│   │   ├── README.md
│   │   ├── TEMPLATE.md
│   │   └── adr.schema.json
│   ├── baselines/
│   │   ├── README.md
│   │   └── baseline.schema.json
│   ├── test-plans/
│   │   └── governance-bootstrap.md
│   ├── github-setup.md
│   └── superpowers/specs/
├── scripts/
│   └── governance/
│       ├── governance_core.py
│       ├── validate_issue.py
│       ├── validate_pr.py
│       ├── validate_traceability.py
│       ├── detect_spec_impact.py
│       ├── create_adr.py
│       └── validate_repository.py
├── Tests/
│   └── Governance/
│       ├── fixtures/
│       └── test_*.py
└── .github/
    ├── ISSUE_TEMPLATE/
    ├── PULL_REQUEST_TEMPLATE.md
    ├── CODEOWNERS
    ├── codex/prompts/
    └── workflows/
```

现有三份源文档分别迁移为 `docs/product/PRD.md`、`docs/ux/UX.md` 和 `docs/architecture/architecture.md`。迁移只调整路径和文件名；产品内容变化必须留给后续独立文档 Issue。

## 6. 追踪模型

### 6.1 Requirement Registry

`requirements.yaml` 保存已登记 Requirement ID、标题、状态、来源位置和说明。当前 PRD 已存在的 `FR-*` 编号原样保留，不在治理引导中改成新的命名空间。`requirements.schema.json` 规定 ID 唯一、状态枚举、来源必填，以及 Deprecated ID 不可复用。

PRD 中尚未拥有稳定编号的非功能条目不会在本次引导中被擅自编号；它们由后续产品文档 Issue 在产品所有者审查下进入 Registry。

### 6.2 Product Baseline

`baseline.schema.json` 规定不可变 Baseline 的 ID、创建时间、PRD/UX/Architecture commit、已接受 ADR 和 Requirement ID 集合。首次正式 Baseline 必须在治理 PR 合并后基于稳定 `main` 提交创建，因此本 PR 只建立 schema 和操作说明，不写入虚假的 commit。

### 6.3 ADR

ADR 模板包含状态、上下文、单一决策、备选方案、后果、关联 Decision Issue、Baseline 影响和安全影响。`create_adr.py` 只生成候选 Markdown；ADR 必须经独立 PR 合并。

## 7. 治理组件

### 7.1 Agent Policy

根 `AGENTS.md` 固化以下优先级：当前 Issue、Issue 引用的 Baseline、已接受 ADR、架构和 UX 文档、现有实现、代理假设。它同时包含允许/禁止行为、安全边界、决策升级、验证命令、PR 规则和 AI 防循环规则。

### 7.2 Issue Forms 与 PR 模板

创建 Feature、Engineering Task、Bug、Decision、Change Request 和 Security Review 六类 Issue Form。每个开发型表单要求 Objective、Baseline、Requirement IDs、范围、验收标准、测试、允许/禁止路径、依赖、Risk 和 Human Gate。

PR 模板要求关联 Issue、Baseline、Requirement IDs、Risk、Human Gate、修改范围、测试证据、限制和决策状态。`CODEOWNERS` 使用 `@wishsoul` 保护产品文档、Baseline、ADR、安全边界、Workflow、Agent Policy 和未来高风险目录。

### 7.3 Codex Prompts

创建五个受版本管理的 Prompt：单 Issue 实现、PR Review、CI 修复、规格影响审查和发布准备。Prompt 只能执行确定范围内的工作，不得扩大需求、绕过测试或自行批准安全和产品决策。

### 7.4 治理脚本

脚本只使用 Python 标准库。`governance_core.py` 提供 Markdown 字段解析、ID 解析、路径匹配、校验结果模型和 JSON 输出；各 CLI 保持单一职责：

- `validate_issue.py`：Definition of Ready。
- `validate_pr.py`：Issue 关联、元数据和修改路径。
- `validate_traceability.py`：Requirement、Baseline 与 diff 的对应关系。
- `detect_spec_impact.py`：Requirement ID 新增、删除和内容变化。
- `create_adr.py`：从已验证的 Decision 输入生成 ADR 候选。
- `validate_repository.py`：目录、模板、schema 和 Workflow 静态契约。

纯校验逻辑不访问网络。Live 模式只读取 GitHub 数据；状态变更由 Workflow 中明确的 `gh` 命令执行，便于审查权限和副作用。

## 8. Workflow 数据流

### 8.1 Issue Intake

Issue 打开后，Workflow 使用最小权限添加 intake 标记和一次性说明。它不替产品所有者决定需求类型、优先级或方案。

### 8.2 Ready Validation

当添加 `codex:ready` 时：

```text
读取 Issue → 纯校验 → 通过则标记 queued → 失败则 blocked + 缺失项评论
```

校验采用 fail-closed；Baseline、Requirement IDs、依赖、范围、验收标准或测试要求无法证明时不得进入队列。

### 8.3 PR Governance

PR 打开、编辑或同步时读取关联 Issue 和 diff，验证 Baseline、Requirement IDs、Allowed Paths、Forbidden Paths 与实际修改。脚本失败即阻塞检查，不通过修改 Workflow、删除测试或降低断言规避。

### 8.4 Spec Impact

PRD、UX、Architecture、Requirement Registry 或 Baseline 变化时，脚本输出受影响 Requirement ID。Workflow 只为相关未关闭 Issue/PR 添加 `spec:revalidation-required` 并报告影响，不决定保持旧 Baseline 还是切换新 Baseline。

### 8.5 Decision Gate

`decision:required` Issue 指派并 @mention `wishsoul`。只有 `wishsoul` 以约定格式提交的 Decision 才能进入 approved 状态。ADR 候选不直接写入 `main`，而是进入独立 PR 流程。

### 8.6 Decision Digest

定时任务通过稳定 HTML 标记查找同一个 AI Development Inbox Issue；存在则更新，不存在才创建。重复执行必须幂等。

### 8.7 CI Skeleton

当前 CI 只运行治理单元测试、脚本 smoke test、schema/模板检查和安全边界静态检查。不存在 Swift 工程时，不报告虚假的 Swift Build、Lint 或 Test 成功。

## 9. 错误处理与防循环

- GitHub API、权限、网络或解析失败时，检查失败并保留诊断，不把未知状态当作通过。
- 每次 Workflow 通过稳定标记识别自身评论，避免重复评论和摘要 Issue。
- 同一 Decision 通过关联标记去重。
- 自动 CI 修复上限和同因重试上限写入 Agent Policy 和 Prompt；本次 Workflow 不自动启动无限修复循环。
- 非法 Requirement ID、未知 Baseline、越界路径和未关闭依赖均返回非零退出码。
- 日志不得输出 token、Issue 私密内容以外的敏感数据或未来扫描证据。

## 10. 权限设计

每个 Workflow 单独声明最小权限：默认 `contents: read`，仅需要写 Issue/PR 状态的 job 增加 `issues: write` 或 `pull-requests: write`。Workflow 不使用 `contents: write` 向 `main` 提交文件，不读取 Release Environment Secrets，也不接受来自不受信任 Fork 的自托管 Runner 工作。

## 11. 验证策略

本地验收至少执行：

1. Python 单元测试和 fixture 正反例。
2. Python 语法编译与各治理 CLI smoke test。
3. Issue Form、Workflow、Requirement/Baseline/ADR schema 的结构检查。
4. 缺字段、非法 ID、越界路径、未关闭依赖、重复决策和规格影响测试。
5. `git diff --check` 和敏感信息模式扫描。
6. Draft PR 创建后的 GitHub Actions 状态与权限检查。

测试必须证明“失败会阻塞”，不能只覆盖成功路径。

## 12. 远端交付

实施完成后：

1. 创建 Bootstrap Issue 并记录例外。
2. 将治理分支推送到 `origin`。
3. 创建关联 Bootstrap Issue 的 Draft PR。
4. 在 PR 中写明 Bootstrap Baseline 例外、治理范围、Risk、Human Gate、测试证据和限制。
5. 输出文件清单、Workflow 说明、测试结果和 `docs/github-setup.md` 中的人工配置清单。
6. 停止在 Draft PR，不配置 Ruleset/Project/Environment，不批准或合并。

## 13. 验收标准

- 三份源文档位于固定目录且内容未发生产品行为改写。
- 所有附件 Prompt 0 要求的模板、Prompt、Workflow 和脚本都有可审查文件。
- 治理脚本可在本地离线测试，且不依赖第三方 Python 包。
- 关键拒绝场景有自动化测试。
- Workflow 使用最小权限且不直接写入 `main`。
- Bootstrap Issue、治理分支和 Draft PR 可从 GitHub 访问。
- 人工 GitHub 设置有逐项说明，未完成项不会被误报为已配置。
- 仓库内没有 Swift 产品代码、扫描能力、新权限或发布凭据。

## 14. 已确认决策

产品所有者已确认：

- 使用方案 A：GitHub 最小 `main` + Bootstrap Issue + 治理分支 + Draft PR。
- 远端仓库公开。
- 采用本设计的内容边界、自动化失败策略、验证方式和停止边界。

