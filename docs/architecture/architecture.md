# WiFiGuard for Mac 技术方案

**版本：** v1.0
**目标系统：** macOS 26
**开发语言：** Swift 6
**UI：** SwiftUI
**架构目标：** 本地优先、模块化、可测试、最小权限、策略强约束

---

## 一、技术目标

WiFiGuard 技术系统需要完成：

1. 获取当前 WiFi 和网络上下文。
2. 审计当前 Mac 的本机暴露面。
3. 在用户授权后发现当前私有子网设备。
4. 对预设端口执行低干扰 TCP Connect 检测。
5. 识别有限的协议和服务版本。
6. 将服务信息与 CPE/CVE 数据关联。
7. 通过规则引擎生成 Finding。
8. 输出证据、置信度、修复步骤和复测方案。
9. 保证公共网络不会触发越权主动扫描。
10. 保证任何目标在执行前经过策略引擎验证。

---

## 二、平台能力与技术边界

| CoreWLAN 的 `CWInterface` 可以访问 WLAN 接口参数和执行网络扫描；附近网络扫描接口会阻塞到扫描完成，因此需要放到独立任务中，不能直接阻塞主线程。l Network Privacy 管理，首次访问本地设备时需要由用户授权；产品必须提供权限说明和拒绝后的降级体验。 服务发现可以使用 Network.framework 的 `NWConnection` 与 `NWBrowser`。Apple 将 `NWConnection` 定义为本地端点与远程端点之间的双向连接对象；Bonjour 对应 mDNS 与 DNS-SD 服务发现。 LaunchDaemon 时，macOS 13 及之后可以使用 `SMAppService` 管理辅助可执行文件；注册过程受用户批准控制。通过 CPE、CVE ID、修改时间等条件检索漏洞，并使用 `startIndex` 和 `resultsPerPage` 分页；官方建议增量同步最近修改的 CVE，而不是反复下载全部数据。端口执行服务和版本识别，并在可用时输出 CPE；XML 输出适合程序解析和入库。Nmap 只作为开发期或用户自行安装的可选适配器，正式商业分发前必须单独评估许可。 ID 签名并完成 Apple notarization；应用、辅助进程和嵌入组件均需正确签名。模块 | 技术                                             |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| UI                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | SwiftUI                                        |
| 状态管理                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Observation + Swift Concurrency                |
| WiFi 信息                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | CoreWLAN                                       |
| TCP 连接                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Network.framework                              |
| Bonjour                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | NWBrowser                                      |
| 网络接口                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | getifaddrs + SystemConfiguration               |
| 路由信息                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Routing Socket / SystemConfiguration           |
| UDP Multicast                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | BSD Socket 或 NWConnectionGroup                 |
| 本机服务审计                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | sysctl、proc APIs、受控系统接口                        |
| 数据库                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | SQLite，推荐 GRDB                                 |
| 数据加密                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | CryptoKit + Keychain                           |
| 报告                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | PDFKit / Core Graphics                         |
| Helper                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | SMAppService + XPC                             |
| 漏洞数据                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | NVD CVE API 2.0                                |
| 可选指纹引擎                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 用户本机 Nmap                                      |
| 单元测试                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | XCTest / Swift Testing                         |
| 日志                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | OSLog                                          |
| 发布                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | Developer ID + Hardened Runtime + Notarization |

---

## 四、总体架构

```text
┌───────────────────────────────────────────────┐
│                WiFiGuard App                  │
│ SwiftUI / Navigation / Report / Learning UI   │
└───────────────────────┬───────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│              Application Layer                │
│ ScanUseCase / FindingUseCase / RepairUseCase  │
└───────────────────────┬───────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│               Policy Gateway                  │
│ Authorization / Scope / Private IP / Rate     │
└──────────────┬───────────────┬────────────────┘
               │               │
               ▼               ▼
┌──────────────────────┐ ┌──────────────────────┐
│ Passive & Local Audit│ │ Active Safe Scanner  │
│ WiFi / Mac / DNS     │ │ Discovery / Connect  │
└──────────────┬───────┘ └─────────────┬────────┘
               │                       │
               └───────────┬───────────┘
                           ▼
┌───────────────────────────────────────────────┐
│          Fingerprint & Evidence Layer         │
│ HTTP / TLS / SSH / FTP / RTSP / SSDP          │
└───────────────────────┬───────────────────────┘
                        ▼
┌───────────────────────────────────────────────┐
│        Normalization & Vulnerability Layer    │
│ Vendor / Product / Version / CPE / CVE        │
└───────────────────────┬───────────────────────┘
                        ▼
┌───────────────────────────────────────────────┐
│          Rule Engine & Risk Engine            │
│ Finding / Severity / Confidence / Repair      │
└───────────────────────┬───────────────────────┘
                        ▼
┌───────────────────────────────────────────────┐
│            Local Data & Reporting             │
│ SQLite / History / Diff / PDF / JSON          │
└───────────────────────────────────────────────┘
```

