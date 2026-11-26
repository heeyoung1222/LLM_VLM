import Foundation
import Combine
import UIKit

private final class CaptureNoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}

@MainActor final class CaptureRelayFeed: ObservableObject {
    @Published private(set) var status = "안내 연결 대기"
    private var task: Task<Void, Never>?
    private var epoch = 0
    private let session = URLSession(configuration: .ephemeral, delegate: CaptureNoRedirect(), delegateQueue: nil)
    private var base: URL?
    private var token = ""
    private var lastDisplayReport = 0.0

    func start(controller: PiPGuidanceController) {
        task?.cancel(); epoch += 1
        let generation = epoch
        guard let plugins = Bundle.main.builtInPlugInsURL,
              let bundle = Bundle(url: plugins.appendingPathComponent("PhoneGuideBroadcast.appex")),
              let raw = bundle.object(forInfoDictionaryKey: "RelayFrameURL") as? String,
              let endpoint = URL(string: raw), endpoint.scheme == "https", endpoint.host != nil,
              endpoint.user == nil, endpoint.password == nil,
              let credential = bundle.object(forInfoDictionaryKey: "RelaySourceToken") as? String,
              credential.count >= 32, !credential.contains("$(") else {
            status = "연결 설정 확인이 필요합니다."; controller.showStatus(text: status); return
        }
        base = endpoint.deletingLastPathComponent(); token = credential
        status = "화면 안내 연결 중"
        task = Task { [weak self, weak controller] in
            guard let self, let controller else { return }
            do { _ = try await self.request("source-session", body: Data("{}".utf8)) }
            catch { if !Task.isCancelled { self.status = "서버 연결 실패"; controller.showStatus(text: self.status) }; return }
            while !Task.isCancelled && self.epoch == generation {
                do {
                    let data = try await self.request("source-preview")
                    try Task.checkCancellation()
                    guard self.epoch == generation,
                          let value = try JSONSerialization.jsonObject(with: data) as? [String: Any] else { return }
                    if (value["display_valid"] as? Bool ?? value["fresh"] as? Bool) == true,
                       let image = value["image"] as? String, let jpeg = Data(base64Encoded: image) {
                        var caption = value["caption"] as? String ?? "화면을 확인하고 있어요."
                        if value["source_state"] as? String == "unchanged" {
                            caption += "\n화면 변화 대기 중"
                        }
                        controller.feed(jpeg: jpeg, targetBox: value["candidate_box"] as? [Int], caption: caption, fresh: true)
                        self.status = "화면 안내 수신 중"
                    } else {
                        self.status = "새 화면 수신을 기다리고 있어요."
                        controller.showStatus(text: self.status)
                    }
                    if ProcessInfo.processInfo.systemUptime - self.lastDisplayReport >= 5,
                       let report = try? JSONSerialization.data(withJSONObject: controller.displayDiagnostic) {
                        self.lastDisplayReport = ProcessInfo.processInfo.systemUptime
                        _ = try? await self.request("source-view-status", body: report)
                    }
                } catch {
                    if Task.isCancelled || self.epoch != generation { return }
                    self.status = "연결 확인 필요 · 이전 안내를 누르지 마세요."
                    controller.showStatus(text: self.status)
                }
                try? await Task.sleep(nanoseconds: 1_000_000_000)
            }
        }
    }
    func stop() {
        task?.cancel(); task = nil; epoch += 1; status = "안내 중지됨"
        Task { [weak self] in _ = try? await self?.request("stop", body: Data("{}".utf8)) }
    }
    private func request(_ path: String, body: Data? = nil) async throws -> Data {
        guard let base else { throw URLError(.badURL) }
        let url = base.appendingPathComponent(path)
        var request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 5)
        request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        if let body { request.httpMethod = "POST"; request.httpBody = body; request.setValue("application/json", forHTTPHeaderField: "Content-Type") }
        let (data, response) = try await session.data(for: request)
        guard let response = response as? HTTPURLResponse, response.url?.host == url.host,
              response.url?.scheme == "https", (200...299).contains(response.statusCode), data.count < 4_000_000 else { throw URLError(.badServerResponse) }
        return data
    }
}
