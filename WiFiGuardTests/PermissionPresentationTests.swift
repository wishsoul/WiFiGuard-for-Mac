import CoreLocation
import Testing
import UserNotifications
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
        #expect(NotificationPermissionService.presentation(for: .authorized) == .granted)
    }

    @Test func usesHonestUserVisibleStatusLabels() {
        #expect(PermissionPresentation.deferred.displayName == "尚未请求")
        #expect(PermissionPresentation.notDetermined.displayName == "尚未决定")
        #expect(PermissionPresentation.granted.displayName == "已允许")
        #expect(PermissionPresentation.denied.displayName == "已拒绝")
        #expect(PermissionPresentation.restricted.displayName == "受系统限制")
        #expect(PermissionPresentation.skipped.displayName == "已跳过")
    }
}
