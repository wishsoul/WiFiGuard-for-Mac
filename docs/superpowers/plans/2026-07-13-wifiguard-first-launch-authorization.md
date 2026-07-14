# WiFiGuard First-Launch Authorization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (- [ ]) syntax for tracking. This owner-authorized MVP uses inline execution; do not dispatch subagents.

**Goal:** Deliver a Tuist-managed, runnable macOS WiFiGuard app with the six-step first-launch education and authorization flow for FR-001, FR-002, and FR-003.

**Architecture:** A pure Swift onboarding state model owns navigation, the safe-use gate, the selected mode, and permission presentation. A main-actor store composes that model with narrow Core Location and UserNotifications adapters; SwiftUI renders state and never performs network work.

**Tech Stack:** Tuist, Swift 6, macOS 26.0, SwiftUI, Observation, Swift Testing, XCTest UI tests, CoreLocation, UserNotifications.

## Global Constraints

- Current Issue #9; Baseline BL-v1; Requirements FR-001, FR-002, FR-003; Risk Medium; Human gate Architecture.
- Project structure is changed only through Tuist manifests and generation. Never hand-edit or commit .xcodeproj or .xcworkspace output.
- Bundle ID is com.bashneverdie.WiFiGuard and deployment target is macOS 26.0.
- Zero network I/O: no Network import, CoreWLAN, Bonjour, discovery, probe, socket, helper, telemetry, cloud service, or external process execution.
- Decision #10 A is authoritative: local-network presentation is 尚未请求; no code may query or request it.
- Location and notification requests are explicit user actions. Skipping never blocks completion.
- Persist only didCompleteOnboarding. Do not persist network identifiers, hashes, evidence, scan scope, or authorization records.
- Behavior work follows red → green → focused suite → relevant full suite → intentional commit.

---

## Files and responsibilities

| Path | Responsibility |
| --- | --- |
| Project.swift | Tuist graph, identity, deployment target, usage strings, app/test targets. |
| Tuist/Package.swift | Tuist package declaration. |
| WiFiGuard/Sources/WiFiGuardApp.swift | Root app and onboarding/ready-shell selection. |
| WiFiGuard/Sources/AppStateStore.swift | Main-actor composition, user intents, and completion preference. |
| WiFiGuard/Sources/Onboarding/FirstLaunchState.swift | Pure six-step state and acknowledgement gate. |
| WiFiGuard/Sources/Permissions/PermissionPresentation.swift | App-owned permission presentation state. |
| WiFiGuard/Sources/Permissions/LocationPermissionService.swift | Core Location boundary. |
| WiFiGuard/Sources/Permissions/NotificationPermissionService.swift | UserNotifications boundary. |
| WiFiGuard/Sources/Onboarding/OnboardingContainerView.swift | Navigation, progress, accessibility. |
| WiFiGuard/Sources/Onboarding/OnboardingStepViews.swift | Six native SwiftUI pages and permission card. |
| WiFiGuard/Sources/ReadyShellView.swift | Safe post-onboarding shell. |
| WiFiGuardTests/FirstLaunchStateTests.swift | Pure model tests. |
| WiFiGuardTests/AppStateStoreTests.swift | Store, fake services, and persistence tests. |
| WiFiGuardTests/PermissionPresentationTests.swift | Framework-status mapping tests. |
| WiFiGuardUITests/FirstLaunchFlowUITests.swift | Launch and acknowledgement-gate smoke tests. |
| scripts/verify.sh | Generation, build, tests, and no-network boundary scan. |
| .gitignore | Generated-output exclusions. |

## Task 1: Bootstrap the Tuist app

**Files:**

