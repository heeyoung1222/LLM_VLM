import Foundation
import CoreFoundation
import Combine
import UIKit
import OSLog

private final class CaptureNoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}

private struct CaptureRelayConnection {
    let base: URL
    let token: String
}
private enum CaptureRelayFailure: Error {
    case http(Int)
    case schema
    case ordering
}
private struct CaptureRelayPreview {
    let frameID: Int64
    let valid: Bool
    let state: String
    let jpeg: Data?
    let target: [Int]?
    let caption: String?
}

@MainActor final class CaptureRelayFeed: ObservableObject {
    @Published private(set) var status = "안내 연결 대기"
    private var task: Task<Void, Never>?
    private var stopTask: Task<Void, Never>?
    private var epoch = 0
    private var connection: CaptureRelayConnection?
    private weak var displayController: PiPGuidanceController?
    private let logger = Logger(subsystem: "org.phoneguide.capture", category: "relay")
    private let session: URLSession = {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.urlCache = nil
        configuration.httpCookieStorage = nil
        configuration.timeoutIntervalForRequest = 5
        configuration.timeoutIntervalForResource = 5
        return URLSession(configuration: configuration, delegate: CaptureNoRedirect(), delegateQueue: nil)
    }()

    func start(controller: PiPGuidanceController) {
        task?.cancel(); task = nil; epoch += 1
        let generation = epoch
        let run = UUID().uuidString
        let pendingStop = stopTask
        connection = nil
        displayController = controller
        status = "화면 안내 연결 중"
        controller.showStatus(text: status)
        record("start", run: run, generation: generation)
        guard let plugins = Bundle.main.builtInPlugInsURL,
              let bundle = Bundle(url: plugins.appendingPathComponent("PhoneGuideBroadcast.appex")),
              let credential = bundle.object(forInfoDictionaryKey: "RelaySourceToken") as? String,
              (32...512).contains(credential.count), !credential.contains("$("),
              !credential.contains("\n"), !credential.contains("\r") else {
            status = "연결 설정 확인이 필요합니다."
            controller.showStatus(text: status)
            record("failed", run: run, generation: generation, stage: "configuration", code: -1)
            return
        }
        let settings: SharedRelaySettings.Snapshot
        do { settings = try SharedRelaySettings.load(bundledConfiguration: bundle) }
        catch {
            status = "연결 설정을 읽지 못했어요. 연결 설정에서 공유 상태와 주소를 확인하세요."
            controller.showStatus(text: status)
            return
        }
        let configured = CaptureRelayConnection(base: settings.baseURL, token: credential)
        let presentationCapture = controller.presentationCaptureEnabled
        connection = configured
        task = Task { [weak self, weak controller] in
            guard let self, let controller else { return }
            // Preserve normal stop/start response ordering. A timed-out request
            // may still reach a remote server; server-side nonces would be
            // required to exclude that case. Epochs separately guard UI writes.
            if let pendingStop { await pendingStop.value }
            guard self.isCurrent(generation) else { return }
            do {
                let body = try JSONSerialization.data(withJSONObject: ["presentation_capture": presentationCapture])
                let data = try await self.request("source-session", using: configured, body: body)
                guard self.isCurrent(generation) else { return }
                let value = try Self.object(data)
                guard Self.boolean(value["accepted"]) == true,
                      Self.boolean(value["movement_enabled"]) == false else { throw CaptureRelayFailure.schema }
                if presentationCapture && Self.boolean(value["presentation_capture"]) != true {
                    throw CaptureRelayFailure.schema
                }
                self.record("session_started", run: run, generation: generation)
            } catch {
                guard self.isCurrent(generation) else { return }
                self.status = "서버 연결 실패 · 이전 안내를 누르지 마세요."
                controller.showStatus(text: self.status)
                self.recordFailure(error, stage: "source_session", run: run, generation: generation)
                return
            }
            var lastFrameID: Int64?
            while self.isCurrent(generation) {
                do {
                    let data = try await self.request("source-preview", using: configured)
                    guard self.isCurrent(generation) else { return }
                    let preview = try Self.preview(data)
                    if let lastFrameID, preview.frameID < lastFrameID { throw CaptureRelayFailure.ordering }
                    lastFrameID = preview.frameID
                    self.record("preview_received", run: run, generation: generation,
                                frameID: preview.frameID, stage: preview.state)
                    if preview.valid, let jpeg = preview.jpeg {
                        var caption = preview.caption ?? "화면을 확인하고 있어요."
                        if preview.state == "unchanged" { caption += "\n화면 변화 대기 중" }
                        controller.feed(jpeg: jpeg, targetBox: preview.target, caption: caption,
                                        fresh: true, sourceFrameID: preview.frameID)
                        self.status = "화면 안내 수신 중"
                        // Handoff is recorded separately from visible rendering.
                        self.record("guide_submitted", run: run, generation: generation,
                                    frameID: preview.frameID)
                    } else {
                        self.status = "새 화면 수신을 기다리고 있어요."
                        controller.showStatus(text: self.status)
                        self.record("guide_cleared", run: run, generation: generation,
                                    frameID: preview.frameID, stage: "stale")
                    }
                    // Rendering diagnostics use local OSLog, not another HTTP
                    // request that could block the next preview or stale clear.
                } catch {
                    guard self.isCurrent(generation) else { return }
                    self.status = "연결 확인 필요 · 이전 안내를 누르지 마세요."
                    controller.showStatus(text: self.status)
                    self.recordFailure(error, stage: "source_preview", run: run, generation: generation)
                }
                do { try await Task.sleep(nanoseconds: 1_000_000_000) }
                catch { return }
            }
        }
    }

