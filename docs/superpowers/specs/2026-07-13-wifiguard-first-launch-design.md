# WiFiGuard first-launch authorization design

**Issue:** #9 — Bootstrap Tuist macOS App and first-run authorization
**Baseline:** BL-v1
**Requirements:** FR-001, FR-002, FR-003
**Decision:** Issue #10, `DECISION: A`
**Risk / human gate:** Medium / Architecture

## Purpose and scope

This batch creates the first runnable WiFiGuard macOS application. It presents
the six-step first-launch experience and establishes the user-visible safety and
permission state before any later network feature exists. The project is managed
only by Tuist; generated Xcode project and workspace files are build output and
are never edited or committed.

The batch is deliberately a zero-network-I/O application. It does not import or
use device discovery, Bonjour, Network.framework connections, probing, scanning,
CoreWLAN scanning, raw sockets, helpers, extensions, external executables,
telemetry, cloud services, or data uploads.

## Chosen approach

Three approaches were considered:

1. **State-driven native onboarding (chosen).** A small, testable Swift domain
   model owns the six steps and permission presentation. SwiftUI renders it, and
   narrow live adapters request only user-selected Core Location and notification
   permissions. This keeps policy logic independent of platform APIs and makes
   the boundary easy to test.
2. **A static SwiftUI walkthrough.** This is quicker to draw but cannot honestly
   model skipped, denied, or granted states and would need a structural rewrite
   before later capability work.
3. **A local-network probe to trigger the system sheet.** This conflicts with
   Issue #9 and Decision #10 A because macOS has no standalone local-network
   request API. It would introduce unauthorized network traffic.

## User flow

`OnboardingStep` has exactly six values and the UI shows progress for the active
step:

1. **Welcome** explains WiFiGuard's future ability to inspect the current Wi-Fi
   environment, the Mac, and user-authorized networks; it also names the limits:
   no password cracking, disconnect attacks, spoofing, exploitation, or scanning
   of other users on public Wi-Fi.
2. **Safety boundary** compares public-network restrictions with a user-owned or
   authorized family/laboratory network. The acknowledgement “我理解只能扫描自己
   拥有或获授权管理的网络。” is required. The Continue control is disabled until it
   is checked.
3. **Local-network information** displays the honest status **尚未请求**. It explains
   that macOS will request the permission only when a future user-initiated,
   Policy-Gateway-authorized family/laboratory operation actually needs local
   networking. This screen has no button or code path that makes a network
   operation.
4. **Wi-Fi information permission** explains that macOS may require location
   access to identify the current Wi-Fi and that physical location is not
   collected. The user may request Core Location explicitly or skip. The card
   shows the applicable current state.
5. **Default use mode** lets the user choose 日常保护 or 安全学习. Reaching this page
   is impossible until the safety acknowledgement is set, so a later
   family/laboratory capability cannot be selected without the commitment. The
   choice is explanatory only; no scan starts.
6. **Complete** summarizes the selected mode and any permission choices. It
   offers an optional notification request, or a skip action. The primary action
   completes onboarding and shows a safe “准备就绪” shell rather than inventing a
   Wi-Fi name, scan result, or network state.

The user can move backwards without losing selections. A successful completion
stores only `didCompleteOnboarding` in app preferences so normal relaunches show
the safe ready shell; launch tests may reset that local flag. This batch does
not store a network identifier, its hash, an authorization timestamp, scan
scope, or any network evidence. Those facts depend on a future authorized
network-context feature and are not fabricated here.

## Components and data flow

```text
WiFiGuardApp
  -> AppStateStore
      -> FirstLaunchState
          -> OnboardingStep + acknowledgement + selected mode
          -> PermissionPresentation states
      -> LocationPermissionServicing (live or test double)
      -> NotificationPermissionServicing (live or test double)
  -> OnboardingContainerView
      -> WelcomeView / SafetyBoundaryView / LocalNetworkView
      -> WiFiPermissionView / ModeView / CompletionView
  -> ReadyShellView
```

`FirstLaunchState` is the single source of truth for UI transitions. It models
permissions as presentation data, not booleans: `notDetermined`, `granted`,
`denied`, `restricted`, `skipped`, `deferred`, and `unavailable` where
applicable. `deferred` is reserved for local-network access and is never passed
to an API adapter.

`LocationPermissionServicing` exposes a current status and an explicit request
operation. Its live implementation is the only location framework boundary.
`NotificationPermissionServicing` similarly reads settings and requests
authorization only after the optional user action. Test doubles make both paths
deterministic. Neither protocol has a networking operation.

`AppStateStore` maps asynchronous adapter results back to main-actor state and
converts unavailable or failed requests into an honest, actionable presentation
instead of reporting a false grant. UI views receive intents and display state;
they never call privacy frameworks directly.

## Platform configuration

Tuist creates a macOS 26.0, Swift 6, SwiftUI application with bundle identifier
`com.bashneverdie.WiFiGuard`, plus unit and UI-test targets. The Info.plist
configuration contains a precise location usage explanation for the explicit
Wi-Fi-information action. No local-network usage declaration or Bonjour service
list is added in this batch because the application has no local-network
operation.

## Error handling and accessibility

Permission adapter failures and unsupported status reads remain inside the card
as plain-language, non-blocking state. Users can skip optional permission steps
and finish the flow. A denied or restricted permission never unlocks network
work; it only changes the explanation and retry affordance where macOS allows
one. Every actionable control has a label, progress is exposed as text, and the
blocked acknowledgement uses the native disabled-control appearance rather than
an unexplained error.

## Tests and verification

Unit tests cover the initial six-step state, forward/back navigation, the
acknowledgement gate, local-network deferred presentation, location and
notification status mappings, skip behavior, selected-mode persistence, and
completion persistence. UI tests launch with onboarding reset, verify the first
screen is visible, and prove that the safety-boundary Continue control is
disabled until acknowledgement.

The completion chain is: Tuist generation, macOS build, focused and full unit
tests, UI launch smoke test, the generated `scripts/verify.sh`, repository
governance validation, Python compilation, and `git diff --check`. The PR will
remain a draft and will state the local-network limitation and the Architecture
human gate.

## Explicit non-goals

This design does not implement device discovery, scans, probes, Wi-Fi retrieval,
network authorization records, any real network identification, privileged
processes, persistence beyond onboarding completion, telemetry, or cloud data.
Future work must use a new ready Issue and enforce the current security boundary
before introducing those capabilities.
