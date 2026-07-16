enum OnboardingCopy {
    static let welcomeTitle = "欢迎使用 WiFiGuard"
    static let safeUseAcknowledgement = "我理解只能扫描自己拥有或获授权管理的网络。"
    static let localNetworkStatus = "尚未请求"

    static func title(for step: OnboardingStep) -> String {
        switch step {
        case .welcome:
            welcomeTitle
        case .safetyBoundary:
            "看清你正在使用的网络"
        case .localNetwork:
            "本地网络访问"
        case .wifiInformation:
            "识别当前 WiFi"
        case .defaultMode:
            "选择默认模式"
        case .completion:
            "准备就绪"
        }
    }

    static func subtitle(for step: OnboardingStep) -> String {
        switch step {
        case .welcome:
            "先了解权限、边界与数据处理方式，再开始使用。"
        case .safetyBoundary:
            "WiFiGuard 只能用于您拥有或获授权管理的家庭与实验室网络。"
        case .localNetwork:
            "当前版本不会发起本地网络操作，也不会为了显示系统提示而产生网络流量。"
        case .wifiInformation:
            "允许后，未来授权功能可用来识别当前 WiFi；不会记录您的物理位置。"
        case .defaultMode:
            "此选择只用于后续产品体验，不会立即检查或扫描任何网络。"
        case .completion:
            "首启设置已完成；尚未开始任何网络检查。"
        }
    }
}
