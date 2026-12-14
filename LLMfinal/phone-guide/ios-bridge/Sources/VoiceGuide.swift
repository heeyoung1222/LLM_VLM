// SPDX-License-Identifier: AGPL-3.0-or-later
import AVFoundation
import Speech
import Combine

@MainActor final class VoiceGuide: ObservableObject {
    @Published var listening = false
    @Published var transcript = ""
    @Published var error = ""
    private let engine = AVAudioEngine()
    private let recognizer = SFSpeechRecognizer(locale:Locale(identifier:"ko-KR"))
    private let speaker = AVSpeechSynthesizer()
    private var request: SFSpeechAudioBufferRecognitionRequest?
    private var recognition: SFSpeechRecognitionTask?
    private var timer: Task<Void,Never>?
    private var hasTap = false
    private var lastSpoken = ""
    private var recentSpoken: [String:Date] = [:]
    private var runID = UUID()

    func say(_ text:String) {
        let now = Date()
        recentSpoken = recentSpoken.filter { now.timeIntervalSince($0.value) < 30 }
        guard !text.isEmpty, text != lastSpoken, recentSpoken[text] == nil, !listening else { return }
        lastSpoken = text
        recentSpoken[text] = now
        speaker.stopSpeaking(at:.immediate)
        let utterance = AVSpeechUtterance(string:text)
        utterance.voice = AVSpeechSynthesisVoice(language:"ko-KR")
        utterance.rate = 0.43
        speaker.speak(utterance)
    }
    func stop() {
        runID = UUID(); timer?.cancel(); engine.stop()
        if hasTap { engine.inputNode.removeTap(onBus:0); hasTap = false }
        request?.endAudio(); recognition?.cancel()
        recognition = nil; request = nil; listening = false
        try? AVAudioSession.sharedInstance().setActive(false, options:.notifyOthersOnDeactivation)
    }
    func start() {
        stop(); error = ""; transcript = ""; speaker.stopSpeaking(at:.immediate)
        let id = runID
        SFSpeechRecognizer.requestAuthorization { [weak self] authorization in
            AVAudioSession.sharedInstance().requestRecordPermission { granted in
                Task { @MainActor in
                    guard let self, self.runID == id else { return }
                    guard authorization == .authorized, granted else {
                        self.error = "음성·마이크 권한이 필요합니다. 아래 글 입력도 사용할 수 있어요."; return
                    }
                    self.begin(id:id)
                }
            }
        }
    }
    private func begin(id: UUID) {
        speaker.stopSpeaking(at:.immediate)
        guard let recognizer, recognizer.isAvailable else {
            error = "한국어 음성 인식을 사용할 수 없습니다. 글로 입력해 주세요."; return
        }
        do {
            let audio = AVAudioSession.sharedInstance()
            try audio.setCategory(.playAndRecord, mode:.measurement, options:[.defaultToSpeaker])
            try audio.setActive(true)
            let request = SFSpeechAudioBufferRecognitionRequest()
            request.shouldReportPartialResults = true
            // Avoid sending microphone audio to a remote recognizer where on-device is supported.
            request.requiresOnDeviceRecognition = recognizer.supportsOnDeviceRecognition
            self.request = request
            let node = engine.inputNode
            let format = node.outputFormat(forBus:0)
            guard format.sampleRate > 0, format.channelCount > 0 else { throw NSError(domain:"AudioInput",code:1) }
            node.installTap(onBus:0, bufferSize:1024, format:format) { buffer,_ in request.append(buffer) }
            hasTap = true; engine.prepare(); try engine.start(); listening = true
            recognition = recognizer.recognitionTask(with:request) { [weak self] result, failure in
                Task { @MainActor in
                    guard let self, self.runID == id else { return }
                    if let result { self.transcript = result.bestTranscription.formattedString }
                    if result?.isFinal == true || failure != nil {
                        let empty = self.transcript.isEmpty
                        self.stop()
                        if empty { self.error = "말을 듣지 못했어요. 다시 말하거나 글로 입력해 주세요." }
                    }
                }
            }
            timer = Task { [weak self] in
                do { try await Task.sleep(nanoseconds:30_000_000_000) } catch { return }
                self?.stop()
            }
        } catch {
            stop(); self.error = "마이크를 시작하지 못했어요. 글로 입력해 주세요."
        }
    }
}
