import SwiftUI
import ReplayKit

@main struct CaptureApp: App {
    @StateObject private var pip = PiPGuidanceController()
    @StateObject private var relay = CaptureRelayFeed()
    @State private var wasActive = false
    var body: some Scene {
        WindowGroup {
            ScrollView {
                VStack(spacing: 18) {
                    Text("화면 도우미").font(.largeTitle.bold())
                    Text("작은 안내창에서 눌러야 할 부분을 확대해서 보여드려요.").multilineTextAlignment(.center)
                    PiPSource(controller: pip).frame(height: 210).background(Color.black).cornerRadius(12)
                    Button("1. 안내창 시작") {
                        relay.start(controller: pip)
                        pip.startPiP()
                    }.font(.title2)
                    Text(pip.status).font(.footnote)
                    Text(relay.status).font(.footnote)
                    Text("2. 아래 버튼으로 화면 방송을 시작하세요.")
                    BroadcastPicker().frame(width: 80, height: 80)
                    Text("3. 카카오톡을 여세요. 안내창이 버튼을 가리면 다른 모서리로 옮기세요.").multilineTextAlignment(.center)
                    Button("안내창 종료") { relay.stop(); pip.stop() }
                    Text("화면 방송은 iPhone의 방송 종료 기능으로 별도로 종료하세요.").font(.footnote)
                    Text("실기 검증 전 시제품 · 안내창 안에 확대 표시하며 자동으로 누르지 않습니다.").font(.footnote).foregroundColor(.secondary)
                }.padding(24)
            }.onChange(of: pip.isActive) { active in
                if active { wasActive = true }
                else if wasActive { wasActive = false; relay.stop() }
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
