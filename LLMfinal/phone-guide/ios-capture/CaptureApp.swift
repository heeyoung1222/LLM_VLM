import SwiftUI
import ReplayKit

// Live mode keeps the device-verified frame factory, 1 Hz and protection.
// Diagnostic cards remain available without starting a network task.
@main struct CaptureApp: App {
    @StateObject private var pip = PiPGuidanceController()
    @StateObject private var relay = CaptureRelayFeed()
    @State private var diagnostic = false
    @Environment(\.scenePhase) private var scenePhase
    var body: some Scene {
        WindowGroup {
            ScrollView {
                VStack(spacing: 18) {
                    if !diagnostic {
                        Text("화면 도우미").font(.largeTitle.bold())
                        Toggle("발표용 캡처 모드", isOn: Binding(
                            get: { pip.presentationCaptureEnabled },
                            set: { pip.setPresentationCapture($0) }))
                            .disabled(pip.liveSessionRunning || pip.isActive)
                        if pip.presentationCaptureEnabled {
                            Text("작은 창까지 캡처합니다. 작은 창의 초록 테두리가 화면 안에 모두 보이도록 두세요. 촬영 후 안내를 종료하고 이 모드를 꺼주세요.")
                                .font(.footnote)
                        }
                        PiPSource(controller: pip).aspectRatio(4.0/3, contentMode: .fit)
                            .frame(height: 210).background(Color.black)
                        Button("1. 안내 시작") {
                            pip.beginLiveGuidance()
                            relay.start(controller: pip)
                            pip.startPiP()
                        }.font(.title2).disabled(pip.liveSessionRunning || pip.isActive)
                        Text("2. 화면 방송을 시작하세요.")
                        BroadcastPicker().frame(width: 80, height: 80)
                        Text("3. 카카오톡에서 내 프로필을 여세요. 작은 창은 아래쪽에 두세요.")
                            .multilineTextAlignment(.center)
                        Text(relay.status).font(.footnote)
                        Button("안내 종료") { relay.stop(); pip.endLiveGuidance() }
                        Text("화면 방송은 iPhone에서 별도로 종료하세요.").font(.footnote)
                        RelaySettingsPanel(guidanceActive: pip.liveSessionRunning || pip.isActive)
                    } else {
                    Text("화면 표시 확인").font(.largeTitle.bold())
                    Text("네트워크 없이 표시만 확인합니다.")
                    HStack {
                        VStack {
                            Text("원본 그림")
                            if let card = pip.referenceCard {
                                Image(uiImage: card).resizable().scaledToFit()
                            }
                        }
                        VStack {
                            Text("영상 출력")
                            PiPSource(controller: pip).aspectRatio(4.0/3, contentMode: .fit)
                                .background(Color.black)
                        }
                    }.frame(height: 170)
                    Text("양쪽에 글씨와 위쪽 빨강·아래쪽 파랑이 보이는지 확인하세요.")
                        .multilineTextAlignment(.center)
                    Button("시험 화면 다시 표시") { pip.prepareDisplayTest() }.disabled(pip.isActive)
                    Button("작은 창 열기") { pip.startPiP() }.font(.title2)
                    Text("작은 창에도 같은 그림과 증가하는 숫자가 보여야 합니다. 검게 보이면 여기서 멈추세요.")
                        .multilineTextAlignment(.center)
                    Text(pip.status).font(.footnote)
                    DisclosureGroup("개발팀과 확인할 때만 변경") {
                        Picker("출력 방식", selection: Binding(get: { pip.profile }, set: { pip.selectProfile($0) })) {
                            Text("기존 방식 A").tag(GuidanceBufferProfile.originalARGB)
                            Text("공유 방식 B").tag(GuidanceBufferProfile.sharedARGB)
                        }.pickerStyle(.segmented).disabled(pip.isActive)
                        Toggle("화면 캡처 보호", isOn: Binding(get: { pip.protectionEnabled }, set: { pip.setProtection($0) }))
                            .disabled(pip.isActive)
                        Text(pip.diagnosticSummary).font(.caption)
                    }
                    DisclosureGroup("방송 동시 확인 · 앞 단계 통과 후") {
                        Text("방송을 시작하면 화면이 PC로 전송됩니다. 표시 시험만 할 때는 방송하지 마세요.")
                            .font(.footnote)
                        BroadcastPicker().frame(width: 80, height: 80)
                    }
                    Button("작은 창 종료") { pip.stop() }
                    Text("화면 방송은 iPhone에서 별도로 종료하세요.").font(.footnote)
                    }
                    Button(diagnostic ? "실제 안내로 돌아가기" : "표시 시험 열기") {
                        relay.stop(notifyServer: !diagnostic)
                        pip.endLiveGuidance()
                        diagnostic.toggle()
                        if diagnostic { pip.prepareDisplayTest() }
                        else { pip.showStatus(text: "화면 방송과 연결을 기다리고 있어요.") }
                    }.disabled(pip.isActive)
                    Text("\(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "") · 작은 창 안의 확대 안내 · 자동으로 누르지 않습니다.")
                        .font(.footnote).foregroundColor(.secondary)
                }.padding(24)
            }.onAppear { if diagnostic { pip.prepareDisplayTest() } }
             .onChange(of: pip.isActive) { active in
                 if !active && !diagnostic { relay.stop(); pip.endLiveGuidance() }
             }
             .onChange(of: scenePhase) { phase in
                 switch phase {
                 case .active: pip.sceneChanged("active")
                 case .inactive: pip.sceneChanged("inactive")
                 case .background: pip.sceneChanged("background")
                 @unknown default: pip.sceneChanged("unknown")
                 }
             }
        }
    }
}

struct PiPSource: UIViewRepresentable {
    let controller: PiPGuidanceController
    func makeUIView(context: Context) -> UIView { controller.sourceView }
    func updateUIView(_ view: UIView, context: Context) {}
}

struct BroadcastPicker: UIViewRepresentable {
    func makeUIView(context: Context) -> RPSystemBroadcastPickerView {
        let picker = RPSystemBroadcastPickerView(frame: CGRect(x: 0, y: 0, width: 80, height: 80))
        picker.backgroundColor = .white; picker.tintColor = .systemBlue; picker.layer.cornerRadius = 16
        picker.accessibilityLabel = "화면 방송 시작"
        picker.preferredExtension = Bundle.main.bundleIdentifier! + ".broadcast"
        picker.showsMicrophoneButton = false
        return picker
    }
    func updateUIView(_ view: RPSystemBroadcastPickerView, context: Context) {}
}
