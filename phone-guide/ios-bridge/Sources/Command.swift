// SPDX-License-Identifier: AGPL-3.0-or-later
import Foundation

struct BridgeCommand: Decodable {
    let version: Int
    let frameID: Int
    let commandID: String
    let expiresAt: Double
    let action: String
    let target: [Int]?
    let text: String
    enum CodingKeys: String, CodingKey {
        case action, target, text
        case version = "v"
        case frameID = "frame_id", commandID = "command_id", expiresAt = "expires_at"
    }
    func valid(now: Double, latestFrame: Int) -> Bool {
        version == 1 && frameID >= 0 && frameID >= latestFrame &&
        !commandID.isEmpty && commandID.count <= 128 && text.count <= 1000 &&
        expiresAt.isFinite && expiresAt > now && expiresAt <= now + 15 &&
        ["move", "clear", "wait"].contains(action) &&
        (action != "move" || (target?.count == 2 && target!.allSatisfy { (0...1000).contains($0) }))
    }
}

// Relative counts must be measured with the target's pointer speed fixed.
// A target tap, orientation change, reconnect or manual pointer movement invalidates this estimate.
struct PointerEstimate {
    var x = 0.0, y = 0.0
    var widthCounts = 1000.0, heightCounts = 2000.0
    func delta(to target: [Int]) -> (Int, Int) {
        let nx = Double(target[0]) / 1000 * widthCounts
        let ny = Double(target[1]) / 1000 * heightCounts
        let result = (Int((nx - x).rounded()), Int((ny - y).rounded()))
        return result
    }
}
