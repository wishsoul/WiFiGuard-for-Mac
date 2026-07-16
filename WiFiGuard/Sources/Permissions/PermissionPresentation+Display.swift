extension PermissionPresentation {
    var displayName: String {
        switch self {
        case .notDetermined:
            "尚未决定"
        case .granted:
            "已允许"
        case .denied:
            "已拒绝"
        case .restricted:
            "受系统限制"
        case .skipped:
            "已跳过"
        case .deferred:
            "尚未请求"
        case .unavailable:
            "当前不可用"
        }
    }
}