- Create: Project.swift, Tuist/Package.swift, WiFiGuard/**, WiFiGuardTests/**, WiFiGuardUITests/**, scripts/verify.sh
- Modify: .gitignore

**Consumes:** Issue #9 identity and allowed paths.

**Produces:** Tuist schemes WiFiGuard, WiFiGuardTests, and WiFiGuardUITests.

- [ ] **Step 1: Check the empty product boundary**

Run:

~~~bash
git status --short --branch
tuist version
xcodebuild -version
test ! -e Project.swift
~~~

Expected: current branch is codex/WG-0003-first-launch-authorization, Tuist and Xcode are installed, and no manifest is overwritten.

- [ ] **Step 2: Generate only through the bootstrap skill**

Run:

~~~bash
python3 /Users/bashxu/.codex/skills/tuist-apple-bootstrap/scripts/bootstrap_tuist_apple.py \
  --project-name WiFiGuard \
  --platform macOS \
  --bundle-id-prefix com.bashneverdie \
  --deployment-target 26.0 \
  --target-dir /Users/bashxu/Documents/GitHub/WiFiGuard-for-Mac \
  --update-bmad never
~~~

Expected: the script creates only Issue #9 allowed paths; generated Xcode artifacts stay ignored.

- [ ] **Step 3: Write the identity test before aligning implementation**

Create WiFiGuardTests/ProductIdentityTests.swift:

~~~swift
import Testing
@testable import WiFiGuard

struct ProductIdentityTests {
    @Test func exposesTheApprovedBundleIdentifier() {
        #expect(ProductIdentity.bundleIdentifier == "com.bashneverdie.WiFiGuard")
    }
}
~~~

Run:

~~~bash
XDG_STATE_HOME=/tmp/wifiguard-tuist tuist generate --no-open
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests -destination 'platform=macOS'
~~~

Expected: red if the generated identity differs or the type is unavailable.

- [ ] **Step 4: Align the manifest and identity**

Set the app target bundle ID and use this source:

~~~swift
enum ProductIdentity {
    static let bundleIdentifier = "com.bashneverdie.WiFiGuard"
}
~~~

Add exactly these privacy descriptions through the Project.swift Info.plist extension:

~~~swift
"NSLocationUsageDescription": "用于在您明确允许后识别当前 Wi-Fi；不会记录您的物理位置。",
"NSLocationWhenInUseUsageDescription": "用于在您明确允许后识别当前 Wi-Fi；不会记录您的物理位置。"
~~~

Do not add NSLocalNetworkUsageDescription, NSBonjourServices, or a networking entitlement.

- [ ] **Step 5: Prove the scaffold green**

Run:

~~~bash
XDG_STATE_HOME=/tmp/wifiguard-tuist tuist generate --no-open
xcodebuild build -scheme WiFiGuard -destination 'platform=macOS'
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests -destination 'platform=macOS'
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardUITests -destination 'platform=macOS'
~~~

Expected: each command exits 0.

- [ ] **Step 6: Commit the verified scaffold**

~~~bash
git add Project.swift Tuist WiFiGuard WiFiGuardTests WiFiGuardUITests scripts/verify.sh .gitignore
git commit -m "feat: bootstrap Tuist macOS app"
~~~

## Task 2: Implement pure first-launch state

**Files:**

- Create: WiFiGuard/Sources/Onboarding/FirstLaunchState.swift
- Create: WiFiGuard/Sources/Permissions/PermissionPresentation.swift
- Create: WiFiGuardTests/FirstLaunchStateTests.swift

**Consumes:** Task 1 test target.

**Produces:** OnboardingStep, DefaultMode, PermissionPresentation, and FirstLaunchState.

- [ ] **Step 1: Write the failing state tests**

~~~swift
import Testing
@testable import WiFiGuard

struct FirstLaunchStateTests {
    @Test func startsAtWelcomeAndHasSixSteps() {
        var state = FirstLaunchState()
        #expect(state.step == .welcome)
        state.advance()
        #expect(state.step == .safetyBoundary)
        #expect(OnboardingStep.allCases.count == 6)
    }

    @Test func acknowledgementBlocksProgression() {
        var state = FirstLaunchState(step: .safetyBoundary)
        #expect(!state.canAdvance)
        state.acknowledgedSafeUse = true
        #expect(state.canAdvance)
    }

    @Test func localNetworkIsDeferredWithoutRequestingIt() {
        let state = FirstLaunchState(step: .localNetwork)
        #expect(state.localNetworkPermission == .deferred)
    }
}
~~~

- [ ] **Step 2: Observe red**

~~~bash
XDG_STATE_HOME=/tmp/wifiguard-tuist tuist generate --no-open
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests/FirstLaunchStateTests -destination 'platform=macOS'
~~~

Expected: compilation fails because the onboarding model does not yet exist.

- [ ] **Step 3: Implement the smallest model**

Create PermissionPresentation.swift:

~~~swift
enum PermissionPresentation: Equatable, Sendable {
    case notDetermined, granted, denied, restricted, skipped, deferred, unavailable
}
~~~

Create FirstLaunchState.swift:

~~~swift
enum OnboardingStep: Int, CaseIterable, Sendable {
    case welcome, safetyBoundary, localNetwork, wifiInformation, defaultMode, completion
}

enum DefaultMode: String, CaseIterable, Sendable {
    case dailyProtection, securityLearning
}

struct FirstLaunchState: Equatable, Sendable {
    var step: OnboardingStep = .welcome
    var acknowledgedSafeUse = false
    var localNetworkPermission: PermissionPresentation = .deferred
    var locationPermission: PermissionPresentation = .notDetermined
    var notificationPermission: PermissionPresentation = .notDetermined
    var selectedMode: DefaultMode = .dailyProtection

    var canAdvance: Bool { step != .safetyBoundary || acknowledgedSafeUse }

    mutating func advance() {
        guard canAdvance, let next = OnboardingStep(rawValue: step.rawValue + 1) else { return }
        step = next
    }

    mutating func goBack() {
        guard let previous = OnboardingStep(rawValue: step.rawValue - 1) else { return }
        step = previous
    }
}
~~~

- [ ] **Step 4: Add skip and selection regression**

Add this test and rerun the focused target:

~~~swift
@Test func retainsSkippedStateAndSelectedMode() {
    var state = FirstLaunchState(step: .wifiInformation)
    state.locationPermission = .skipped
    state.selectedMode = .securityLearning
    #expect(state.locationPermission == .skipped)
    #expect(state.selectedMode == .securityLearning)
}
~~~

Expected: focused tests exit 0.

- [ ] **Step 5: Commit**

~~~bash
git add WiFiGuard/Sources/Onboarding/FirstLaunchState.swift WiFiGuard/Sources/Permissions/PermissionPresentation.swift WiFiGuardTests/FirstLaunchStateTests.swift
git commit -m "feat: add first-launch state model"
~~~

## Task 3: Add permission adapters and app store

**Files:**

- Create: WiFiGuard/Sources/Permissions/LocationPermissionService.swift
- Create: WiFiGuard/Sources/Permissions/NotificationPermissionService.swift
- Create: WiFiGuard/Sources/AppStateStore.swift
- Create: WiFiGuardTests/PermissionPresentationTests.swift
- Create: WiFiGuardTests/AppStateStoreTests.swift

**Consumes:** Task 2 model.

**Produces:** explicit user-action permission services and AppStateStore.

- [ ] **Step 1: Write failing adapter and store tests**

~~~swift
import Testing
@testable import WiFiGuard

struct PermissionPresentationTests {
    @Test func mapsLocationStatesHonestly() {
        #expect(LocationPermissionService.presentation(for: .notDetermined) == .notDetermined)
        #expect(LocationPermissionService.presentation(for: .denied) == .denied)
        #expect(LocationPermissionService.presentation(for: .restricted) == .restricted)
    }

    @Test func mapsNotificationStatesWithoutRequesting() {
        #expect(NotificationPermissionService.presentation(for: .notDetermined) == .notDetermined)
        #expect(NotificationPermissionService.presentation(for: .denied) == .denied)
    }
}
~~~

~~~swift
@MainActor
@Test func skipsDoNotBlockCompletion() {
    let store = AppStateStore(
        locationService: StaticLocationPermissionService(presentation: .skipped),
        notificationService: StaticNotificationPermissionService(presentation: .skipped),
        preferences: InMemoryPreferences()
    )
    store.skipLocationPermission()
    store.skipNotificationPermission()
    #expect(store.state.locationPermission == .skipped)
    #expect(store.state.notificationPermission == .skipped)
}
~~~

- [ ] **Step 2: Observe red**

~~~bash
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests/PermissionPresentationTests -destination 'platform=macOS'
~~~

Expected: missing service/store symbols fail compilation.

- [ ] **Step 3: Implement the protocol boundaries and live adapters**

Use these interfaces:

~~~swift
protocol LocationPermissionServicing: Sendable {
    func currentPresentation() async -> PermissionPresentation
    func requestAuthorization() async -> PermissionPresentation
}

protocol NotificationPermissionServicing: Sendable {
    func currentPresentation() async -> PermissionPresentation
    func requestAuthorization() async -> PermissionPresentation
}
~~~

LocationPermissionService owns CLLocationManager, maps authorization status, and calls requestWhenInUseAuthorization() only from requestAuthorization(). NotificationPermissionService reads notificationSettings and requests only [.alert, .sound] from requestAuthorization(). Neither source imports Network or exposes a network operation.

- [ ] **Step 4: Implement state store, fakes, and completion preference**

Use this store surface:

~~~swift
@MainActor @Observable
final class AppStateStore {
    private(set) var state: FirstLaunchState
    private(set) var didCompleteOnboarding: Bool
    init(locationService: any LocationPermissionServicing, notificationService: any NotificationPermissionServicing, preferences: any OnboardingPreferences)
    func requestLocationPermission() async
    func skipLocationPermission()
    func requestNotificationPermission() async
    func skipNotificationPermission()
    func completeOnboarding()
}
~~~

Define OnboardingPreferences with bool(forKey:) and set(_:forKey:). Use UserDefaults in production and InMemoryPreferences in tests. Honor -UITestResetOnboarding only by clearing the one completion key before root selection.

Put these deterministic test-only implementations in AppStateStoreTests.swift before the test methods:

~~~swift
final class InMemoryPreferences: OnboardingPreferences {
    private var values: [String: Bool] = [:]
    func bool(forKey key: String) -> Bool { values[key, default: false] }
    func set(_ value: Bool, forKey key: String) { values[key] = value }
}

struct StaticLocationPermissionService: LocationPermissionServicing {
    let presentation: PermissionPresentation
    func currentPresentation() async -> PermissionPresentation { presentation }
    func requestAuthorization() async -> PermissionPresentation { presentation }
}

struct StaticNotificationPermissionService: NotificationPermissionServicing {
    let presentation: PermissionPresentation
    func currentPresentation() async -> PermissionPresentation { presentation }
    func requestAuthorization() async -> PermissionPresentation { presentation }
}
~~~

- [ ] **Step 5: Prove focused and full units green**

~~~bash
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests/PermissionPresentationTests -destination 'platform=macOS'
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests/AppStateStoreTests -destination 'platform=macOS'
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests -destination 'platform=macOS'
~~~

Expected: all commands exit 0 and cover denied, restricted, skipped, deferred, and completion persistence.

- [ ] **Step 6: Commit**

~~~bash
git add WiFiGuard/Sources/AppStateStore.swift WiFiGuard/Sources/Permissions WiFiGuardTests/PermissionPresentationTests.swift WiFiGuardTests/AppStateStoreTests.swift
git commit -m "feat: add explicit permission state handling"
~~~

## Task 4: Render native onboarding and ready shell

**Files:**

- Create: WiFiGuard/Sources/Onboarding/OnboardingContainerView.swift
- Create: WiFiGuard/Sources/Onboarding/OnboardingStepViews.swift
- Create: WiFiGuard/Sources/ReadyShellView.swift
- Create: WiFiGuardUITests/FirstLaunchFlowUITests.swift
- Modify: WiFiGuard/Sources/WiFiGuardApp.swift
- Modify: WiFiGuard/Sources/ContentView.swift
- Modify: WiFiGuardTests/AppStateStoreTests.swift

**Consumes:** AppStateStore and Task 2 state.

**Produces:** six SwiftUI pages and a safe post-completion root.

- [ ] **Step 1: Write the failing end-to-end safety-boundary smoke test**

~~~swift
import XCTest

final class FirstLaunchFlowUITests: XCTestCase {
    func testSafetyBoundaryBlocksContinueUntilAcknowledged() {
        let app = XCUIApplication()
        app.launchArguments = ["-UITestResetOnboarding"]
        app.launch()
        XCTAssertTrue(app.staticTexts["欢迎使用 WiFiGuard"].waitForExistence(timeout: 5))
        app.buttons["继续"].tap()
        XCTAssertTrue(app.staticTexts["看清你正在使用的网络"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["继续"].isEnabled)
        app.checkBoxes["我理解只能扫描自己拥有或获授权管理的网络。"].click()
        XCTAssertTrue(app.buttons["继续"].isEnabled)
    }
}
~~~

Run:

~~~bash
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardUITests/FirstLaunchFlowUITests -destination 'platform=macOS'
~~~

Expected: red because the scaffold does not yet render the welcome or safety-boundary controls.

- [ ] **Step 2: Implement the six focused views**

OnboardingContainerView shows a text progress label 第 n 步，共 6 步, a back control after welcome, and a native Continue control disabled when !store.state.canAdvance.

OnboardingStepViews contains exactly these user-visible anchors:

~~~text
看清你正在使用的网络
我理解只能扫描自己拥有或获授权管理的网络。
尚未请求
允许识别当前 WiFi
日常保护
安全学习
准备就绪
~~~

The local-network page has no request action. The Wi-Fi page calls requestLocationPermission() or skipLocationPermission(). Completion calls optional requestNotificationPermission(), skipNotificationPermission(), or completeOnboarding().

- [ ] **Step 3: Wire root selection**

~~~swift
@main
struct WiFiGuardApp: App {
    @State private var store = AppStateStore.live()

    var body: some Scene {
        WindowGroup {
            if store.didCompleteOnboarding {
                ReadyShellView()
            } else {
                OnboardingContainerView(store: store)
            }
        }
    }
}
~~~

ReadyShellView states that the app is 准备就绪 and no network inspection has started. It never invents SSID, BSSID, devices, gateway, scan result, or network status.

- [ ] **Step 4: Verify units green and commit**

~~~bash
XDG_STATE_HOME=/tmp/wifiguard-tuist tuist generate --no-open
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests -destination 'platform=macOS'
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardUITests/FirstLaunchFlowUITests -destination 'platform=macOS'
git add WiFiGuard/Sources WiFiGuardTests/AppStateStoreTests.swift WiFiGuardUITests/FirstLaunchFlowUITests.swift
git commit -m "feat: implement first-launch onboarding UI"
~~~

Expected: the complete unit target and the acknowledgement-gate smoke test exit 0 before commit.

## Task 5: Add no-network gate and complete UI verification

**Files:**

- Modify: scripts/verify.sh

**Consumes:** Task 4 accessible UI and acknowledgement-gate smoke test.

**Produces:** complete UI-target proof and a fail-closed source boundary scan.

- [ ] **Step 1: Verify stable accessibility and the complete UI target**

The Task 4 view must retain the checkbox label shown in the smoke test and the visible Continue label. The reset argument clears only onboarding completion. UI tests must not attempt a system permission prompt.

~~~bash
XDG_STATE_HOME=/tmp/wifiguard-tuist tuist generate --no-open
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardUITests -destination 'platform=macOS'
~~~

Expected: UI tests exit 0.

- [ ] **Step 2: Make verify.sh fail closed for prohibited capabilities**

Append this scan before success output:

~~~bash
for forbidden in 'import Network' 'NWConnection' 'NWBrowser' 'import CoreWLAN' 'CWWiFiClient' 'NWPathMonitor' 'Process('; do
  if rg -n --glob '*.swift' --fixed-strings "$forbidden" WiFiGuard; then
    echo "Forbidden first-launch capability: $forbidden" >&2
    exit 1
  fi
done
~~~

Run:

~~~bash
bash scripts/verify.sh
~~~

Expected: generation, build, unit tests, UI tests, and boundary scan exit 0.

- [ ] **Step 3: Commit**

~~~bash
git add WiFiGuardUITests scripts/verify.sh
git commit -m "test: verify first-launch safety boundary"
~~~

## Task 6: Complete Issue #9 evidence and open draft PR

**Files:**

- Modify only an already-allowed Issue #9 path if final verification finds a real defect.

**Consumes:** all prior commits and tests.

**Produces:** exact evidence and a draft PR linked to #9.

- [ ] **Step 1: Verify paths and full suite**

~~~bash
git diff --name-only origin/main...HEAD
XDG_STATE_HOME=/tmp/wifiguard-tuist tuist generate --no-open
bash scripts/verify.sh
python3 -m unittest discover -s Tests/Governance -v
python3 scripts/governance/validate_repository.py --root .
python3 -m compileall scripts Tests
git diff --check
~~~

Expected: every command exits 0; changed tracked paths are allowed by #9; pre-existing Python cache directories remain unstaged.

- [ ] **Step 2: Recheck prohibited capabilities**

~~~bash
rg -n 'import Network|NWConnection|NWBrowser|import CoreWLAN|CWWiFiClient|NWPathMonitor|NSLocalNetworkUsageDescription|NSBonjourServices|Process\(' WiFiGuard Project.swift
~~~

Expected: no matches. A match blocks the PR until removed.

- [ ] **Step 3: Push and create draft PR**

~~~bash
git push --set-upstream origin codex/WG-0003-first-launch-authorization
gh pr create --draft \
  --base main \
  --head codex/WG-0003-first-launch-authorization \
  --title "[WG-0003] Bootstrap first-launch WiFiGuard macOS app" \
  --body "Closes #9

## Product baseline
BL-v1

## Requirements
FR-001, FR-002, FR-003

## Scope
Tuist-managed macOS app, six-step first-launch authorization UI, explicit location and optional notification actions, and zero local-network operations.

## Decision
Issue #10, DECISION: A. Local-network state is 尚未请求 and deferred to a future authorized operation.

## Risk and human gate
Medium / Architecture

## Test evidence
Use the final successful local command outputs.

## Limitations
No local-network system prompt is intentionally triggered. No discovery, scan, probe, Wi-Fi lookup, or external communication exists in this batch."
~~~

- [ ] **Step 4: Verify remote handoff state**

~~~bash
gh pr view --json url,isDraft,state,statusCheckRollup,title
~~~

Expected: an open draft PR. Do not approve, mark ready, or merge it.

## Plan self-review

- FR-001 maps to the welcome, safety-boundary, limitations, data-handling, and permission-purpose UI in Task 4.
- FR-002 maps to deferred local-network state, explicit location/notification adapters, and status tests in Tasks 2, 3, and 5.
- FR-003 maps to the pure acknowledgement gate and visible disabled-control smoke test in Tasks 2 and 5.
- Tuist-only management and the zero-network-I/O boundary have generation and verification evidence in Tasks 1, 5, and 6.
- Each behavior change has an explicit red/green test step and an intentional commit.
