import UIKit
import AVKit
import AVFoundation
import CoreMedia
import CoreVideo
import Combine
import OSLog

// Public AVKit sample-buffer PiP API; no camera, private API or invisible PiP.
// The floating window shows a screen preview and enlarged target inside itself.
// It never draws on the original app, moves an OS pointer or performs a tap.
// Display persistence on a real iPhone remains an explicit device-test gate.
@MainActor final class PiPGuidanceController: NSObject, ObservableObject {
    @Published private(set) var status = "작은 안내창 준비 중"
    @Published private(set) var isActive = false
    private let bufferView = GuidanceBufferView()
    private var pip: AVPictureInPictureController?
    private var possibility: NSKeyValueObservation?
    private var wantsStart = false
    private var frameTimer: Timer?
    private var lastRenderedImage: UIImage?
    private var framesEnqueued = 0
    private var receivedGuides = 0
    private let logger = Logger(subsystem: "org.phoneguide.capture", category: "display")
    private var diagnosticSession = UUID().uuidString
    private var eventSequence = 0
    private var testFrame = 0
    private var testing = false
    private var lastEnqueueUptime: Double?
    private var longestGap = 0.0
    private var backgroundStarted: Double?
    private var backgroundFrames = 0
    private var inputFrameID: Int64?
    @Published private(set) var profile: GuidanceBufferProfile = .sharedARGB
    @Published private(set) var protectionEnabled = true
    @Published private(set) var presentationCaptureEnabled = false
    @Published private(set) var liveSessionRunning = false
    @Published private(set) var diagnosticSummary = "아직 시험하지 않았습니다."
    @Published private(set) var referenceCard: UIImage?
    var sourceView: UIView { bufferView }
    var displayDiagnostic: [String: Any] {
        var ready = false
        if #available(iOS 17.4, *) { ready = bufferView.videoLayer.isReadyForDisplay }
        return ["pip_active": isActive, "ready": ready,
         "layer_status": bufferView.videoLayer.status.rawValue,
         "obscured": bufferView.videoLayer.isOutputObscuredDueToInsufficientExternalProtection,
         "frames": framesEnqueued, "guides": receivedGuides]
    }

    override init() {
        super.init()
        bufferView.frame = CGRect(x: 0, y: 0, width: 640, height: 480)
        bufferView.videoLayer.videoGravity = .resizeAspect
        // A/B comparison keeps the original protection/timing/ARGB identical.
        // Protection is an independent, explicit diagnostic branch.
        bufferView.videoLayer.preventsCapture = true
        guard AVPictureInPictureController.isPictureInPictureSupported() else {
            status = "이 기기에서는 작은 영상 안내창을 지원하지 않습니다."; return
        }
        let content = AVPictureInPictureController.ContentSource(
            sampleBufferDisplayLayer: bufferView.videoLayer, playbackDelegate: self)
        let controller = AVPictureInPictureController(contentSource: content)
        controller.delegate = self
        controller.canStartPictureInPictureAutomaticallyFromInline = false
        controller.requiresLinearPlayback = true
        pip = controller
        possibility = controller.observe(\.isPictureInPicturePossible, options: [.new]) { [weak self] _, _ in
            Task { @MainActor in self?.startIfPossible() }
        }
        showStatus(text: "화면 수신 대기 · 아직 실제 화면이 없습니다")
    }

    func startPiP() {
        guard let pip else { return }
        do {
            let audio = AVAudioSession.sharedInstance()
            try audio.setCategory(.playback, mode: .moviePlayback, options: [.mixWithOthers])
            try audio.setActive(true)
        } catch {
            let error = error as NSError
            record("audio_failed", stage: error.domain, code: Int32(clamping: error.code))
            status = "안내창 재생 준비에 실패했습니다."; return
        }
        wantsStart = true
        startFrameClock()
        record("pip_requested")
        status = pip.isPictureInPicturePossible ? "작은 안내창을 여는 중" : "화면 안의 영상 미리보기가 준비되기를 기다립니다."
        startIfPossible()
    }

