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
    private var encodingBusy = false
    private var uploadBusy = false
    private var lastEncode = 0.0
    private var cachedJPEG: Data?
    private var capturedAt: Int64 = 0
    private var generation = 0
    private var heartbeat: DispatchSourceTimer?
    private var uploadTask: URLSessionDataTask?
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
        resetCapture(active: true)
        // A ReplayKit static screen may produce no further sample callbacks.
        // Send the latest memory-only JPEG independently of those callbacks.
        let timer = DispatchSource.makeTimerSource(queue: worker)
        timer.schedule(deadline: .now() + 1, repeating: 1)
        timer.setEventHandler { [weak self] in self?.sendHeartbeat() }
        lock.lock(); heartbeat = timer; lock.unlock()
        timer.resume()
    }

    private func resetCapture(active newActive: Bool) {
        lock.lock()
        active = newActive; generation += 1
        cachedJPEG = nil; capturedAt = 0
        encodingBusy = false; uploadBusy = false; lastEncode = 0
        let task = uploadTask; uploadTask = nil
        lock.unlock()
        task?.cancel()
    }

    override func broadcastPaused() { resetCapture(active: false) }
    override func broadcastResumed() { resetCapture(active: true) }
    override func broadcastFinished() {
        resetCapture(active: false)
        lock.lock(); let timer = heartbeat; heartbeat = nil; lock.unlock()
        timer?.setEventHandler {}; timer?.cancel()
        session?.invalidateAndCancel()
    }

    override func processSampleBuffer(_ sampleBuffer: CMSampleBuffer,
                                      with sampleBufferType: RPSampleBufferType) {
        guard sampleBufferType == .video else { return } // Never cache/upload audio.
        let now = ProcessInfo.processInfo.systemUptime
        let captureTime = Int64(Date().timeIntervalSince1970 * 1000)
        lock.lock()
        guard active, !encodingBusy, now - lastEncode >= 0.5 else { lock.unlock(); return }
        encodingBusy = true; lastEncode = now
        let epoch = generation
        lock.unlock()
        // ReplayKit owns sampleBuffer only until this callback returns.
        // Encode synchronously within that lifetime; only JPEG Data survives.
        // Upload runs independently on the heartbeat worker.
        autoreleasepool {
                defer {
                    self.lock.lock()
                    if self.generation == epoch { self.encodingBusy = false }
                    self.lock.unlock()
                }
                self.lock.lock(); let allowed = self.active && self.generation == epoch; self.lock.unlock()
                guard allowed, let pixel = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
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
                      let jpeg = self.context.jpegRepresentation(of: image, colorSpace: color,
                        options: [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.7]) else { return }
                self.lock.lock()
                if self.active && self.generation == epoch {
                    self.cachedJPEG = jpeg; self.capturedAt = captureTime
                }
                self.lock.unlock()
        }
    }

    private func sendHeartbeat() {
        lock.lock()
        guard active, !uploadBusy, let jpeg = cachedJPEG,
              let endpoint = endpoint, let session = session else { lock.unlock(); return }
        let epoch = generation
        let originalCaptureTime = capturedAt
        lastID = max(lastID + 1, Int64(Date().timeIntervalSince1970 * 1000))
        let frameID = lastID
        uploadBusy = true
        lock.unlock()
        guard let body = try? JSONSerialization.data(withJSONObject: [
            "frame_id": frameID, "captured_at": originalCaptureTime,
            "goal": "카카오톡 프로필 사진 변경", "image": jpeg.base64EncodedString()
        ]) else { releaseUpload(epoch: epoch); return }
        var request = URLRequest(url: endpoint)
        request.httpMethod = "POST"
        request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = body
        let task = session.dataTask(with: request) { [weak self] _, response, _ in
            guard let self = self else { return }
            self.lock.lock()
            let current = self.active && self.generation == epoch
            self.lock.unlock()
            self.releaseUpload(epoch: epoch)
            if current, let status = (response as? HTTPURLResponse)?.statusCode,
               status == 401 || status == 403 {
                self.resetCapture(active: false)
                self.finishBroadcastWithError(NSError(domain: "PhoneGuide", code: status,
                    userInfo: [NSLocalizedDescriptionKey: "연결 인증을 다시 확인해주세요."]))
            }
        }
        // Do not resume an old request after pause/resume or end.
        lock.lock()
        if active && generation == epoch {
            uploadTask = task
            task.resume()
        } else { task.cancel() }
        lock.unlock()
    }

    private func releaseUpload(epoch: Int) {
        lock.lock()
        if generation == epoch { uploadBusy = false; uploadTask = nil }
        lock.unlock()
    }

    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil) // Do not forward screen data or credentials to redirects.
    }
}
