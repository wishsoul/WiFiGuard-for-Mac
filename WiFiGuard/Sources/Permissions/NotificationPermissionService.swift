import UserNotifications

@MainActor
protocol NotificationPermissionServicing: Sendable {
    func currentPresentation() async -> PermissionPresentation
    func requestAuthorization() async -> PermissionPresentation
}

struct NotificationPermissionService: NotificationPermissionServicing {
    func currentPresentation() async -> PermissionPresentation {
        let settings = await UNUserNotificationCenter.current().notificationSettings()
        return Self.presentation(for: settings.authorizationStatus)
    }

    func requestAuthorization() async -> PermissionPresentation {
        do {
            _ = try await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
        } catch {
            return await currentPresentation()
        }

        return await currentPresentation()
    }

    nonisolated static func presentation(for status: UNAuthorizationStatus) -> PermissionPresentation {
        switch status {
        case .notDetermined:
            .notDetermined
        case .denied:
            .denied
        case .authorized, .provisional, .ephemeral:
            .granted
        @unknown default:
            .unavailable
        }
    }
}
