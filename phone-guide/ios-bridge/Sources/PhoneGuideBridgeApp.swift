// SPDX-License-Identifier: AGPL-3.0-or-later
import SwiftUI

@main struct PhoneGuideBridgeApp: App {
    @StateObject private var bridge = BridgeController()
    @StateObject private var voice = VoiceGuide()
    @State private var showSettings = false
    @State private var goal = ""
    @Environment(\.scenePhase) private var phase
    var body: some Scene {
        WindowGroup {
            NavigationView {
                Form {
                    Section(header: Text("무엇을 도와드릴까요?")) {
                        Text("지금은 카카오톡 프로필 사진 바꾸기를 도와드려요.")
                        Button(voice.listening ? "말하기 마치기" : "말로 요청하기") {
                            if voice.listening { voice.stop() } else { voice.start() }
                        }.font(.title2)
                        TextField("예: 카카오톡 프로필 사진 바꾸기",text:$goal)
                        Button("이 요청으로 시작") {
                            voice.stop()
                            Task { await bridge.submitGoal(goal) }
                        }
                        if !voice.error.isEmpty { Text(voice.error).foregroundColor(.red) }
                        Text("음성 인식은 기기 지원에 따라 Apple 서버를 사용할 수 있어요. 글 입력도 가능합니다.").font(.footnote)
                    }
                    Section(header: Text("현재 안내")) {
                        Text(bridge.status).font(.title3)
                        if bridge.guidanceBlocked {
                            Label("이전 포인터를 보고 누르지 마세요",systemImage:"hand.raised.fill").foregroundColor(.red)
                        }
                        Text(bridge.serverState)
                        Text("Bluetooth 연결 기기: \(bridge.bluetoothHosts)대 · \(bridge.calibrated ? "보정됨" : "보정 필요")")
                        Text(bridge.movementDescription)
                            .font(.footnote).foregroundColor(.secondary)
                        Button("연결 상태 확인") { Task { await bridge.refreshStatus() } }
                        Button("안내 연결") { bridge.hid.start(); bridge.start() }
                        Button("안내 중지") { voice.stop(); Task { await bridge.stopRemote() } }
                    }
                    Button(showSettings ? "자녀 설정 닫기" : "자녀 설정 열기") { showSettings.toggle() }
                    if showSettings || !bridge.setupComplete {
                    Section(header: Text("보조 iPhone · 실험용 포인터")) {
                        Text("엄마 폰의 AssistiveTouch 포인터를 이동합니다. 자동 클릭은 하지 않습니다. 앱을 앞에 켜 두세요.")
                        Button("Bluetooth 광고 시작") { bridge.hid.start() }
                        TextField("HTTPS command URL", text: $bridge.endpoint)
                            .textInputAutocapitalization(.never).autocorrectionDisabled()
                        SecureField("보조폰 연결 토큰", text: $bridge.token)
                        Button("설정 저장") { if bridge.saveSettings() { showSettings = false } }
                        Button("서버 연결") { bridge.start() }
                        Button("중지") { bridge.stop() }
                    }
                    Section(header: Text("실기 보정 · 자동 정확도 미검증")) {
                        Text("엄마 폰의 방향과 포인터 속도를 고정하세요. 아래 버튼으로 포인터를 왼쪽 위 끝에 둔 뒤 기준을 확인하세요. 폭/높이는 같은 속도로 측정한 HID 이동 count입니다.")
                        HStack {
                            Button("←") { bridge.nudge(dx: -80, dy: 0) }
                            Button("↑") { bridge.nudge(dx: 0, dy: -80) }
                            Button("↓") { bridge.nudge(dx: 0, dy: 80) }
                            Button("→") { bridge.nudge(dx: 80, dy: 0) }
                        }.buttonStyle(.borderless)
                        Stepper("화면 폭 count: \(Int(bridge.widthCounts))", value: $bridge.widthCounts, in: 100...10000, step: 10)
                        Stepper("화면 높이 count: \(Int(bridge.heightCounts))", value: $bridge.heightCounts, in: 100...10000, step: 10)
                        Button("포인터 왼쪽 위 기준 확인") { bridge.confirmOrigin() }
                        Text(bridge.calibrated ? "보정됨" : "보정 필요")
                    }
                    }
                }.navigationTitle("Phone Guide Bridge")
            }
            .onChange(of: phase) { value in
                if value != .active { bridge.stop() }
                if value == .background { voice.stop() }
            }
            .onChange(of: bridge.widthCounts) { _ in bridge.invalidate() }
            .onChange(of: bridge.heightCounts) { _ in bridge.invalidate() }
            .onChange(of: voice.transcript) { value in if !value.isEmpty { goal = value } }
            .onChange(of: bridge.status) { value in voice.say(value) }
        }
    }
}
