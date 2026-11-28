import ReplayKit
import CoreImage
import ImageIO
import CryptoKit
import OSLog

// Connection origin is shared at runtime; source credentials remain bundled.
final class SampleHandler: RPBroadcastSampleHandler, URLSessionTaskDelegate {
    private let lock = NSLock()
    private let worker = DispatchQueue(label: "phoneguide.capture")
    private let context = CIContext(options: [.cacheIntermediates: false])
    private var active = false
    private var uploadBusy = false
    private var latestFrame: CGImage?
    private var latestCaptureTime: Int64 = 0
    private var sampleSequence: Int64 = 0
    private var imageSequence: Int64 = 0
    private var captureSession = UUID().uuidString
    private var cachedJPEG: Data?
    private var cachedDigest = ""
    private var acknowledgedDigest = ""
    private var nextAttempt = 0.0
    private var failures = 0
    private let logger = Logger(subsystem: "org.phoneguide.capture", category: "broadcast")
    private var capturedAt: Int64 = 0
    private var generation = 0
    private var heartbeat: DispatchSourceTimer?
    private var uploadTask: URLSessionDataTask?
    private var lastID: Int64 = 0
    private var endpoint: URL?
    private var token = ""
    private var session: URLSession?
    private var diagnosticOnly = false
    private var diagnosticSamples = 0

    override func broadcastStarted(withSetupInfo setupInfo: [String: NSObject]?) {
        diagnosticOnly = Bundle.main.object(forInfoDictionaryKey: "CaptureDiagnosticOnly") as? Bool == true
        if diagnosticOnly {
            diagnosticSamples = 0
            logger.notice("Diagnostic broadcast started; no pixels encoded, no network")
            return
        }
        let settings: SharedRelaySettings.Snapshot
        do {
            settings = try SharedRelaySettings.load()
            guard let credential = Bundle.main.object(forInfoDictionaryKey: "RelaySourceToken") as? String,
                  (32...512).contains(credential.count), !credential.contains("$("),
                  credential.rangeOfCharacter(from: .newlines) == nil else {
                throw SharedRelaySettings.SettingsError.invalidConfiguration
            }
            endpoint = settings.baseURL.appendingPathComponent("frame")
            token = credential
            // Read acknowledgement is not evidence of network delivery or screen display.
            try SharedRelaySettings.acknowledge(settings)
            logger.notice("Connection configuration read origin=\(settings.origin.rawValue, privacy: .public)")
        } catch {
            finishBroadcastWithError(NSError(domain: "PhoneGuide", code: 1,
                userInfo: [NSLocalizedDescriptionKey: "공유 연결 설정을 읽지 못했어요. 앱에서 공유 설정 상태를 확인하고 방송을 다시 시작해 주세요."]))
            return
        }
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 15
        config.timeoutIntervalForResource = 20
        config.urlCache = nil
        config.httpCookieStorage = nil
        session = URLSession(configuration: config, delegate: self, delegateQueue: nil)
        resetCapture(active: true)
        logger.notice("Broadcast started, capture version 0.6")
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
        captureSession = UUID().uuidString
        latestFrame = nil; latestCaptureTime = 0; sampleSequence = 0; imageSequence = 0
        cachedJPEG = nil; capturedAt = 0
        cachedDigest = ""; acknowledgedDigest = ""; failures = 0; nextAttempt = 0
        uploadBusy = false
        let task = uploadTask; uploadTask = nil
        lock.unlock()
        task?.cancel()
    }

    override func broadcastPaused() {
        logger.notice("Broadcast paused")
        if diagnosticOnly { return }
        notifySuspended()
        resetCapture(active: false)
    }
    override func broadcastResumed() {
        logger.notice("Broadcast resumed")
        if diagnosticOnly { return }
        resetCapture(active: true)
    }
    override func broadcastFinished() {
        logger.notice("Broadcast finished")
        if diagnosticOnly { return }
        notifySuspended()
        resetCapture(active: false)
        lock.lock(); let timer = heartbeat; heartbeat = nil; lock.unlock()
        timer?.setEventHandler {}; timer?.cancel()
        session?.invalidateAndCancel()
    }

    override func processSampleBuffer(_ sampleBuffer: CMSampleBuffer,
                                      with sampleBufferType: RPSampleBufferType) {
        guard sampleBufferType == .video else { return } // Never cache/upload audio.
        if diagnosticOnly {
            diagnosticSamples += 1
            if diagnosticSamples == 1 || diagnosticSamples % 60 == 0 {
                logger.notice("Diagnostic video callback count=\(self.diagnosticSamples); no pixel access or network")
            }
            return
        }
        let captureTime = Int64(Date().timeIntervalSince1970 * 1000)
        lock.lock()
        guard active else { lock.unlock(); return }
        let epoch = generation
        sampleSequence += 1
        let sequence = sampleSequence
        latestFrame = nil
        lock.unlock()
        // ReplayKit owns sampleBuffer only until this callback returns.
        // Render an owned, scaled image within that lifetime. Keep only the
        // newest image; the worker encodes it at 1 Hz without dropping the final
        // callback of a transition. No ReplayKit buffer survives this callback.
        autoreleasepool {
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
                      let owned = self.context.createCGImage(image, from: image.extent,
                        format: .RGBA8, colorSpace: color, deferred: false) else { return }
                self.lock.lock()
                if self.active && self.generation == epoch {
                    self.latestFrame = owned; self.latestCaptureTime = captureTime
                    // Callback methods are serial; sequence names this owned image.
                    assert(self.sampleSequence == sequence)
                }
                self.lock.unlock()
        }
    }

