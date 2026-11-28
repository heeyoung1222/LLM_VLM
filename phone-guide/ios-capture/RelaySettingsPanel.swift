import SwiftUI

struct RelaySettingsPanel: View {
    let guidanceActive: Bool
    @State private var address = ""
    @State private var message = ""
    @State private var available = false
    @Environment(\.scenePhase) private var scenePhase

    private var broadcastBundle: Bundle? {
        guard let plugins = Bundle.main.builtInPlugInsURL else { return nil }
        return Bundle(url: plugins.appendingPathComponent("PhoneGuideBroadcast.appex"))
    }

    var body: some View {
        DisclosureGroup("연결 설정") {
            VStack(alignment: .leading, spacing: 12) {
                Text("주소가 바뀌면 새 앱 대신 여기에서 연결 주소를 저장하세요.")
                TextField("https://서버주소", text: $address)
                    .keyboardType(.URL).textInputAutocapitalization(.never)
                    .disableAutocorrection(true).textFieldStyle(.roundedBorder)
                    .disabled(guidanceActive || !available)
                Text("안내와 화면 방송을 종료한 뒤 변경하세요. 저장 후 안내와 방송을 다시 시작하세요.")
                    .font(.footnote)
                Button("연결 주소 저장") { save() }
                    .disabled(guidanceActive || !available)
                Button("설정 전달 확인") { refresh() }
                Text(message).font(.footnote)
            }.padding(.top, 8)
        }
        .onAppear { refresh() }
        .onChange(of: scenePhase) { phase in if phase == .active { refresh() } }
    }

    private func refresh() {
        guard let bundle = broadcastBundle else {
            available = false
            message = "화면 방송 기능을 찾지 못했어요. 개발팀에 이 문구를 알려주세요."
            return
        }
        do {
            _ = try SharedRelaySettings.availability()
            available = true
        } catch {
            unavailable(error)
            return
        }
        do {
            let settings = try SharedRelaySettings.load(bundledConfiguration: bundle)
            address = settings.baseURL.absoluteString
            if (try? SharedRelaySettings.readAcknowledgement()) == settings.revision {
                message = "화면 방송이 현재 연결 설정을 읽은 것을 확인했어요."
            } else if settings.origin == .bundled {
                message = "현재 설치된 기본 주소를 사용 중이에요. 새 주소를 저장할 수 있어요."
            } else {
                message = "주소가 저장됐어요. 방송을 다시 시작한 뒤 설정 전달을 확인하세요."
            }
        } catch {
            message = "저장된 주소를 읽지 못했어요. 새 연결 주소를 입력해 저장해주세요."
        }
    }

    private func save() {
        do {
            let saved = try SharedRelaySettings.save(baseURL: address.trimmingCharacters(in: .whitespacesAndNewlines))
            address = saved.baseURL.absoluteString
            message = "저장했어요. 안내와 화면 방송을 다시 시작하세요."
        } catch {
            message = "저장하지 못했어요. 공유 상태와 https 연결 주소를 확인하세요."
        }
    }

    private func unavailable(_ error: Error) {
        available = false
        switch error {
        case SharedRelaySettings.SettingsError.invalidGroup:
            message = "앱의 공유 그룹 정보를 확인하지 못했어요. 개발팀 확인이 필요합니다."
        case SharedRelaySettings.SettingsError.unavailableContainer:
            message = "앱의 공유 저장 공간에 접근하지 못했어요. 개발팀 확인이 필요합니다."
        default:
            message = "연결 설정 준비에 실패했어요. 개발팀 확인이 필요합니다."
        }
    }
}