---

## 五、工程结构

```text
WiFiGuard/
├── Apps/
│   └── WiFiGuardApp/
│
├── Packages/
│   ├── AppFeature/
│   │   ├── DashboardFeature/
│   │   ├── ScanFeature/
│   │   ├── AssetsFeature/
│   │   ├── FindingsFeature/
│   │   ├── LearningFeature/
│   │   └── SettingsFeature/
│   │
│   ├── NetworkContext/
│   │   ├── WiFiCollector/
│   │   ├── InterfaceCollector/
│   │   ├── RouteCollector/
│   │   ├── DNSCollector/
│   │   └── ProxyCollector/
│   │
│   ├── ScanPolicy/
│   │   ├── TargetValidator/
│   │   ├── AuthorizationStore/
│   │   ├── ScanBudget/
│   │   └── PublicNetworkPolicy/
│   │
│   ├── ScannerCore/
│   │   ├── ScanOrchestrator/
│   │   ├── DeviceDiscovery/
│   │   ├── PortScanner/
│   │   ├── ServiceFingerprint/
│   │   └── ScanCancellation/
│   │
│   ├── LocalAudit/
│   │   ├── ListeningPorts/
│   │   ├── SharingAudit/
│   │   ├── FirewallAudit/
│   │   └── VPNAudit/
│   │
│   ├── VulnerabilityCore/
│   │   ├── ProductNormalizer/
│   │   ├── CPEMatcher/
│   │   ├── CVERepository/
│   │   └── VersionRangeMatcher/
│   │
│   ├── RuleEngine/
│   │   ├── RuleParser/
│   │   ├── RuleEvaluator/
│   │   ├── RiskScorer/
│   │   └── RemediationResolver/
│   │
│   ├── Storage/
│   ├── Reporting/
│   ├── SecurityFoundation/
│   └── NmapAdapter/
│
├── Helpers/
│   └── WiFiGuardHelper/
│
├── Resources/
│   ├── Rules/
│   ├── Remediations/
│   ├── Learning/
│   └── PortProfiles/
│
└── Tests/
    ├── Unit/
    ├── Integration/
    ├── Fixtures/
    └── Security/
```

---

## 六、领域模型

## 6.1 NetworkContext

```swift
struct NetworkContext: Codable, Sendable {
    let id: UUID
    let capturedAt: Date

    let interfaceName: String
    let interfaceAddress: IPv4Address?
    let subnet: IPNetwork?
    let defaultGateway: IPv4Address?

    let ssid: String?
    let bssid: String?
    let security: WiFiSecurity?
    let channel: Int?
    let band: WiFiBand?
    let rssi: Int?
    let noise: Int?

    let dnsServers: [IPAddress]
    let proxyConfiguration: ProxyConfiguration?
    let networkClassification: NetworkClassification
}
```

## 6.2 ScanSession

```swift
struct ScanSession: Identifiable, Codable, Sendable {
    let id: UUID
    let startedAt: Date
    var finishedAt: Date?

    let mode: ScanMode
    let networkContextID: UUID
    let authorizationRecordID: UUID?
    let scope: ScanScope
    let profile: ScanProfile

    var state: ScanState
    var completionRatio: Double
    var limitations: [ScanLimitation]
}
```

## 6.3 Asset

```swift
struct Asset: Identifiable, Codable, Sendable {
    let id: UUID

    var ipAddresses: [IPAddress]
    var macAddress: String?
    var hostname: String?
    var vendor: String?
    var userDefinedName: String?

    var deviceType: DeviceType
    var ownership: AssetOwnership
    var confidence: Confidence

    var firstSeenAt: Date
    var lastSeenAt: Date
    var discoveryEvidence: [Evidence]
    var services: [DetectedService]
}
```

