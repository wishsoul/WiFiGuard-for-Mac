enum OnboardingStep: Int, CaseIterable, Sendable {
    case welcome
    case safetyBoundary
    case localNetwork
    case wifiInformation
    case defaultMode
    case completion
}

enum DefaultMode: String, CaseIterable, Sendable {
    case dailyProtection
    case securityLearning
}

struct FirstLaunchState: Equatable, Sendable {
    var step: OnboardingStep = .welcome
    var acknowledgedSafeUse = false
    var localNetworkPermission: PermissionPresentation = .deferred
    var locationPermission: PermissionPresentation = .notDetermined
    var notificationPermission: PermissionPresentation = .notDetermined
    var selectedMode: DefaultMode = .dailyProtection

    var canAdvance: Bool {
        step != .safetyBoundary || acknowledgedSafeUse
    }

    mutating func advance() {
        guard canAdvance, let next = OnboardingStep(rawValue: step.rawValue + 1) else {
            return
        }

        step = next
    }

    mutating func goBack() {
        guard let previous = OnboardingStep(rawValue: step.rawValue - 1) else {
            return
        }

        step = previous
    }
}
