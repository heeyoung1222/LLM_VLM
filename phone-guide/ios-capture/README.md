# 실제 iPhone 화면 입력 — 컴파일 통과, 실기 미검증

2026-11-21 GitHub Actions 실행 44915793539에서 실제 Apple SDK로 컴파일하고 unsigned IPA를 생성했습니다. 앱/방송 확장의 버전 일치도 확인했습니다. 아래 Windows 환경 설명은 로컬 제약이며 클라우드 빌드를 실행하지 않았다는 의미가 아닙니다. 무료 서명·기기 설치·실제 화면 전송은 여전히 미검증입니다.

ReplayKit Broadcast Upload Extension이 사용자가 시작한 화면 공유의 비디오 프레임을 HTTPS relay `/frame`으로 전송합니다. 앱을 벗어나 실제 카카오톡을 열어도 방송이 진행되는 동안 입력을 받을 수 있도록 설계했습니다. 마이크·앱 오디오는 전송하지 않습니다. 프레임은 JPEG 최대 1024px, 최대 초당 한 장, 동시 요청 한 개입니다. 서버가 혼잡하면 다음 프레임으로 재시도합니다. 메모리 원본만 처리하며 사진 보관함에 저장하지 않습니다.

`Private.example.xcconfig`를 `Private.xcconfig`로 복사해 서버 주소와 source 전용 토큰을 설정합니다. macOS + Xcode + XcodeGen에서 `xcodegen generate`, `xcodebuild -project PhoneGuideCapture.xcodeproj -scheme PhoneGuideCapture -configuration Release -sdk iphoneos -derivedDataPath build CODE_SIGNING_ALLOWED=NO build`로 unsigned 앱 빌드를 시도합니다. 이 Windows 환경에는 Apple SDK가 없으므로 컴파일 및 서명 검증은 실행하지 못했습니다. unsigned 앱은 그대로 설치할 수 없습니다. 무료 계정의 확장 포함 재서명과 설치 가능 여부를 확인하기 전까지 배포 가능한 앱으로 간주하지 않습니다.

앱 그룹 권한에 의존하지 않도록 연결 정보는 확장 Info.plist에 빌드 시 포함합니다. 현재는 사용자가 앱에서 주소를 바꿀 수 없습니다. 토큰이 포함된 앱·설정 파일·빌드 산출물은 공개 저장소나 공개 Actions artifact로 올리지 않습니다. 자녀의 최초 설정 후 음성으로 목표를 바꾸는 기능, 부모님 폰의 음성 출력, 상태 UI는 아직 연결되지 않았습니다. 개발용 목표는 카카오톡 프로필 사진 변경으로 고정합니다.

추가로 `../configure_capture_ipa.py`를 사용하면 비활성 예시 설정으로 클라우드 컴파일한 **unsigned IPA**를 내려받아 Windows 안에서 확장 Info.plist에 서버 주소와 source 토큰을 넣을 수 있습니다. 토큰을 클라우드 빌드에 보낼 필요가 없습니다. 설정 후에는 별도로 서명·설치해야 하며 이 단계는 검증하지 못했습니다. 보조폰 앱의 음성 목표 `/goal`이 capture의 고정 목표보다 우선하도록 relay를 보강했으며 음성 입력·출력은 보조폰 소스에 구현했습니다. 실제 두 기기 동시 동작은 미검증입니다.

화면 공유를 앱이 몰래 자동 시작할 수 있다고 가정하지 않습니다. 방송 종료·기기 재시작 후에는 iOS의 사용자 시작 동의가 필요합니다. 새 프레임 중단 시 relay 명령은 만료되어야 합니다. 실제 앱 전체화면 캡처, 세로/가로 회전, 잠금·복귀, 네트워크 전환, 확장 메모리 제한, 화면 공유 중 음성·Bluetooth 동시 동작을 실제 기기에서 확인해야 합니다. 서버·보조 아이폰은 인터넷 HTTPS로 통신하므로 같은 Wi-Fi를 요구하지 않지만 보조 아이폰과 대상 아이폰 사이에는 Bluetooth 거리가 필요합니다.