## 6.4 DetectedService

```swift
struct DetectedService: Identifiable, Codable, Sendable {
    let id: UUID
    let transport: TransportProtocol
    let port: UInt16
    let state: PortState

    var protocolName: String?
    var product: String?
    var version: String?
    var extraInfo: String?
    var tls: TLSMetadata?

    var cpeCandidates: [CPECandidate]
    var confidence: Confidence
    var evidence: [Evidence]
}
```

## 6.5 Finding

```swift
struct Finding: Identifiable, Codable, Sendable {
    let id: UUID
    let ruleID: String
    let sessionID: UUID

    let category: FindingCategory
    let severity: Severity
    let confidence: Confidence

    let title: String
    let summary: String
    let affectedAssetID: UUID?
    let affectedServiceID: UUID?

    let evidence: [Evidence]
    let assumptions: [String]
    let limitations: [String]

    let remediation: Remediation
    var status: FindingStatus
}
```

---

## 七、扫描策略层

所有扫描任务必须经过 `ScanPolicyGateway`，检测器不得直接接收未验证字符串目标。

```swift
protocol ScanPolicyGateway: Sendable {
    func authorize(
        request: ScanRequest,
        context: NetworkContext
    ) async throws -> AuthorizedScanPlan
}
```

## 7.1 校验规则

### 公共模式

允许：

* 当前 Mac。
* 当前 WiFi 信息。
* 默认网关的最小连通性检查。
* DNS 与代理检查。
* Captive Portal 检查。
* 本机监听服务。
* 被动状态变化。

禁止：

* 子网枚举。
* 其他客户端端口探测。
* 服务指纹。
* CVE 关联其他客户端。

### 家庭模式

必须满足：

* 已记录用户授权。
* 目标为私有地址。
* 目标属于当前子网。
* 网络身份与授权时一致。
* 任务未超过速率预算。
* 端口属于当前扫描 Profile。
* 不包含认证、破解或利用步骤。

### 实验室模式

与家庭模式相同，但可以：

* 展示更多证据。
* 导入 Nmap XML。
* 使用扩展的安全端口 Profile。
* 保存协议调试日志。

---

## 八、目标校验

禁止使用字符串前缀判断私有地址。

```swift
struct IPv4RangeValidator {
    func isPrivate(_ address: IPv4Address) -> Bool {
        address.isInside("10.0.0.0/8")
        || address.isInside("172.16.0.0/12")
        || address.isInside("192.168.0.0/16")
    }

    func belongsToCurrentSubnet(
        _ address: IPv4Address,
        subnet: IPNetwork
    ) -> Bool {
        subnet.contains(address)
    }
}
```

还应拒绝：

* 0.0.0.0/8。
* 127.0.0.0/8。
* 169.254.0.0/16，除非专门支持链路本地模式。
* Multicast。
* Broadcast。
* 当前子网定向广播地址。
* 公网 IPv4。
* 未经支持的 IPv6 范围。

---

## 九、网络上下文采集

## 9.1 WiFiCollector

使用 CoreWLAN：

* `CWWiFiClient.shared()`。
* 当前 `CWInterface`。
* SSID。
* BSSID。
* RSSI。
* Noise。
* Channel。
* PHY。
* Security。
* Country Code。
* 缓存扫描结果或明确触发的附近网络扫描。

附近网络扫描必须在后台任务中执行，因为相关接口可能在扫描期间阻塞。llector

使用 `getifaddrs` 获取：

* 网络接口。
* IPv4/IPv6 地址。
* Netmask。
* Interface flags。
* Loopback 状态。
* 活跃状态。

## 9.3 RouteCollector

正式实现优先：

* Routing Socket。
* SystemConfiguration 动态存储。

避免长期依赖解析：

```text
route -n get default
```

命令解析只允许作为早期原型或测试 fallback。

## 9.4 DNSCollector

读取系统网络配置中的：

* 当前 DNS。
* Search Domains。
* Interface-specific resolver。
* VPN resolver。

不得通过只解析 `/etc/resolv.conf` 作为唯一数据源。

## 9.5 ProxyCollector

读取：

* HTTP Proxy。
* HTTPS Proxy。
* SOCKS Proxy。
* PAC URL。
* Auto-discovery。

