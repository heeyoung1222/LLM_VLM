import ReplayKit
import CoreImage
import ImageIO

// No App Groups entitlement: private per-install configuration is embedded in
// the extension Info.plist at build time. Do not commit the configured plist.
final class SampleHandler: RPBroadcastSampleHandler, URLSessionTaskDelegate {
    private let lock = NSLock()
    private let worker = DispatchQueue(label: "phoneguide.capture")
    private let context = CIContext(options: [.cacheIntermediates: false])
    private var active = false
    private var busy = false
    private var lastFrame = 0.0
    private var lastID: Int64 = 0
    private var endpoint: URL?
    private var token = ""
    private var session: URLSession?

    override func broadcastStarted(withSetupInfo setupInfo: [String: NSObject]?) {
        guard let raw = Bundle.main.object(forInfoDictionaryKey: "RelayFrameURL") as? String,
              let url = URL(string: raw), url.scheme == "https", url.host != nil,
              url.user == nil, url.password == nil,
              let credential = Bundle.main.object(forInfoDictionaryKey: "RelaySourceToken") as? String,
              credential.count >= 32, !credential.contains("$(") else {
            finishBroadcastWithError(NSError(domain: "PhoneGuide", code: 1,
                userInfo: [NSLocalizedDescriptionKey: "자녀의 연결 설정이 필요합니다."]))
            return
        }
        endpoint = url
        token = credential
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 15
        config.timeoutIntervalForResource = 20
        config.urlCache = nil
        config.httpCookieStorage = nil
        session = URLSession(configuration: config, delegate: self, delegateQueue: nil)
        lock.lock(); active = true; lock.unlock()
    }

    override func broadcastPaused() { lock.lock(); active = false; lock.unlock() }
    override func broadcastResumed() { lock.lock(); active = true; lock.unlock() }
    override func broadcastFinished() {
        lock.lock(); active = false; lock.unlock()
        session?.invalidateAndCancel()
    }

    override func processSampleBuffer(_ sampleBuffer: CMSampleBuffer,
                                      with sampleBufferType: RPSampleBufferType) {
        guard sampleBufferType == .video else { return } // Never upload audio.
        let now = Date().timeIntervalSince1970
        lock.lock()
        guard active, !busy, now - lastFrame >= 1 else { lock.unlock(); return }
        busy = true; lastFrame = now
        lastID = max(lastID + 1, Int64(now * 1000))
        let frameID = lastID
        lock.unlock()
        // Capturing the sample in this closure retains its pixel buffer until
        // processing finishes; only one sample may be in flight.
        worker.async { [self] in
            autoreleasepool {
                guard let pixel = CMSampleBufferGetImageBuffer(sampleBuffer),
                      let endpoint = endpoint, let session = session else { releaseFrame(); return }
                var image = CIImage(cvPixelBuffer: pixel)
                if let value = CMGetAttachment(sampleBuffer, key: RPVideoSampleOrientationKey as CFString,
                                               attachmentModeOut: nil) as? NSNumber,
                   let orientation = CGImagePropertyOrientation(rawValue: value.uint32Value) {
                    image = image.oriented(orientation)
                }
                let extent = image.extent
                let scale = min(1, 1024 / max(extent.width, extent.height))
                image = image.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
                guard let color = CGColorSpace(name: CGColorSpace.sRGB),
                      let jpeg = context.jpegRepresentation(of: image, colorSpace: color,
                        options: [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.7]),
                      let body = try? JSONSerialization.data(withJSONObject: [
                        "frame_id": frameID, "goal": "카카오톡 프로필 사진 변경",
                        "image": jpeg.base64EncodedString()
                      ]) else { releaseFrame(); return }
                lock.lock(); let allowed = active; lock.unlock()
                guard allowed else { releaseFrame(); return }
                var request = URLRequest(url: endpoint)
                request.httpMethod = "POST"
                request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
                request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                request.httpBody = body
                session.dataTask(with: request) { [weak self] _, response, _ in
                    guard let self = self else { return }
                    self.releaseFrame()
                    if let status = (response as? HTTPURLResponse)?.statusCode,
                       status == 401 || status == 403 {
                        self.finishBroadcastWithError(NSError(domain: "PhoneGuide", code: status,
                            userInfo: [NSLocalizedDescriptionKey: "연결 인증을 다시 확인해주세요."]))
                    }
                }.resume()
            }
        }
    }

    private func releaseFrame() { lock.lock(); busy = false; lock.unlock() }

    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil) // Do not forward screen data or credentials to redirects.
    }
}
