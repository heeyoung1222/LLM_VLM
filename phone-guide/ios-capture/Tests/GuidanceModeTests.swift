import XCTest
import AVFoundation
@testable import PhoneGuideCapture

final class GuidanceModeTests: XCTestCase {
    @MainActor func testPresentationCaptureAppliesToActualLayerAndLocksUntilEnd() {
        let controller = PiPGuidanceController()
        let layer = controller.sourceView.layer as! AVSampleBufferDisplayLayer
        XCTAssertFalse(controller.presentationCaptureEnabled)
        controller.beginLiveGuidance()
        XCTAssertTrue(layer.preventsCapture)
        controller.setPresentationCapture(true)
        XCTAssertFalse(controller.presentationCaptureEnabled, "Running live session must reject changes even before PiP opens")
        controller.endLiveGuidance()
        controller.setPresentationCapture(true)
        controller.beginLiveGuidance()
        XCTAssertFalse(layer.preventsCapture)
        controller.setPresentationCapture(false)
        controller.setProtection(true)
        XCTAssertTrue(controller.presentationCaptureEnabled)
        XCTAssertFalse(layer.preventsCapture)
        controller.endLiveGuidance()
        controller.setPresentationCapture(false)
        controller.beginLiveGuidance()
        XCTAssertTrue(layer.preventsCapture)
        controller.endLiveGuidance()
    }

    @MainActor func testDiagnosticProtectionDoesNotEnablePresentationCapture() {
        let controller = PiPGuidanceController()
        let layer = controller.sourceView.layer as! AVSampleBufferDisplayLayer
        controller.prepareDisplayTest()
        controller.setProtection(false)
        XCTAssertFalse(layer.preventsCapture)
        XCTAssertFalse(controller.presentationCaptureEnabled)
        controller.beginLiveGuidance()
        XCTAssertTrue(layer.preventsCapture)
        controller.endLiveGuidance()
    }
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