历史对比时，只保存必要字段和哈希。

---

## 十、本机审计

## 10.1 ListeningPortAuditor

输出：

* Local address。
* Port。
* Transport。
* PID。
* Process name。
* 是否仅监听 localhost。
* 是否监听所有接口。

风险规则：

```text
公共网络 + 0.0.0.0:22 → 高风险暴露
家庭网络 + 127.0.0.1:3000 → 信息
公共网络 + 0.0.0.0:445 → 高风险暴露
```

正式版不得依赖不稳定的 `lsof` 文本格式作为唯一实现。

## 10.2 SharingAuditor

检查：

* Remote Login。
* File Sharing。
* Screen Sharing。
* Remote Management。
* Media Sharing。
* Content Caching。

只读取状态，不自动修改。

## 10.3 FirewallAuditor

读取：

* Firewall enabled。
* Stealth mode，可识别时。
* Block all incoming，可识别时。

如果系统接口不足，使用受控命令适配器，并固定可执行文件路径及参数。

---

## 十一、设备发现

设备发现采用多来源证据融合。

## 11.1 ARP 邻居缓存

优点：

* 无额外探测。
* 速度快。
* 可以获取 IP/MAC。

限制：

* 只能看到最近通信过的设备。
* 不能代表完整网络资产。
* IPv6 需要 NDP。

## 11.2 Bonjour

使用 `NWBrowser` 按服务类型发现：

* `_http._tcp`。
* `_https._tcp`。
* `_ssh._tcp`。
* `_smb._tcp`。
* `_ipp._tcp`。
* `_printer._tcp`。
* `_airplay._tcp`。
* `_raop._tcp`。

结果必须保留发现来源和时间。

## 11.3 受控 TCP 主机发现

不使用 ICMP 作为唯一依据，因为设备可能屏蔽 ICMP。

对少量候选端口执行快速连接：

```text
80, 443, 22, 445, 631
```

任一连接成功即可将主机标记为在线。

无响应不能等同于离线。

## 11.4 SSDP/UPnP

SSDP 使用 UDP multicast。Network.framework 对 multicast 有支持，但不覆盖所有广播型场景；Apple 建议在 Network.framework 不支持目标通信模式时使用 BSD Sockets。- 固定目标 multicast 地址。

* 固定 MX。
* 固定请求次数。
* 不持续广播。
* 不跟随不受信任的任意 URL。
* 解析 XML 时禁用外部实体。

---

## 十二、端口扫描器

## 12.1 扫描类型

MVP 只实现 TCP Connect：

```text
NWConnection(host, port, using: .tcp)
```

不实现：

* Raw SYN。
* ACK Scan。
* FIN Scan。
* NULL Scan。
* Xmas Scan。
* IP Fragmentation。
* Decoy。
* Spoofed source。
* UDP 全端口扫描。

## 12.2 PortScanner 接口

```swift
protocol PortScanner: Sendable {
    func scan(
        asset: ScanTarget,
        ports: [UInt16],
        budget: ScanBudget,
        cancellation: ScanCancellationToken
    ) async -> [PortObservation]
}
```

## 12.3 状态

* Open。
* Refused。
* TimedOut。
* NetworkUnreachable。
* Cancelled。
* Unknown。

不要将 `TimedOut` 简单显示为 `Filtered`，因为普通 TCP Connect 无法可靠判断所有过滤状态。

## 12.4 并发预算

默认标准模式：

```text
最大并发设备：4
每台最大并发端口：6
全局最大连接：24
单连接超时：1.2 秒
单设备最长时间：30 秒
全局新连接速率：不超过 40 次/秒
```

旧设备保护：

* 打印机 9100 端口只判断连接，不发送应用数据。
* 对识别为嵌入式设备的目标降低并发。
* 连续超时后触发 backoff。
* 同一目标短时间内不重复扫描。

---

## 十三、服务指纹

## 13.1 指纹策略

协议探测遵循：

1. 最少数据。
2. 不发送认证信息。
3. 不改变远端状态。
4. 不提交表单。
5. 不访问管理操作 URL。
6. 不执行脚本。
7. 不上传文件。
8. 不尝试默认密码。

## 13.2 HTTP

采集：

