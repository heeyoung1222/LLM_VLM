import XCTest
@testable import PhoneGuideCapture

final class SharedRelaySettingsTests: XCTestCase {
    func testOriginAcceptsHTTPSOnly() throws {
        XCTAssertEqual(try SharedRelaySettings.validatedBaseURL("https://relay.example:8443").host, "relay.example")
        XCTAssertEqual(try SharedRelaySettings.validatedBaseURL("https://relay.example/").path, "/")
    }

    func testRejectsCredentialsPathsQueriesAndWhitespace() {
        for value in ["http://relay.example", "https://u:p@relay.example", "https://relay.example/frame",
                      "https://relay.example/?token=x", "https://relay.example/#x", " https://relay.example", "https://"] {
            XCTAssertThrowsError(try SharedRelaySettings.validatedBaseURL(value), value)
        }
    }

    func testCanonicalAndAltStoreMappedGroup() throws {
        XCTAssertEqual(try SharedRelaySettings.resolvedGroupID([:]), SharedRelaySettings.canonicalGroup)
        for group in [SharedRelaySettings.canonicalGroup, SharedRelaySettings.canonicalGroup + ".ABCDE12345"] {
            XCTAssertEqual(try SharedRelaySettings.resolvedGroupID(["ALTAppGroups": [group]]), group)
        }
    }

    func testRejectsAmbiguousOrForeignGroups() {
        let invalid: [Any] = [[String](), ["group.other"], [SharedRelaySettings.canonicalGroup, SharedRelaySettings.canonicalGroup],
                           [SharedRelaySettings.canonicalGroup + ".bad"], "group.other"]
        for value in invalid {
            XCTAssertThrowsError(try SharedRelaySettings.resolvedGroupID(["ALTAppGroups": value]))
        }
    }
    func testBundledConfigurationDoesNotResolveContainerIdentity() throws {
        let host: [String: Any] = ["ALTAppGroups": [SharedRelaySettings.canonicalGroup + ".ABCDE12345"]]
        let extensionInfo: [String: Any] = ["ALTAppGroups": ["group.unrelated"],
                                           "RelayFrameURL": "https://relay.example/frame"]
        XCTAssertEqual(try SharedRelaySettings.resolvedGroupID(host), SharedRelaySettings.canonicalGroup + ".ABCDE12345")
        XCTAssertEqual(try SharedRelaySettings.bundledBaseURL(info: extensionInfo).host, "relay.example")
        XCTAssertThrowsError(try SharedRelaySettings.bundledBaseURL(info: host))
        XCTAssertThrowsError(try SharedRelaySettings.resolvedGroupID(extensionInfo))
    }
}
