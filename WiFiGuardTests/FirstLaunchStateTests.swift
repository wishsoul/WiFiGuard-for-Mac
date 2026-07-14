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

    @Test func goesBackOneStepWithoutGoingBeforeWelcome() {
        var state = FirstLaunchState(step: .localNetwork)

        state.goBack()
        #expect(state.step == .safetyBoundary)

        state = FirstLaunchState()
        state.goBack()
        #expect(state.step == .welcome)
    }

    @Test func localNetworkIsDeferredWithoutRequestingIt() {
        let state = FirstLaunchState(step: .localNetwork)

        #expect(state.localNetworkPermission == .deferred)
    }

    @Test func retainsSkippedStateAndSelectedMode() {
        var state = FirstLaunchState(step: .wifiInformation)
        state.locationPermission = .skipped
        state.selectedMode = .securityLearning

        #expect(state.locationPermission == .skipped)
        #expect(state.selectedMode == .securityLearning)
    }
}
