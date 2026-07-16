import XCTest

final class FirstLaunchFlowUITests: XCTestCase {
    func testSafetyBoundaryBlocksContinueUntilAcknowledged() {
        let app = XCUIApplication()
        app.launchArguments = ["-UITestResetOnboarding"]
        app.launch()

        XCTAssertTrue(app.staticTexts["欢迎使用 WiFiGuard"].waitForExistence(timeout: 5))
        app.buttons["继续"].tap()
        XCTAssertTrue(app.staticTexts["看清你正在使用的网络"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["继续"].isEnabled)

        app.checkBoxes["我理解只能扫描自己拥有或获授权管理的网络。"].click()
        XCTAssertTrue(app.buttons["继续"].isEnabled)
    }
}
