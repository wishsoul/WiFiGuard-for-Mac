import Testing
@testable import WiFiGuard

struct OnboardingCopyTests {
    @Test func safetyPageUsesTheCanonicalAcknowledgementMessage() {
        #expect(OnboardingCopy.title(for: .safetyBoundary) == "看清你正在使用的网络")
        #expect(OnboardingCopy.safeUseAcknowledgement == "我理解只能扫描自己拥有或获授权管理的网络。")
    }

    @Test func localNetworkCopyRemainsExplicitlyDeferred() {
        #expect(OnboardingCopy.localNetworkStatus == "尚未请求")
    }
}
