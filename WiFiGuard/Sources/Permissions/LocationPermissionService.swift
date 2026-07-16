import CoreLocation

@MainActor
protocol LocationPermissionServicing: Sendable {
    func currentPresentation() async -> PermissionPresentation
    func requestAuthorization() async -> PermissionPresentation
}

@MainActor
final class LocationPermissionService: NSObject, CLLocationManagerDelegate, LocationPermissionServicing {
    private let manager = CLLocationManager()
    private var authorizationContinuation: CheckedContinuation<PermissionPresentation, Never>?

    override init() {
        super.init()
        manager.delegate = self
    }

    func currentPresentation() async -> PermissionPresentation {
        Self.presentation(for: manager.authorizationStatus)
    }

    func requestAuthorization() async -> PermissionPresentation {
        let presentation = Self.presentation(for: manager.authorizationStatus)
        guard presentation == .notDetermined else {
            return presentation
        }

        return await withCheckedContinuation { continuation in
            authorizationContinuation = continuation
            manager.requestWhenInUseAuthorization()
        }
    }

    nonisolated func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        let presentation = Self.presentation(for: manager.authorizationStatus)

        Task { @MainActor [weak self] in
            self?.finishAuthorizationRequest(with: presentation)
        }
    }

    private func finishAuthorizationRequest(with presentation: PermissionPresentation) {
        guard let authorizationContinuation else {
            return
        }

        self.authorizationContinuation = nil
        authorizationContinuation.resume(returning: presentation)
    }

    nonisolated static func presentation(for status: CLAuthorizationStatus) -> PermissionPresentation {
        switch status {
        case .notDetermined:
            .notDetermined
        case .denied:
            .denied
        case .restricted:
            .restricted
        case .authorizedAlways, .authorizedWhenInUse:
            .granted
        @unknown default:
            .unavailable
        }
    }
}