    private func sendHeartbeat() {
        // Timer is serial, encoding uses our own CGImage, never a ReplayKit buffer.
        lock.lock()
        guard active, !uploadBusy, ProcessInfo.processInfo.systemUptime >= nextAttempt,
              let frame = latestFrame else { lock.unlock(); return }
        let encodingEpoch = generation
        let sequence = sampleSequence
        let timestamp = latestCaptureTime
        let needsEncoding = cachedJPEG == nil || imageSequence != sequence
        lock.unlock()
        if needsEncoding {
            guard let color = CGColorSpace(name: CGColorSpace.sRGB),
                  let jpeg = context.jpegRepresentation(of: CIImage(cgImage: frame), colorSpace: color,
                    options: [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.7]) else { return }
            let digest = SHA256.hash(data: jpeg).map { String(format: "%02x", $0) }.joined()
            lock.lock()
            if active && generation == encodingEpoch {
                cachedJPEG = jpeg; capturedAt = timestamp; cachedDigest = digest; imageSequence = sequence
            }
            lock.unlock()
        }
        lock.lock()
        guard active, generation == encodingEpoch, !uploadBusy, let jpeg = cachedJPEG,
              let endpoint = endpoint, let session = session else { lock.unlock(); return }
        let epoch = generation
        let originalCaptureTime = capturedAt
        let digest = cachedDigest
        let lightweight = !digest.isEmpty && acknowledgedDigest == digest
        let sourceState: [String: Any] = ["session": captureSession,
            "sample_seq": sampleSequence, "image_seq": imageSequence]
        lastID = max(lastID + 1, Int64(Date().timeIntervalSince1970 * 1000))
        let frameID = lastID
        uploadBusy = true
        lock.unlock()
        var message: [String: Any] = [
            "frame_id": frameID, "captured_at": originalCaptureTime,
            "frame_ref": digest, "client_version": "0.6", "capture_state": sourceState
        ]
        if !lightweight {
            message["goal"] = "카카오톡 프로필 사진 변경"
            message["image"] = jpeg.base64EncodedString()
        }
        guard let body = try? JSONSerialization.data(withJSONObject: message) else {
            releaseUpload(epoch: epoch); return
        }
        let destination = lightweight ? endpoint.deletingLastPathComponent().appendingPathComponent("heartbeat") : endpoint
        var request = URLRequest(url: destination)
        request.httpMethod = "POST"
        request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = body
        let started = ProcessInfo.processInfo.systemUptime
        let task = session.dataTask(with: request) { [weak self] _, response, error in
            guard let self = self else { return }
            self.lock.lock()
            let current = self.active && self.generation == epoch
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? 0
            let succeeded = error == nil && (200...299).contains(statusCode)
            if current {
                if succeeded {
                    self.acknowledgedDigest = digest
                    self.failures = 0; self.nextAttempt = 0
                } else {
                    self.failures = min(4, self.failures + 1)
                    self.nextAttempt = ProcessInfo.processInfo.systemUptime + pow(2.0, Double(self.failures))
                    if statusCode == 409 || statusCode == 404 { self.acknowledgedDigest = "" }
                }
            }
            self.lock.unlock()
            if current {
                let duration = Int((ProcessInfo.processInfo.systemUptime - started) * 1000)
                let errorCode = (error as NSError?)?.code ?? 0
                self.logger.info("Upload heartbeat=\(lightweight, privacy: .public) bytes=\(body.count, privacy: .public) status=\(statusCode, privacy: .public) error=\(errorCode, privacy: .public) duration_ms=\(duration, privacy: .public)")
            }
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

    private func notifySuspended() {
        lock.lock()
        let identifier = captureSession
        let destination = endpoint?.deletingLastPathComponent().appendingPathComponent("source-paused")
        let credential = token
        lock.unlock()
        guard let destination else { return }
        var request = URLRequest(url: destination, timeoutInterval: 3)
        request.httpMethod = "POST"
        request.setValue("Bearer " + credential, forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: ["session": identifier])
        // Best effort: termination may cancel this; the server's 3 s source
        // lease still expires independently if no more active messages arrive.
        session?.dataTask(with: request).resume()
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