* Status。
* Server Header。
* WWW-Authenticate scheme，不提交凭据。
* 页面 Title，可选。
* Redirect target。
* Content-Type。
* 可识别设备元数据。

请求：

```text
HEAD /
```

服务不支持 HEAD 时，可使用受限：

```text
GET /
Range: bytes=0-8191
```

响应正文限制大小，并禁止执行页面脚本。

## 13.3 TLS

采集：

* 证书 Subject。
* Issuer。
* SAN。
* 有效期。
* 公钥类型。
* TLS 版本。
* 是否自签名。
* 主机名是否匹配。

家用路由器使用自签名证书通常不能单独判定为严重漏洞，应结合：

* 是否仅局域网可达。
* 是否仍支持 HTTP。
* 是否为管理界面。
* 是否存在证书异常变化。

## 13.4 SSH

只读取服务器 Banner，例如协议和实现版本。

不尝试：

* 用户名枚举。
* 密码认证。
* 密钥认证。
* 算法降级。
* 暴力尝试。

## 13.5 FTP 和 Telnet

只读取欢迎 Banner。

开放 Telnet 可由规则引擎判定为弱配置，但扫描器不得发起登录。

## 13.6 RTSP

发送最小 `OPTIONS` 请求，读取：

* Status。
* Server Header。
* Public methods。

不请求视频流。

---

## 十四、NmapAdapter

## 14.1 定位

NmapAdapter 只用于：

* 开发验证。
* 安全实验室。
* 导入用户已有 XML。
* 对比自研指纹结果。

不作为 MVP 核心运行依赖。

## 14.2 可执行文件安全

如果允许调用用户安装的 Nmap：

* 用户主动选择或明确检测固定路径。
* 验证文件所有者。
* 验证不是可写的恶意替换文件。
* 不通过 `/bin/sh -c`。
* 使用 `Process.executableURL`。
* 参数使用数组传递。
* 目标来自 `AuthorizedScanPlan`。
* 禁止用户注入任意参数。
* 设置超时。
* 限制输出大小。
* 解析 XML 时禁用外部实体。

## 14.3 固定参数 Profile

允许：

```text
-sT
-sV
--version-light
-T3
--max-rate
--host-timeout
-oX
```

禁止：

```text
-A
-O
-sS
--script
--script-args
--data
--source-port
-D
-S
--spoof-mac
--badsum
```

Nmap 的版本识别会主动询问服务并尝试识别产品、版本、设备类型和 CPE，因此必须受扫描范围和速率策略约束。化

原始指纹可能是：

```text
Server: nginx/1.24.0
```

归一化输出：

```json
{
  "vendor": "nginx",
  "product": "nginx",
  "version": "1.24.0",
  "platform": null,
  "confidence": "high",
  "sources": [
    "http.server_header"
  ]
}
```

路由器可能需要多证据融合：

```text
MAC OUI
+ HTTP Title
+ Server Header
+ SSDP manufacturer
+ SSDP modelName
+ TLS Subject
```

每项证据分配权重，避免单一端口直接推断具体型号。

---

## 十六、CPE 和 CVE

## 16.1 CPE Candidate

```swift
struct CPECandidate: Codable, Sendable {
    let uri: String
    let vendor: String
    let product: String
    let version: String?
    let confidence: Confidence
    let evidenceIDs: [UUID]
}
```

## 16.2 CVE 同步

推荐本地增量流程：

```text
首次安装
→ 下载产品所需的最小数据集或预构建数据库

定期更新
→ 查询 lastModStartDate / lastModEndDate
→ 分页下载
→ 验证 Schema
→ 写入 staging tables
→ 原子切换数据库版本
```

NVD API 支持按 CPE 查询，并返回配置对象中的适用条件；同步实现必须处理分页、版本区间和被拒绝的 CVE 状态。geMatcher

支持：

* `versionStartIncluding`。
* `versionStartExcluding`。
* `versionEndIncluding`。
* `versionEndExcluding`。
* 精确版本。
* 通配版本。
* 非标准厂商版本，标记为无法确认。

禁止直接对版本字符串做普通字典序比较。

## 16.4 CVE Finding 生成条件

只有满足以下条件才生成确认或高置信度 Finding：

* 产品匹配。
* 版本可解析。
* 版本落入受影响区间。
* 平台条件不冲突。
* CVE 未被拒绝。
* 证据可追溯。

