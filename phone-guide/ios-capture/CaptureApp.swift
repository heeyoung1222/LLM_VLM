import SwiftUI
import ReplayKit

// Diagnostic only: no CaptureRelayFeed or HTTP session. The same fixed card is
// compared in UIKit, the inline video layer, then PiP independently.
@main struct CaptureApp: App {
    @StateObject private var pip = PiPGuidanceController()
    @Environment(\.scenePhase) private var scenePhase
    var body: some Scene {
        WindowGroup {
            ScrollView {
                VStack(spacing: 18) {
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
                        Text("방송 중에도 시험 글씨가 유지되는지 확인합니다. 이 진단 앱은 화면을 PC로 전송하지 않습니다.")
                            .font(.footnote)
                        BroadcastPicker().frame(width: 80, height: 80)
                    }
                    Button("작은 창 종료") { pip.stop() }
                    Text("화면 방송은 iPhone에서 별도로 종료하세요.").font(.footnote)
                    Text("0.7 표시 진단 · 카카오톡 안내 완성본이 아닙니다.")
                        .font(.footnote).foregroundColor(.secondary)
                }.padding(24)
            }.onAppear { pip.prepareDisplayTest() }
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
        picker.accessibilityLabel = "표시 시험용 화면 방송 시작"
        picker.preferredExtension = Bundle.main.bundleIdentifier! + ".broadcast"
        picker.showsMicrophoneButton = false
        return picker
    }
    func updateUIView(_ view: RPSystemBroadcastPickerView, context: Context) {}
}
