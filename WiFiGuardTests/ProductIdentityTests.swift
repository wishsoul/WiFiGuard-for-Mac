import Testing
@testable import WiFiGuard

@Test func productIdentityKeepsProjectNameAndPositioning() {
    #expect(ProductIdentity.repositoryName == "WiFiGuard")
    #expect(ProductIdentity.productName == "WiFiGuard")
    #expect(ProductIdentity.positioning == "Native macOS app scaffolded with Tuist")
}

@Test func productIdentityUsesTheApprovedBundleIdentifier() {
    #expect(ProductIdentity.bundleIdentifier == "com.bashneverdie.WiFiGuard")
}