否则生成：

```text
可能受影响，需要确认准确型号或版本
```

---

## 十七、规则引擎

## 17.1 规则格式

```yaml
id: ROUTER_TELNET_OPEN
version: 1
category: misconfiguration
title: 路由器开放了 Telnet 服务
severity: high

scope:
  scanModes:
    - home
    - lab
  assetTypes:
    - router

when:
  all:
    - field: service.transport
      operator: equals
      value: tcp
    - field: service.port
      operator: equals
      value: 23
    - field: service.state
      operator: equals
      value: open

confidence:
  base: confirmed

remediationID: DISABLE_ROUTER_TELNET
verification:
  detector: tcp-connect
  expected:
    stateNotEquals: open
```

## 17.2 操作符

* equals。
* notEquals。
* in。
* contains。
* matches。
* greaterThan。
* lessThan。
* exists。
* CIDRContains。
* versionInRange。
* changedSinceBaseline。

## 17.3 规则安全

* 规则是声明式数据。
* 不允许规则执行 Shell。
* 不允许规则加载动态代码。
* 不允许规则访问任意文件。
* 规则包必须签名。
* 更新前验证版本和哈希。
* 自定义规则只允许受限操作符。

---

## 十八、风险引擎

## 18.1 严重性与置信度分离

```text
Severity：问题一旦成立的影响
Confidence：当前证据支持结论的程度
```

示例：

```text
CVE 基础评分严重，但只识别到产品系列：
严重性：严重
置信度：低
UI 结果：严重漏洞候选，需要确认
```

## 18.2 评分模型

```text
base =
severityWeight
× confidenceWeight
× reachabilityWeight
× environmentWeight
× assetWeight

final = min(100, normalized(base))
```

建议权重：

```text
confidence:
confirmed = 1.0
high      = 0.85
medium    = 0.55
low       = 0.25

reachability:
localhost only = 0.2
current LAN    = 0.8
public network exposure = 1.2

environment:
home = 1.0
public = 1.3
lab = 0.7
```

评分只用于排序，Finding 原始等级不可被分数覆盖。

---

## 十九、证据系统

```swift
struct Evidence: Identifiable, Codable, Sendable {
    let id: UUID
    let type: EvidenceType
    let source: EvidenceSource
    let observedAt: Date
    let assetID: UUID?

    let normalizedValue: JSONValue
    let redactedRawValue: String?
    let contentHash: String
}
```

证据原则：

* 默认脱敏。
* 原始证据有大小上限。
* 不存储私人内容。
* 可验证来源。
* 与规则命中关联。
* 设备变化时保留历史摘要，而非无限保存原始响应。

---

## 二十、数据存储

建议使用 SQLite + GRDB。

### 核心表

```sql
networks
scan_sessions
authorization_records
assets
asset_addresses
services
evidence
findings
finding_evidence
remediations
cves
cpe_candidates
cve_cpe_matches
rule_versions
scan_events
```

### 敏感字段

以下字段使用本地密钥派生后加密或哈希：

* SSID。
* BSSID。
* MAC。
* Hostname。
* 用户自定义设备名称。
* 网络授权记录。

加密密钥保存在 Keychain。

### 数据保留

默认：

* 扫描报告：90 天。
* 原始协议证据：7 天。
* 脱敏 Finding：长期保留。
* 调试日志：关闭。
* 用户可立即删除全部数据。

---

## 二十一、Helper 架构

MVP 尽量不依赖 Helper。

只有以下能力确有必要时才引入：

* 需要受保护的系统级网络审计。
* 需要读取普通进程无法读取的本机信息。
* 后续受控被动数据包元数据分析。

结构：

```text
WiFiGuard App
    │ XPC
    ▼
WiFiGuardHelper
    │
    ├── request validation
    ├── authorization validation
    ├── fixed command registry
    ├── output sanitization
    └── audit log
```

Helper 必须：

* 使用固定 XPC 接口。
* 验证调用方签名。
* 不接受 Shell 字符串。
* 不接受任意路径。
* 不接受任意目标。
* 再次验证私有地址和当前子网。
* 所有操作使用白名单 ID。
* 返回结构化数据。
* 记录最小审计日志。

`SMAppService` 可用于注册和管理 app 的 LaunchAgent 或 LaunchDaemon，并受系统用户批准流程控制。titlements

