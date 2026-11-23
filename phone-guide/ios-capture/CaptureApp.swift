import SwiftUI
import ReplayKit

@main
struct CaptureApp: App {
    var body: some Scene {
        WindowGroup {
            VStack(spacing: 24) {
                Text("화면 도우미").font(.largeTitle.bold())
                Text("아래 버튼으로 화면 공유를 시작한 뒤 카카오톡을 여세요.\n화면은 연결한 PC로 전송됩니다.")
                    .multilineTextAlignment(.center)
                BroadcastPicker().frame(width: 80, height: 80)
                Text("현재 개발용 시제품입니다. 공유 종료는 iPhone의 방송 종료 기능을 사용하세요.")
                    .font(.footnote).foregroundColor(.secondary)
            }.padding(32)
        }
    }
}

struct BroadcastPicker: UIViewRepresentable {
    func makeUIView(context: Context) -> RPSystemBroadcastPickerView {
        let picker = RPSystemBroadcastPickerView(frame: CGRect(x: 0, y: 0, width: 80, height: 80))
        picker.backgroundColor = .white
        picker.tintColor = .systemBlue
        picker.layer.cornerRadius = 16
        picker.accessibilityLabel = "화면 방송 시작"
        picker.preferredExtension = Bundle.main.bundleIdentifier! + ".broadcast"
        picker.showsMicrophoneButton = false
        return picker
    }
    func updateUIView(_ view: RPSystemBroadcastPickerView, context: Context) {}
}
