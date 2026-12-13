//
//  JustSpentUITestsLaunchTests.swift
//  JustSpentUITests
//
//  Created by Maneesh on 25/10/2025.
//

import XCTest

final class JustSpentUITestsLaunchTests: XCTestCase {

    override class var runsForEachTargetApplicationUIConfiguration: Bool {
        true
    }

    override func setUpWithError() throws {
        continueAfterFailure = false
    }

    @MainActor
    func testLaunch() throws {
        let app = XCUIApplication()
        app.launch()

        // Insert steps here to perform after app launch but before taking a screenshot,
        // such as logging into a test account or navigating somewhere in the app

        let attachment = XCTAttachment(screenshot: app.screenshot())
        attachment.name = "Launch Screen"
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}

final class TemporaryGateProofUITests: XCTestCase {
    func testDeliberateFailureProvesTheGateTurnsRed() {
        XCTFail("Temporary P0.7 proof: this failure must turn iOS CI red")
    }
}
