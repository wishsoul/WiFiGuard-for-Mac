import Testing
@testable import WiFiGuard

final class InMemoryPreferences: OnboardingPreferences {
    private var values: [String: Bool] = [:]

    func bool(forKey key: String) -> Bool {
        values[key, default: false]
    }

    func set(_ value: Bool, forKey key: String) {
        values[key] = value
    }
}

struct StaticLocationPermissionService: LocationPermissionServicing {
    let presentation: PermissionPresentation

    func currentPresentation() async -> PermissionPresentation {
        presentation
    }

    func requestAuthorization() async -> PermissionPresentation {
        presentation
    }
}

struct StaticNotificationPermissionService: NotificationPermissionServicing {
    let presentation: PermissionPresentation

    func currentPresentation() async -> PermissionPresentation {
        presentation
    }

    func requestAuthorization() async -> PermissionPresentation {
        presentation
    }
}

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

@MainActor
@Test func permissionRequestsReflectTheirReturnedState() async {
    let store = AppStateStore(
        locationService: StaticLocationPermissionService(presentation: .denied),
        notificationService: StaticNotificationPermissionService(presentation: .restricted),
        preferences: InMemoryPreferences()
    )

    await store.requestLocationPermission()
    await store.requestNotificationPermission()

    #expect(store.state.locationPermission == .denied)
    #expect(store.state.notificationPermission == .restricted)
}

@MainActor
@Test func completionPersistsOnlyTheOnboardingMarker() {
    let preferences = InMemoryPreferences()
    let store = AppStateStore(
        locationService: StaticLocationPermissionService(presentation: .notDetermined),
        notificationService: StaticNotificationPermissionService(presentation: .notDetermined),
        preferences: preferences
    )

    store.completeOnboarding()

    #expect(store.didCompleteOnboarding)
    #expect(preferences.bool(forKey: AppStateStore.onboardingCompletionKey))
}

@MainActor
@Test func onboardingIntentsRespectTheSafetyGateAndSelectedMode() {
    let store = AppStateStore(
        locationService: StaticLocationPermissionService(presentation: .notDetermined),
        notificationService: StaticNotificationPermissionService(presentation: .notDetermined),
        preferences: InMemoryPreferences()
    )

    store.advanceOnboarding()
    #expect(store.state.step == .safetyBoundary)

    store.advanceOnboarding()
    #expect(store.state.step == .safetyBoundary)

    store.setSafeUseAcknowledged(true)
    store.advanceOnboarding()
    store.selectDefaultMode(.securityLearning)

    #expect(store.state.step == .localNetwork)
    #expect(store.state.selectedMode == .securityLearning)
}