可能需要：

```xml
<key>com.apple.security.app-sandbox</key>
<true/>

<key>com.apple.security.network.client</key>
<true/>

<key>NSLocalNetworkUsageDescription</key>
<string>用于检查您授权的家庭网络设备和安全配置。</string>

<key>NSLocationWhenInUseUsageDescription</key>
<string>用于识别当前 WiFi；不会采集您的物理位置。</string>

<key>NSBonjourServices</key>
<array>
    <string>_http._tcp</string>
    <string>_https._tcp</string>
    <string>_ssh._tcp</string>
    <string>_smb._tcp</string>
    <string>_ipp._tcp</string>
</array>
```

App Sandbox 通过 entitlements 限制应用可访问的系统和用户资源；沙盒应用发起出站连接需要相应的 network client entitlement。，需要根据 Helper、进程审计和分发方式做验证。建议：

* v0.x：Developer ID 内部分发，保留最小权限。
* v1.0：评估沙盒兼容版与高级 Developer ID 版。
* 不为了功能便利而默认申请过高权限。

---

## 二十三、任务调度与取消

使用 Swift Structured Concurrency。

```swift
actor ScanCoordinator {
    private var activeTask: Task<ScanResult, Never>?

    func start(plan: AuthorizedScanPlan) {
        activeTask?.cancel()

        activeTask = Task {
            await execute(plan)
        }
    }

    func cancel() {
        activeTask?.cancel()
    }
}
```

要求：

* 所有检测器响应 `Task.isCancelled`。
* 网络切换时取消全部任务。
* ScanSession 使用单向状态机。
* 结果写入数据库采用批次事务。
* UI 通过 AsyncStream 接收进度事件。
* 不直接从扫描线程修改 UI 状态。

---

## 二十四、扫描状态机

```text
idle
→ validatingContext
→ awaitingAuthorization
→ discovering
→ probing
→ fingerprinting
→ correlating
→ evaluating
→ persisting
→ completed

任意阶段：
→ cancelling
→ cancelled

异常：
→ partiallyCompleted
→ failed
```

网络变化：

```text
currentNetworkID != sessionNetworkID
→ cancelling
→ networkChanged
```

---

## 二十五、报告生成

报告从统一 `ReportSnapshot` 生成，不直接从 UI Model 读取。

```swift
struct ReportSnapshot: Codable, Sendable {
    let metadata: ReportMetadata
    let network: RedactedNetworkSummary
    let scope: ScanScopeSummary
    let assets: [ReportAsset]
    let findings: [ReportFinding]
    let limitations: [String]
}
```

支持：

* PDF。
* JSON。
* CSV Asset Inventory。

导出前执行：

```text
RedactionPolicy
→ Preview
→ User Confirmation
→ File Export
```

---

## 二十六、安全加固

### 输入安全

* 所有 IP 使用强类型。
* 所有端口使用 `UInt16`。
* 不接受任意 Shell 参数。
* URL 需要 scheme、host 和目标范围验证。
* XML 解析禁用外部实体。
* 响应大小受限。
* HTTP 重定向次数受限。
* 不跟随重定向到公网或其他子网。

### 供应链安全

* Swift Package 固定版本。
* 生成 SBOM。
* 依赖许可证审查。
* 规则包签名。
* 漏洞数据库更新包校验哈希。
* CI 执行依赖漏洞检查。

### 本机安全

* Keychain 保存密钥。

* 敏感日志使用 privacy 标记。

* Release 关闭调试协议原文。

* Helper 验证调用方。

* Hardened Runtime。

* Developer ID 签名与 notarization。## 27.1 单元测试

* CIDR 判断。

* 私有地址判断。

* 当前子网校验。

* 版本范围比较。

* CPE 归一化。

* 规则条件组合。

* 风险评分。

* 脱敏逻辑。

* 网络身份计算。

* 扫描状态机。

## 27.2 协议 Fixture 测试

保存脱敏 Fixture：

* HTTP headers。
* TLS certificates。
* SSH banners。
* FTP banners。
* RTSP responses。
* SSDP XML。
* Nmap XML。
* NVD JSON。

解析器只能对 Fixture 测试，不依赖实时公网。

## 27.3 集成测试实验室

