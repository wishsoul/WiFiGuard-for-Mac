import Foundation
import Observation

protocol OnboardingPreferences: AnyObject {
    func bool(forKey key: String) -> Bool
    func set(_ value: Bool, forKey key: String)
}

extension UserDefaults: OnboardingPreferences {}

@MainActor
@Observable
final class AppStateStore {
    static let onboardingCompletionKey = "didCompleteOnboarding"

    private let locationService: any LocationPermissionServicing
    private let notificationService: any NotificationPermissionServicing
    private let preferences: any OnboardingPreferences

    private(set) var state: FirstLaunchState
    private(set) var didCompleteOnboarding: Bool

    init(
        locationService: any LocationPermissionServicing,
        notificationService: any NotificationPermissionServicing,
        preferences: any OnboardingPreferences
    ) {
        self.locationService = locationService
        self.notificationService = notificationService
        self.preferences = preferences
        state = FirstLaunchState()
        didCompleteOnboarding = preferences.bool(forKey: Self.onboardingCompletionKey)
    }

    static func live() -> AppStateStore {
        let preferences = UserDefaults.standard
        if ProcessInfo.processInfo.arguments.contains("-UITestResetOnboarding") {
            preferences.set(false, forKey: onboardingCompletionKey)
        }

        return AppStateStore(
            locationService: LocationPermissionService(),
            notificationService: NotificationPermissionService(),
            preferences: preferences
        )
    }

    func advanceOnboarding() {
        state.advance()
    }

    func goBackOnboarding() {
        state.goBack()
    }

    func setSafeUseAcknowledged(_ acknowledged: Bool) {
        state.acknowledgedSafeUse = acknowledged
    }

    func selectDefaultMode(_ mode: DefaultMode) {
        state.selectedMode = mode
    }

    func requestLocationPermission() async {
        state.locationPermission = await locationService.requestAuthorization()
    }

    func skipLocationPermission() {
        state.locationPermission = .skipped
    }

    func requestNotificationPermission() async {
        state.notificationPermission = await notificationService.requestAuthorization()
    }

    func skipNotificationPermission() {
        state.notificationPermission = .skipped
    }

    func completeOnboarding() {
        didCompleteOnboarding = true
        preferences.set(true, forKey: Self.onboardingCompletionKey)
    }
}