    private func startIfPossible() {
        guard wantsStart, let pip, pip.isPictureInPicturePossible, !pip.isPictureInPictureActive else { return }
        wantsStart = false
        pip.startPictureInPicture()
    }

    func stop() {
        wantsStart = false
        frameTimer?.invalidate(); frameTimer = nil
        pip?.stopPictureInPicture()
        record("stopped")
    }

    func prepareDisplayTest() {
        guard !isActive, !wantsStart, !liveSessionRunning else { return }
        testing = true; testFrame = 0
        longestGap = 0; lastEnqueueUptime = nil
        diagnosticSession = UUID().uuidString
        record("test_inline")
        showDisplayTest()
        startFrameClock()
    }

    func beginLiveGuidance() {
        guard !isActive, !wantsStart else { return }
        liveSessionRunning = true
        testing = false; testFrame = 0; inputFrameID = nil
        referenceCard = nil; lastRenderedImage = nil
        recordLayerFailure()
        bufferView.videoLayer.flushAndRemoveImage()
        profile = .sharedARGB
        protectionEnabled = !presentationCaptureEnabled
        bufferView.videoLayer.preventsCapture = protectionEnabled
        diagnosticSession = UUID().uuidString
        record("live_started")
        showStatus(text: "화면 방송과 연결을 기다리고 있어요.")
        startFrameClock()
    }

    func endLiveGuidance() {
        liveSessionRunning = false
        testing = false; inputFrameID = nil; referenceCard = nil
        lastRenderedImage = nil
        showStatus(text: "안내를 종료했어요.")
        stop()
    }

    func selectProfile(_ selected: GuidanceBufferProfile) {
        guard !isActive, !wantsStart, selected != profile else { return }
        recordLayerFailure()
        bufferView.videoLayer.flushAndRemoveImage()
        profile = selected
        testFrame = 0; lastRenderedImage = nil; longestGap = 0; lastEnqueueUptime = nil
        diagnosticSession = UUID().uuidString
        record("profile_changed")
        showDisplayTest()
    }

    func setProtection(_ enabled: Bool) {
        guard !isActive, !wantsStart, !liveSessionRunning else { return }
        recordLayerFailure()
        bufferView.videoLayer.flushAndRemoveImage()
        testFrame = 0; lastRenderedImage = nil; longestGap = 0; lastEnqueueUptime = nil
        diagnosticSession = UUID().uuidString
        protectionEnabled = enabled
        bufferView.videoLayer.preventsCapture = enabled
        record("protection_changed")
        showDisplayTest()
    }

    func setPresentationCapture(_ enabled: Bool) {
        guard !isActive, !wantsStart, !liveSessionRunning else { return }
        presentationCaptureEnabled = enabled
        protectionEnabled = !enabled
        bufferView.videoLayer.preventsCapture = protectionEnabled
    }

    func sceneChanged(_ state: String) {
        if state == "background" {
            backgroundStarted = ProcessInfo.processInfo.systemUptime; backgroundFrames = 0
        } else if state == "active", let started = backgroundStarted {
            let elapsed = Int32(clamping: Int(ProcessInfo.processInfo.systemUptime-started))
            record("background_return", stage: "enqueues_\(backgroundFrames)", code: elapsed)
            backgroundStarted = nil
        }
        record("scene", stage: state)
    }

    private func startFrameClock() {
        frameTimer?.invalidate()
        let timer = Timer(timeInterval: 1, repeats: true) { [weak self] _ in
            Task { @MainActor in
                guard let self else { return }
                if self.testing { self.showDisplayTest() }
                else if let image = self.lastRenderedImage { self.pushFrame(image) }
            }
        }
        RunLoop.main.add(timer, forMode: .common)
        frameTimer = timer
    }

