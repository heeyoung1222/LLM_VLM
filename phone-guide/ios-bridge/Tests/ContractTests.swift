// SPDX-License-Identifier: AGPL-3.0-or-later
// On a Mac: swiftc Sources/Command.swift Tests/ContractTests.swift -o /tmp/bridge-contract && /tmp/bridge-contract
import Foundation

@main struct ContractTests {
    static func main() throws {
        func command(_ edits: [String: Any] = [:]) throws -> BridgeCommand {
            var body: [String: Any] = ["v": 1, "frame_id": 8, "command_id": "sample",
                "expires_at": 1008.0, "action": "move", "target": [300,700], "text": "눌러 주세요"]
            body.merge(edits) { _, new in new }
            return try JSONDecoder().decode(BridgeCommand.self, from: JSONSerialization.data(withJSONObject: body))
        }
        let normal = try command().valid(now: 1000, latestFrame: 8)
        assert(normal)
        let invalidCases: [[String: Any]] = [["v":2], ["frame_id":7], ["action":"click"],
                ["target":[1]], ["target":[-1,4]], ["target":[4,1001]],
                ["expires_at":1000], ["expires_at":1016], ["command_id":""]]
        for edit in invalidCases {
            let invalid = try command(edit).valid(now:1000, latestFrame:8)
            assert(!invalid)
        }
        let waiting = try command(["action":"wait", "target":NSNull()]).valid(now:1000, latestFrame:8)
        assert(waiting)
        var estimate = PointerEstimate(widthCounts: 1000, heightCounts: 2000)
        let first = estimate.delta(to: [500,500]); assert(first.0 == 500 && first.1 == 1000)
        estimate.x += Double(first.0); estimate.y += Double(first.1)
        let second = estimate.delta(to: [1000,0]); assert(second.0 == 500 && second.1 == -1000)
        print("Contract tests passed")
    }
}