    func stop(notifyServer: Bool = true) {
        task?.cancel(); task = nil; epoch += 1
        let generation = epoch
        let configured = connection
        let precedingStop = stopTask
        connection = nil
        status = "안내 중지됨"
        displayController?.showStatus(text: status)
        record("stopped", run: "", generation: generation, stage: notifyServer ? "notify" : "local")
        guard notifyServer, let configured else { return }
        let run = UUID().uuidString
        stopTask = Task { [weak self] in
            if let precedingStop { await precedingStop.value }
            // A duplicate local stop may advance epoch after connection was
            // cleared. It must not cancel the already-authorized remote stop.
            // New starts await this barrier before opening their source session.
            guard let self else { return }
            do {
                _ = try await self.request("stop", using: configured, body: Data("{}".utf8))
            } catch {
                guard self.isCurrent(generation) else { return }
                self.recordFailure(error, stage: "stop", run: run, generation: generation)
            }
        }
    }

    private func isCurrent(_ generation: Int) -> Bool {
        epoch == generation && !Task.isCancelled
    }
    private func record(_ event: String, run: String, generation: Int,
                        frameID: Int64 = -1, stage: String = "", code: Int = 0) {
        // Fixed enums/numeric correlation only: no error descriptions, image,
        // captions, URLs, credentials, or arbitrary JSON/OCR values.
        logger.notice("relay event=\(event, privacy: .public) session=\(run, privacy: .public) epoch=\(generation) frame_id=\(frameID) stage=\(stage, privacy: .public) code=\(code) uptime=\(ProcessInfo.processInfo.systemUptime)")
    }
    private func recordFailure(_ error: Error, stage: String, run: String, generation: Int) {
        let code: Int
        switch error {
        case CaptureRelayFailure.http(let status): code = status
        case CaptureRelayFailure.schema: code = -2
        case CaptureRelayFailure.ordering: code = -3
        default: code = (error as NSError).code
        }
        record("failed", run: run, generation: generation, stage: stage, code: code)
    }
    private static func object(_ data: Data) throws -> [String: Any] {
        guard let value = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw CaptureRelayFailure.schema
        }
        return value
    }
    private static func boolean(_ value: Any?) -> Bool? {
        guard let number = value as? NSNumber, CFGetTypeID(number) == CFBooleanGetTypeID() else { return nil }
        return number.boolValue
    }
    private static func integer(_ value: Any?, minimum: Int64 = -1, maximum: Int64 = 9007199254740991) -> Int64? {
        guard let number = value as? NSNumber, CFGetTypeID(number) != CFBooleanGetTypeID() else { return nil }
        let double = number.doubleValue
        guard double.isFinite, double.rounded() == double,
              double >= Double(minimum), double <= Double(maximum) else { return nil }
        return Int64(double)
    }
    private static func preview(_ data: Data) throws -> CaptureRelayPreview {
        let value = try object(data)
        guard let frameID = integer(value["frame_id"]), let fresh = boolean(value["fresh"]) else {
            throw CaptureRelayFailure.schema
        }
        let valid: Bool
        if value["display_valid"] != nil {
            guard let explicit = boolean(value["display_valid"]) else { throw CaptureRelayFailure.schema }
            valid = explicit
        } else { valid = fresh }
        let state: String
        if value["source_state"] != nil {
            guard let explicit = value["source_state"] as? String,
                  ["fresh", "unchanged", "stale"].contains(explicit) else { throw CaptureRelayFailure.schema }
            state = explicit
        } else { state = fresh ? "fresh" : "stale" }
        guard !(fresh && !valid), !(valid && state == "stale") else { throw CaptureRelayFailure.schema }
        var target: [Int]?
        if let rawTarget = value["candidate_box"], !(rawTarget is NSNull) {
            guard let values = rawTarget as? [Any], values.count == 4 else { throw CaptureRelayFailure.schema }
            let numbers = values.compactMap { integer($0, minimum: 0, maximum: 1000) }
            guard numbers.count == 4, numbers[0] < numbers[2], numbers[1] < numbers[3] else {
                throw CaptureRelayFailure.schema
            }
            target = numbers.map { Int($0) }
        }
        var caption: String?
        if let rawCaption = value["caption"], !(rawCaption is NSNull) {
            guard let text = rawCaption as? String, text.count <= 500 else { throw CaptureRelayFailure.schema }
            caption = text
        }
        var jpeg: Data?
        if valid {
            guard frameID >= 0, let image = value["image"] as? String, image.utf8.count <= 3_000_000,
                  let decoded = Data(base64Encoded: image), decoded.count <= 3_000_000,
                  decoded.starts(with: [0xff, 0xd8]),
                  let raster = UIImage(data: decoded), raster.size.width > 0, raster.size.height > 0,
                  raster.size.width <= 2048, raster.size.height <= 2048 else { throw CaptureRelayFailure.schema }
            jpeg = decoded
        }
        return CaptureRelayPreview(frameID: frameID, valid: valid, state: state,
                                   jpeg: jpeg, target: target, caption: caption)
    }
    private func request(_ path: String, using configured: CaptureRelayConnection,
                         body: Data? = nil) async throws -> Data {
        let url = configured.base.appendingPathComponent(path)
        var request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 5)
        request.setValue("Bearer " + configured.token, forHTTPHeaderField: "Authorization")
        if let body {
            request.httpMethod = "POST"; request.httpBody = body
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        }
        let (data, response) = try await session.data(for: request)
        try Task.checkCancellation()
        guard let response = response as? HTTPURLResponse, response.url?.host == url.host,
              response.url?.scheme == "https", data.count < 4_000_000 else { throw CaptureRelayFailure.schema }
        guard (200...299).contains(response.statusCode) else { throw CaptureRelayFailure.http(response.statusCode) }
        return data
    }
}