    private func record(_ event: String, stage: String = "", code: Int32 = 0, surface: Bool = false) {
        eventSequence += 1
        let bounds = bufferView.bounds
        let linked = bufferView.window != nil
        var ready = false
        if #available(iOS 17.4, *) { ready = bufferView.videoLayer.isReadyForDisplay }
        logger.notice("readiness session=\(self.diagnosticSession, privacy: .public) seq=\(self.eventSequence) ready=\(ready)")
        logger.notice("event=\(event, privacy: .public) stage=\(stage, privacy: .public) code=\(code) session=\(self.diagnosticSession, privacy: .public) seq=\(self.eventSequence) uptime=\(ProcessInfo.processInfo.systemUptime) profile=\(self.profile.rawValue, privacy: .public) surface=\(surface) protected=\(self.protectionEnabled) pip=\(self.isActive) possible=\(self.pip?.isPictureInPicturePossible ?? false) layer=\(self.bufferView.videoLayer.status.rawValue) obscured=\(self.bufferView.videoLayer.isOutputObscuredDueToInsufficientExternalProtection) width=\(bounds.width) height=\(bounds.height) window=\(linked)")
        if event == "frame_enqueued" {
            logger.notice("card=\(self.testing ? "display-v1" : "live", privacy: .public) session=\(self.diagnosticSession, privacy: .public) frame=\(self.testFrame) source_frame_id=\(self.inputFrameID ?? -1) enqueues=\(self.framesEnqueued) max_gap_ms=\(Int(self.longestGap*1000))")
        }
    }

    private func recordLayerFailure() {
        guard bufferView.videoLayer.status == .failed else { return }
        let error = bufferView.videoLayer.error as NSError?
        record("layer_failed", stage: error?.domain ?? "unknown", code: Int32(clamping: error?.code ?? 0))
    }

    func showDisplayTest() {
        testFrame += 1
        let image = render { context in
            UIColor(red: 0.08, green: 0.17, blue: 0.26, alpha: 1).setFill()
            context.fill(CGRect(x: 0, y: 0, width: 640, height: 480))
            UIColor.systemRed.setFill(); context.fill(CGRect(x: 28, y: 26, width: 584, height: 55))
            UIColor.systemBlue.setFill(); context.fill(CGRect(x: 28, y: 385, width: 584, height: 55))
            draw("화면 표시 시험", in: CGRect(x: 28, y: 100, width: 584, height: 65), size: 42)
            draw("네트워크 없는 시험 화면", in: CGRect(x: 28, y: 195, width: 584, height: 60), size: 29)
            draw("프레임 \(testFrame)", in: CGRect(x: 28, y: 290, width: 584, height: 65), size: 36)
        }
        referenceCard = image
        enqueue(image)
    }

    func showStatus(text: String) {
        inputFrameID = nil
        lastRenderedImage = nil
        recordLayerFailure()
        bufferView.videoLayer.flushAndRemoveImage()
        let image = render { context in
            UIColor(white: 0.10, alpha: 1).setFill()
            context.fill(CGRect(x: 0, y: 0, width: 640, height: 480))
            draw("안내 대기", in: CGRect(x: 28, y: 45, width: 584, height: 60), size: 36)
            draw(String(text.prefix(180)), in: CGRect(x: 28, y: 145, width: 584, height: 235), size: 28)
        }
        enqueue(image)
    }