```text
Test Router
├── Linux VM
│   ├── SSH
│   ├── HTTP
│   └── FTP
├── Test Printer Emulator
├── UPnP Test Service
└── macOS Test Client
```

测试场景：

* 开放端口。
* 连接拒绝。
* 超时。
* 服务 Banner 不完整。
* 超大 HTTP 响应。
* 循环重定向。
* XML Entity 攻击 Fixture。
* 网络扫描中途切换。
* 设备 IP 变化。
* CVE 数据过期。
* Helper 不可信调用方。

## 27.4 安全边界测试

必须自动验证：

* 公共模式不能产生子网目标。
* 公网地址全部被拒绝。
* Broadcast 和 multicast 不能进入端口扫描器。
* 未授权家庭扫描被拒绝。
* Shell 元字符无法进入 Process 参数。
* 自定义规则不能执行代码。
* 网络变化立即终止任务。

---

## 二十八、性能指标

| 项目          |        目标 |
| ----------- | --------: |
| 首屏网络上下文     |     ≤ 2 秒 |
| 公共 WiFi 检查  |    ≤ 15 秒 |
| 默认网关标准扫描    |    ≤ 30 秒 |
| `/24` 轻量发现  |   ≤ 180 秒 |
| 单连接超时       | 0.8–1.5 秒 |
| 最大连接并发      |        24 |
| 空闲 CPU      |      < 1% |
| 扫描 UI 主线程阻塞 |       0 次 |
| 数据库写入       |      批量事务 |
| 应用内存目标      |  < 200 MB |

---

## 二十九、CI/CD

### Pull Request

* Build。
* Unit tests。
* SwiftLint/SwiftFormat。
* Dependency audit。
* Rule schema validation。
* Fixture parser tests。
* Security boundary tests。

### Release

* Archive。
* 签名检查。
* Helper 签名检查。
* Hardened Runtime 检查。
* Entitlement diff。
* Notarization。
* Staple ticket。
* DMG/PKG 验证。
* 干净 macOS 环境安装测试。

---

## 三十、开发里程碑

### Sprint 1：基础工程

* Swift Package 模块。
* NetworkContext。
* ScanPolicy。
* SQLite。
* 基础 UI Shell。

### Sprint 2：本机检查

* WiFiCollector。
* Gateway/DNS/Proxy。
* Listening ports。
* Sharing audit。
* 公共 WiFi 报告。

### Sprint 3：家庭设备发现

* ARP。
* Bonjour。
* Target validation。
* TCP Connect。
* 设备列表。

### Sprint 4：服务指纹

* HTTP。
* TLS。
* SSH。
* FTP/Telnet。
* RTSP。
* SSDP。

### Sprint 5：规则与修复

* YAML/JSON 规则。
* Finding。
* Risk scorer。
* Remediation。
* 单项复测。

### Sprint 6：漏洞关联

* Product normalizer。
* CPE。
* NVD sync。
* Version matcher。
* CVE Finding。

### Sprint 7：报告和学习

* 历史 Diff。
* PDF/JSON/CSV。
* 学习解释。
* Evidence UI。

### Sprint 8：发布加固

* 权限体验。
* 性能。
* 安全测试。
* 签名。
* Notarization。
* Beta。

---

## 三十一、技术验收标准

1. 所有扫描目标由 Policy Gateway 生成。
2. 检测器不能直接接收用户输入目标。
3. 公共模式不会创建其他客户端扫描任务。
4. 公网和跨子网目标被拒绝。
5. TCP 扫描支持取消、超时和并发控制。
6. 设备发现结果保留证据来源。
7. 无响应不会被判断为安全或关闭。
8. 服务版本结果包含置信度。
9. CVE 匹配处理真实版本范围，而非字符串包含。
10. Finding 可追溯到证据和规则版本。
11. 所有修复建议包含验证检测器。
12. 网络变化能取消当前任务。
13. 原始协议数据有大小和保存期限限制。
14. XML 解析禁用外部实体。
15. 外部 Process 不经过 Shell。
16. Helper 使用白名单操作并验证调用方。
17. 规则更新和漏洞库更新均验证完整性。
18. Release 构建完成 Developer ID 签名和 notarization。
19. 不实现破解、欺骗、断网、暴力尝试或漏洞利用。
20. 安全边界测试全部通过后方可发布。
