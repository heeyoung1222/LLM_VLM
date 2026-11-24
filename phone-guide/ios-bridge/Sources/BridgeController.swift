// SPDX-License-Identifier: AGPL-3.0-or-later
import BTHIDKit
import Combine
import Foundation

private final class NoRedirect: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse, newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}

@MainActor final class BridgeController: ObservableObject {
    let hid = HIDPeripheral(profile: MouseProfile())
    @Published var status = "연결 후 보정이 필요합니다."
    @Published var calibrated = false
    @Published var endpoint = ""
    @Published var token = ""
    @Published var widthCounts = 1000.0
    @Published var heightCounts = 2000.0
    @Published var setupComplete = false
    @Published var serverState = "서버 연결 전"
    @Published var guidanceBlocked = true
    @Published var movementState = "idle"
    @Published var bluetoothHosts = 0
    private var diagnosticCommandID = ""
    private var attemptedReports = 0
    private var queuedReports = 0
    private var rejectedReports = 0
    private var diagnosticSequence = 0
    private let diagnosticSession = UUID().uuidString
    private var estimate = PointerEstimate()
    private var polling: Task<Void, Never>?
    private var movement: Task<Void, Never>?
    private var seen: Set<String> = []
    private var latestFrame = -1
    private var calibrationTask: Task<Void, Never>?
    private var generation = 0
    private var hosts = Set<UUID>()
    private var observations = Set<AnyCancellable>()
    private let session = URLSession(configuration: .ephemeral, delegate: NoRedirect(), delegateQueue: nil)