    func feed(jpeg: Data, targetBox: [Int]?, caption: String, fresh: Bool, sourceFrameID: Int64? = nil) {
        testing = false
        inputFrameID = sourceFrameID
        receivedGuides += 1
        // Stale or missing input discards both the old image and old target.
        guard fresh else { showStatus(text: "화면 안내가 만료됐습니다. 새 화면을 기다립니다."); return }
        guard jpeg.count <= 3_000_000, let source = UIImage(data: jpeg), source.size.width > 0,
              source.size.height > 0, source.size.width <= 2048, source.size.height <= 2048 else { showStatus(text: "받은 화면을 읽지 못했습니다."); return }
        let normalized = UIGraphicsImageRenderer(size: source.size).image { _ in source.draw(at: .zero) }
        let valid = targetBox.map { b in
            b.count == 4 && b.allSatisfy { (0...1000).contains($0) } && b[0] < b[2] && b[1] < b[3]
        } ?? false
        let image = render { context in
            UIColor(white: 0.08, alpha: 1).setFill()
            context.fill(CGRect(x: 0, y: 0, width: 640, height: 480))
            let whole = fitted(normalized.size, into: CGRect(x: 14, y: 16, width: 190, height: 410))
            normalized.draw(in: whole)
            if valid, let b = targetBox, let cg = normalized.cgImage {
                let rect = CGRect(x: CGFloat(b[0])/1000*CGFloat(cg.width),
                                  y: CGFloat(b[1])/1000*CGFloat(cg.height),
                                  width: CGFloat(b[2]-b[0])/1000*CGFloat(cg.width),
                                  height: CGFloat(b[3]-b[1])/1000*CGFloat(cg.height))
                let expanded = rect.insetBy(dx: -18, dy: -18).intersection(CGRect(x: 0, y: 0, width: CGFloat(cg.width), height: CGFloat(cg.height)))
                if let crop = cg.cropping(to: expanded) {
                    let enlarged = UIImage(cgImage: crop)
                    enlarged.draw(in: fitted(enlarged.size, into: CGRect(x: 230, y: 65, width: 390, height: 185)))
                }
                let box = CGRect(x: whole.minX+CGFloat(b[0])/1000*whole.width,
                                 y: whole.minY+CGFloat(b[1])/1000*whole.height,
                                 width: CGFloat(b[2]-b[0])/1000*whole.width,
                                 height: CGFloat(b[3]-b[1])/1000*whole.height)
                UIColor.systemOrange.setStroke(); let path = UIBezierPath(roundedRect: box, cornerRadius: 5)
                path.lineWidth = 5; path.stroke()
                draw("찾은 위치 확대", in: CGRect(x: 230, y: 14, width: 390, height: 40), size: 24)
            }
            let instruction = caption.trimmingCharacters(in: .whitespacesAndNewlines)
            let instructionRect = valid
                ? CGRect(x: 230, y: 270, width: 390, height: 180)
                : CGRect(x: 230, y: 65, width: 390, height: 350)
            draw(String((instruction.isEmpty ? "화면을 확인하고 있어요." : instruction).prefix(150)),
                 in: instructionRect, size: 27)
            draw("수신 화면의 축소·확대 안내", in: CGRect(x: 14, y: 438, width: 600, height: 32), size: 19)
        }
        enqueue(image)
    }

