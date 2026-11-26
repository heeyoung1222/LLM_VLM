import XCTest
@testable import PhoneGuideCapture

final class GuidanceModeTests: XCTestCase {
    @MainActor func testLiveModeClearsTestCardAndTimerCannotRestoreIt() async throws {
        let controller = PiPGuidanceController()
        controller.prepareDisplayTest()
        XCTAssertNotNil(controller.referenceCard)
        controller.beginLiveGuidance()
        XCTAssertNil(controller.referenceCard)
        try await Task.sleep(nanoseconds: 1_200_000_000)
        XCTAssertNil(controller.referenceCard, "The 1 Hz timer must not redraw a test card in live mode")
        controller.endLiveGuidance()
        XCTAssertNil(controller.referenceCard)
        controller.prepareDisplayTest()
        XCTAssertNotNil(controller.referenceCard, "Offline diagnostics must remain available")
        controller.stop()
    }
}