    init() {
        endpoint = UserDefaults.standard.string(forKey:"bridge.endpoint") ?? ""
        token = BridgeSettings.token()
        widthCounts = UserDefaults.standard.object(forKey:"bridge.width") as? Double ?? 1000
        heightCounts = UserDefaults.standard.object(forKey:"bridge.height") as? Double ?? 2000
        setupComplete = UserDefaults.standard.bool(forKey:"bridge.configured") && !token.isEmpty
        hid.$subscribedCentrals.sink { [weak self] centrals in
            guard let self else { return }
            let next = Set(centrals.keys)
            if next != self.hosts {
                self.invalidate(); self.hosts = next
                self.bluetoothHosts = next.count
                self.movementState = next.count == 1 ? "needs_calibration" : "disconnected"
            }
        }.store(in: &observations)
    }
    var connected: Bool { hosts.count == 1 }
    func invalidate() {
        cancelMovement(); calibrationTask?.cancel()
        calibrated = false
        guidanceBlocked = true
        movementState = connected ? "needs_calibration" : "disconnected"
    }
    @discardableResult func saveSettings() -> Bool {
        guard let url = URL(string:endpoint), url.scheme == "https", url.host != nil,
              url.user == nil, url.password == nil, token.count >= 24,
              BridgeSettings.save(token:token) else {
            status = "HTTPS 주소와 24자 이상 연결 토큰을 확인하세요. 저장하지 못했습니다."; return false
        }
        UserDefaults.standard.set(endpoint, forKey:"bridge.endpoint")
        UserDefaults.standard.set(widthCounts, forKey:"bridge.width")
        UserDefaults.standard.set(heightCounts, forKey:"bridge.height")
        UserDefaults.standard.set(true, forKey:"bridge.configured")
        setupComplete = true; status = "설정이 저장되었습니다. 연결하고 기준 위치를 확인하세요."
        return true
    }
    func submitGoal(_ goal:String) async {
        guard goal.contains("프로필") || goal.contains("프사") else {
            status = "첫 버전은 카카오톡 프로필 사진 바꾸기만 도와드려요."; return
        }
        do {
            let data = try await api("goal", body:["goal":"카카오톡 프로필 사진 바꾸기"])
            guard let object = try JSONSerialization.jsonObject(with:data) as? [String:Any],
                  object["accepted"] as? Bool == true else { throw URLError(.badServerResponse) }
            status = "프로필 사진 바꾸기를 시작합니다. 엄마 폰 화면 공유와 보조폰 연결을 확인해 주세요."
        } catch { guidanceBlocked = true; status = "요청을 보내지 못했어요. 연결 설정을 확인해 주세요." }
    }
    func refreshStatus() async {
        do {
            let data = try await api("status")
            guard let object = try JSONSerialization.jsonObject(with:data) as? [String:Any] else { throw URLError(.badServerResponse) }
            let active = object["active"] as? Bool ?? false
            let age = object["source_age_ms"] as? Double
            serverState = !active ? "서버 안내 중지됨" : (age == nil || age! > 5000 ? "엄마 폰 화면 공유 확인 필요" : "서버 연결됨 · 화면 수신 중")
        } catch { serverState = "서버 연결 확인 실패" }
    }
    func stopRemote() async {
        stop()
        _ = try? await api("stop",body:[:])
    }
    private func api(_ path:String,body:[String:String]? = nil) async throws -> Data {
        guard let base = URL(string:endpoint), base.scheme == "https", base.host != nil,
              base.user == nil, base.password == nil, !token.isEmpty else { throw URLError(.badURL) }
        var request = URLRequest(url:base.deletingLastPathComponent().appendingPathComponent(path),timeoutInterval:4)
        request.setValue("Bearer \(token)",forHTTPHeaderField:"Authorization")
        if let body {
            request.httpMethod = "POST"; request.setValue("application/json",forHTTPHeaderField:"Content-Type")
            request.httpBody = try JSONSerialization.data(withJSONObject:body)
        }
        let (data,response) = try await session.data(for:request)
        guard let response = response as? HTTPURLResponse, response.statusCode == 200,
              response.url?.host == base.host, data.count <= 16384 else { throw URLError(.badServerResponse) }
        return data
    }
    var movementDescription: String {
        switch movementState {
        case "moving": return "포인터 이동 데이터를 보내고 있어요."
        case "queued": return "이동 데이터 전송됨 · 실제 위치는 확인이 필요해요."
        case "needs_calibration": return "왼쪽 위 기준 확인이 필요해요."
        case "disconnected": return "Bluetooth 포인터 연결을 확인해 주세요."
        case "server_error": return "안내 서버 연결을 확인해 주세요."
        case "expired": return "안내 시간이 지나 이동을 멈췄어요."
        case "cancelled": return "이동이 중단됐어요."
        case "stopped": return "안내가 중지됐어요."
        case "manual": return "수동으로 포인터를 옮기는 중이에요."
        default: return "새 안내를 기다리고 있어요."
        }
    }
    private func reportDiagnostics() async {
        diagnosticSequence += 1
        let snapshot: [String: Any] = [
            "version": "0.2", "session_id": diagnosticSession, "sequence": diagnosticSequence,
            "connected": connected, "calibrated": calibrated, "host_count": hosts.count,
            "phase": movementState, "command_id": diagnosticCommandID,
            "attempted_reports": attemptedReports, "queued_reports": queuedReports,
            "rejected_reports": rejectedReports
        ]
        _ = try? await api("bridge-status", body: snapshot)
    }
    private func cancelMovement() {
        generation += 1; movement?.cancel()
        if movementState == "moving" { movementState = "cancelled" }
    }
    func stop() {
        polling?.cancel(); polling = nil; invalidate()
        movementState = "stopped"
        status = "중지됨 · 다시 보정하세요."
    }
    func start() {
        stop()
        guard let url = URL(string: endpoint), url.scheme == "https", url.host != nil,
              url.user == nil, url.password == nil, !token.isEmpty else {
            status = "유효한 HTTPS 주소와 연결 토큰을 입력하세요."; return
        }
        seen.removeAll(); latestFrame = -1
        serverState = "서버 연결 확인 중"
        let auth = token
        polling = Task { [weak self] in
            while !Task.isCancelled {
                guard let self else { return }
                do {
                    var request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 4)
                    request.setValue("Bearer \(auth)", forHTTPHeaderField: "Authorization")
                    let (data, response) = try await self.session.data(for: request)
                    try Task.checkCancellation()
                    self.serverState = "서버 응답 수신 중"
                    guard let response = response as? HTTPURLResponse,
                          response.url?.scheme == "https", response.url?.host == url.host else {
                        throw URLError(.badServerResponse)
                    }
                    if response.statusCode == 204 {
                        self.cancelMovement(); self.guidanceBlocked = true
                        self.status = "안내를 기다리고 있어요. 남아 있는 포인터는 지금 누르라는 뜻이 아니에요."
                    }
                    else {
                        guard response.statusCode == 200, data.count <= 16384 else { throw URLError(.badServerResponse) }
                        let command = try JSONDecoder().decode(BridgeCommand.self, from: data)
                        self.accept(command)
                        if self.seen.contains(command.commandID) {
                            var ack = URLRequest(url: url.deletingLastPathComponent().appendingPathComponent("ack"), timeoutInterval: 2)
                            ack.httpMethod = "POST"
                            ack.setValue("Bearer \(auth)", forHTTPHeaderField: "Authorization")
                            ack.setValue("application/json", forHTTPHeaderField: "Content-Type")
                            ack.httpBody = try JSONSerialization.data(withJSONObject: ["command_id": command.commandID])
                            _ = try? await self.session.data(for: ack) // receipt only, never physical success
                        }
                    }
                } catch {
                    if Task.isCancelled { return }
                    self.invalidate(); self.movementState = "server_error"
                    self.serverState = "서버 연결 실패"
                    self.status = "서버 연결 실패 · 복구 후 다시 보정하세요."
                }
                await self.reportDiagnostics()
                try? await Task.sleep(nanoseconds: 750_000_000)
            }
        }
    }
    private func accept(_ c: BridgeCommand) {
        guard c.valid(now: Date().timeIntervalSince1970, latestFrame: latestFrame) else {
            cancelMovement(); guidanceBlocked = true
            movementState = "expired"
            status = "만료되었거나 잘못된 명령을 버렸습니다. 남아 있는 포인터를 누르지 마세요."; return
        }
        guard !seen.contains(c.commandID) else { return }
        // Fail closed rather than evicting IDs and accidentally replaying an old movement.
        guard seen.count < 10000 else { stop(); return }
        diagnosticCommandID = c.commandID
        cancelMovement(); guidanceBlocked = true
        guard c.action == "move" else {
            seen.insert(c.commandID); latestFrame = c.frameID
            movementState = "idle"
            guidanceBlocked = true
            status = c.text + " 포인터 이동을 멈췄어요. 남아 있는 포인터는 누르라는 뜻이 아니에요."
            return
        }
        guard calibrated, connected, let target = c.target else {
            movementState = connected ? "needs_calibration" : "disconnected"
            status = "이동 전 보정이 필요합니다. 남아 있는 포인터를 누르지 마세요."; return
        }
        // A blocked move is not consumed: after origin confirmation a still-valid
        // command can run once, instead of silently requiring a new server command.
        seen.insert(c.commandID); latestFrame = c.frameID
        attemptedReports = 0; queuedReports = 0; rejectedReports = 0
        movementState = "moving"
        let delta = estimate.delta(to: target)
        status = "위치 표시 중이에요. 아직 누르지 말고 기다려 주세요."
        let epoch = generation
        movement = Task { [weak self] in
            guard let self else { return }
            let arrived = await self.send(dx: delta.0, dy: delta.1, until: c.expiresAt, epoch: epoch, track: true)
            guard self.generation == epoch else { return }
            if arrived {
                self.guidanceBlocked = false
                self.movementState = "queued" // CoreBluetooth acceptance, never physical cursor proof.
                self.status = c.text
            } else {
                self.guidanceBlocked = true
                self.movementState = "cancelled"
                self.status = "포인터 안내를 끝내지 못했어요. 남아 있는 포인터를 누르지 말고 다음 안내를 기다려 주세요."
            }
            await self.reportDiagnostics()
        }
    }
    // Helper manually confirms that target pointer is at the upper-left corner.
    // No blind automatic homing: saturation, acceleration and drop rates are unmeasured.
    func confirmOrigin() {
        movement?.cancel()
        guard connected, (100...10000).contains(widthCounts), (100...10000).contains(heightCounts) else {
            status = "한 대만 연결하고 보정 수치를 확인하세요."; return
        }
        generation += 1
        estimate = PointerEstimate(widthCounts: widthCounts, heightCounts: heightCounts)
        calibrated = true; movementState = "idle"
        status = "왼쪽 위 기준 확인됨 · 목표 위치는 실기 검증이 필요합니다."
    }
    func nudge(dx: Int, dy: Int) {
        invalidate()
        movementState = "manual"; diagnosticCommandID = ""
        attemptedReports = 0; queuedReports = 0; rejectedReports = 0
        let epoch = generation
        calibrationTask = Task { [weak self] in
            guard let self else { return }
            _ = await self.send(dx: dx, dy: dy, until: Date().timeIntervalSince1970 + 2, epoch: epoch)
        }
    }
    private func send(dx: Int, dy: Int, until expiry: Double, epoch: Int, track: Bool = false) async -> Bool {
        var x = dx, y = dy
        while x != 0 || y != 0 {
            guard !Task.isCancelled, generation == epoch, connected,
                  Date().timeIntervalSince1970 < expiry else { return false }
            // Small fixed-size paced counts reduce acceleration dependence, not eliminate it.
            let sx = max(-8, min(8, x)), sy = max(-8, min(8, y))
            attemptedReports += 1
            let accepted = hid.sendIfReady(1, Data([0, UInt8(bitPattern: Int8(sx)), UInt8(bitPattern: Int8(sy))]))
            if accepted {
                queuedReports += 1
                if track { estimate.x += Double(sx); estimate.y += Double(sy) }
                x -= sx; y -= sy
            } else { rejectedReports += 1 }
            do { try await Task.sleep(nanoseconds: 30_000_000) } catch { return false }
        }
        return true
    }
}