    private func fitted(_ size: CGSize, into rect: CGRect) -> CGRect {
        let factor = min(rect.width/size.width, rect.height/size.height)
        let fit = CGSize(width: size.width*factor, height: size.height*factor)
        return CGRect(x: rect.midX-fit.width/2, y: rect.midY-fit.height/2, width: fit.width, height: fit.height)
    }
    private func render(_ paint: (UIGraphicsImageRendererContext) -> Void) -> UIImage {
        let format = UIGraphicsImageRendererFormat(); format.scale = 1; format.opaque = true
        return UIGraphicsImageRenderer(size: CGSize(width: 640, height: 480), format: format).image { context in
            paint(context)
            // Distinctive four-sided marker lets the server mask this window
            // from its own OCR/model input; never infer a target from PiP text.
            UIColor(red: 0, green: 220.0/255, blue: 180.0/255, alpha: 1).setStroke()
            let border = UIBezierPath(roundedRect: CGRect(x: 8, y: 8, width: 624, height: 464), cornerRadius: 16)
            border.lineWidth = 16; border.stroke()
        }
    }
    private func draw(_ text: String, in rect: CGRect, size: CGFloat) {
        let paragraph = NSMutableParagraphStyle(); paragraph.lineBreakMode = .byWordWrapping
        (text as NSString).draw(in: rect, withAttributes: [.font: UIFont.systemFont(ofSize: size, weight: .semibold),
            .foregroundColor: UIColor.white, .paragraphStyle: paragraph])
    }
    private func enqueue(_ image: UIImage) {
        lastRenderedImage = image
        pushFrame(image)
    }
    private func pushFrame(_ image: UIImage) {
        guard let cg = image.cgImage else {
            record("frame_failed", stage: "cgImage", code: -1); return
        }
        do {
            let result = try GuidanceFrameFactory.make(cgImage: cg, profile: profile,
                presentationTime: CMTime(seconds: CACurrentMediaTime(), preferredTimescale: 600))
            recordLayerFailure() // Preserve error before flushing.
            if bufferView.videoLayer.status == .failed { bufferView.videoLayer.flush() }
            bufferView.videoLayer.enqueue(result.sample)
            framesEnqueued += 1
            let now = ProcessInfo.processInfo.systemUptime
            if let last = lastEnqueueUptime { longestGap = max(longestGap, now-last) }
            lastEnqueueUptime = now
            if backgroundStarted != nil { backgroundFrames += 1 }
            record("frame_enqueued", surface: result.surfaceBacked)
            diagnosticSummary = "출력 요청 \(framesEnqueued)회 · 실제 표시 여부는 별도 확인"
        } catch let GuidanceFrameError.failure(stage, code) {
            record("frame_failed", stage: stage, code: code)
            diagnosticSummary = "출력 준비 실패: \(stage) (\(code))"
        } catch {
            record("frame_failed", stage: "unexpected", code: -1)
            diagnosticSummary = "출력 준비 오류"
        }
    }
}

@MainActor private final class GuidanceBufferView: UIView {
    override class var layerClass: AnyClass { AVSampleBufferDisplayLayer.self }
    var videoLayer: AVSampleBufferDisplayLayer { layer as! AVSampleBufferDisplayLayer }
}

extension PiPGuidanceController: AVPictureInPictureControllerDelegate {
    func pictureInPictureControllerDidStartPictureInPicture(_ pictureInPictureController: AVPictureInPictureController) {
        isActive = true; status = "작은 안내창 표시 중 · 실제 기기에서 지속 여부를 확인해야 합니다."
        record("pip_started")
    }
    func pictureInPictureControllerDidStopPictureInPicture(_ pictureInPictureController: AVPictureInPictureController) {
        frameTimer?.invalidate(); frameTimer = nil
        wantsStart = false; isActive = false; status = "작은 안내창이 닫혔습니다."
        record("pip_stopped")
    }
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, failedToStartPictureInPictureWithError error: Error) {
        frameTimer?.invalidate(); frameTimer = nil
        wantsStart = false; isActive = false; status = "작은 안내창을 시작하지 못했습니다."
        let failure = error as NSError
        record("pip_failed", stage: failure.domain, code: Int32(clamping: failure.code))
    }
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController,
        restoreUserInterfaceForPictureInPictureStopWithCompletionHandler completionHandler: @escaping (Bool) -> Void) {
        completionHandler(true)
    }
}

extension PiPGuidanceController: AVPictureInPictureSampleBufferPlaybackDelegate {
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, setPlaying playing: Bool) {}
    func pictureInPictureControllerTimeRangeForPlayback(_ pictureInPictureController: AVPictureInPictureController) -> CMTimeRange {
        CMTimeRange(start: .zero, duration: .positiveInfinity)
    }
    func pictureInPictureControllerIsPlaybackPaused(_ pictureInPictureController: AVPictureInPictureController) -> Bool { false }
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, didTransitionToRenderSize newRenderSize: CMVideoDimensions) {}
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController,
        skipByInterval skipInterval: CMTime, completion completionHandler: @escaping () -> Void) { completionHandler() }
}
