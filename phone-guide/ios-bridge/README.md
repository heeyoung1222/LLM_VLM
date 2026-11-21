# 보조 iPhone → 실제 iPhone 안내 포인터 프로토타입

2026-11-21 갱신: GitHub Actions 실행 44915793539에서 실제 Apple SDK 컴파일, Swift 계약 검사, unsigned IPA 생성이 통과했습니다. 이전에 적은 Windows 로컬 정적 검사만 가능하다는 제한은 클라우드 빌드로 해소했습니다. 무료 서명·설치·BLE 실기·포인터 정확도는 아직 검증하지 않았습니다.

PC가 HTTPS로 제공하는 명령을 보조 iPhone이 polling하고 BLE HID 상대 마우스 이동으로 전달합니다. 대상 iPhone의 실제 카카오톡 위에 **AssistiveTouch 시스템 포인터**가 보이는 경로를 실험합니다. 별도 그림 오버레이가 아니며 색/모양은 대상 iPhone 설정에 따릅니다. 클릭·터치·키 입력은 전송하지 않습니다. 화면 캡처는 이 앱에 없으며 별도 입력 경로가 필요합니다.

## 현재 검증 상태와 현실적 제약

Windows에서 소스/프로토콜 정적 검사까지만 했습니다. Swift 컴파일러·Xcode·실기 BLE가 없어 **빌드, 서명, 설치, 페어링, 좌표 정확도는 검증하지 못했습니다.** BT Remote의 공개 BLE 구현을 재사용한 실험 소스이며 모든 iOS 버전에서의 지원을 보장하지 않습니다.

Windows와 iPhone 두 대만으로 이 수정 앱을 공식 Xcode 경로로 빌드/설치할 수는 없습니다. 학교/지인의 호환 Mac을 빌려 사용하면 하드웨어 구매 없이 시도할 수 있지만 현재 Mac 접근 가능 여부는 확인되지 않았습니다. 기존 App Store BT Remote에는 이 네트워크 명령 기능이 없습니다.

Apple 공식 안내: [Xcode 시스템 요구사항](https://developer.apple.com/xcode/system-requirements/), [무료 Personal Team 설치 제한](https://developer.apple.com/help/account/basics/about-your-developer-account/). 무료 Apple Account로 자기 기기에 테스트 설치 가능하며 프로비저닝은 7일 뒤 만료되어 재빌드/설치가 필요합니다. App Store/TestFlight 배포와 구분해야 합니다. 서드파티 Windows 서명 도구 성공을 주장하지 않습니다.

## Mac에서 프로젝트 만들기

1. 호환 Xcode(Swift 6 도구체인)를 설치하고 iOS App / SwiftUI 프로젝트 `PhoneGuideBridge`를 만듭니다. 배포 대상 iOS 16+, App Swift Language Mode 5로 설정합니다.
2. 생성된 App/ContentView 파일을 프로젝트에서 제거하고 `Sources/*.swift` 전체를 앱 타깃에 추가합니다.
3. File → Add Package Dependencies → Add Local로 `vendor/BTHIDKit`를 추가하고 BTHIDKit product를 앱 타깃에 연결합니다. vendor 내부 파일을 별도로 앱 타깃에 추가하면 안 됩니다.
4. 앱 Info.plist File을 이 폴더 `Info.plist`로 지정하고 Generate Info.plist File=No로 설정합니다. Bundle Identifier는 자기 고유 값, Signing Team은 Personal Team을 선택합니다. Bluetooth Always Usage Description 포함 확인. Background Modes는 켜지 않습니다.
5. 보조 iPhone 연결, 신뢰/Developer Mode 안내를 따른 뒤 Xcode Run. Simulator에서는 BLE 실기 검증을 할 수 없습니다.

## 실기 순서

1. 보조폰에서 Bluetooth 광고 시작. 대상폰 Bluetooth 설정에서 `Phone Guide Pointer` 페어링을 시도하고 접근성 → 터치 → AssistiveTouch를 켭니다. 한 대상만 연결하세요. 권한 거부/페어링 실패 시 중단하고 로그를 확인합니다.
2. PC relay의 신뢰되는 HTTPS `/command` 주소와 보조폰 전용 Bearer token을 입력하고 서버 연결. 자체서명 인증서 우회 기능은 없습니다. LAN 주소 사용 시 로컬 네트워크 권한이 필요할 수 있습니다.
3. 대상폰 화면 방향·확대·포인터 속도 고정. 보조폰 방향 버튼은 ±80 HID counts씩 이동하며 매번 보정을 무효화합니다. 화면 좌상단→우측/하단 이동에 필요한 count를 실제로 측정해 폭/높이에 입력합니다. 화면 크기 픽셀을 그대로 넣는 방식이 아닙니다. 다시 좌상단에 둔 뒤 기준 확인.
4. 새 화면/frame 명령으로 이동을 확인합니다. 사람이 대상폰에서 직접 누릅니다. 수동 포인터 이동·속도/방향 변경·재연결 후에는 반드시 다시 보정합니다. OS 포인터 가속/통지 유실/가장자리 효과로 오차가 날 수 있어 정확한 동그라미 위치는 아직 완료 기준 미충족입니다.

## 공유 계약

`GET https://host/command`, Authorization Bearer. HTTP 200 JSON, HTTP 204는 이동만 중지하고 추정 위치를 유지합니다. 리다이렉트 거부. `POST /ack {"command_id":"..."}`는 수신 확인만 하며 이동 성공을 뜻하지 않습니다.

```json
{"v":1,"frame_id":12,"command_id":"unique-12","expires_at":1795200008,"action":"move","target":[430,210],"text":"프로필 편집을 눌러 주세요."}
```

action은 move/clear/wait만 허용. clear/wait는 남은 이동을 취소하고 CoreBluetooth가 수락한 chunk까지의 추정 위치를 유지합니다. 다음 move는 그 위치에서 이어갑니다. 시스템 포인터를 숨기는 API가 아니므로 clear는 기존 포인터 삭제를 보장하지 않습니다. move target은 정수 0..1000 두 개. 버전·shape 오류, 만료, 15초보다 먼 만료, 이전 frame은 폐기합니다. 유효 ID 중복 재실행 금지(세션 최대 10000, 초과 시 중단). 서버 세션 변경 시 서버 연결부터 다시 시작하세요. 기기 시계 동기화 필요. 최대 16KB 응답, 4초 timeout, 0.75초 간격 polling, foreground 해제/연결 실패 시 중지 또는 재보정. 새 move는 이전 이동을 취소하고 마지막 수락 chunk의 추정 위치에서 새 목표로 이동합니다. BLE 수락은 대상 포인터 도착 확인이 아니며 OS 가속·유실 오차는 별도 실측이 필요합니다. clear는 포인터를 현재 위치에 두며 park 이동은 하지 않습니다. 화면에서 사라지는지는 iOS 자동 숨김 설정에 따릅니다. 버튼 비트는 항상 0입니다.

## 라이선스

`vendor/BTHIDKit`는 jqssun/darwin-bt-remote의 원본을 포함했고 HIDPeripheral.swift에 sendIfReady를 추가했습니다(2026-11-21). 기존 pending 덮어쓰기 경로를 쓰지 않고 CoreBluetooth가 수락한 경우만 count를 갱신합니다. 정확한 revision은 UPSTREAM.txt, AGPL 전문은 vendor/LICENSE. 새 Swift 통합 코드도 AGPL-3.0-or-later입니다. 수정/배포/네트워크 사용 시 해당 라이선스의 소스 제공 의무를 검토하고 이 소스·라이선스·수정 내역을 함께 제공하세요.

## 남은 실기 완료 조건

페어링 성공, 앱 foreground 유지, 만료/중복/과거 frame 이동 0회, clear/네트워크 끊김 즉시 취소, 9개 화면 지점 오차 측정, 실제 탭 이후 재보정 흐름, 회전/재연결 때 안전 중단을 기기에서 확인해야 합니다. 현재는 승인된 개발 범위의 소스 준비 단계입니다.

## 재현 가능한 unsigned 빌드 (Mac/cloud macOS runner)

무료 오픈소스 XcodeGen 설치 후 이 폴더에서 xcodegen generate, 이어 xcodebuild -project PhoneGuideBridge.xcodeproj -scheme PhoneGuideBridge -sdk iphoneos -configuration Debug CODE_SIGNING_ALLOWED=NO build를 실행합니다. 이 결과는 unsigned이므로 iPhone 설치를 증명하지 않습니다. cloud runner의 무료 할당량/공개저장소 정책은 별도 확인해야 하며 여기서 실행하지 않았습니다. 실제 설치는 Personal Team signing을 설정하고 Xcode Run을 사용하세요.

## 음성·설정 보강

보조폰에서 한국어 음성을 인식해 글 입력란에 표시하고, 사용자가 확인 후 시작을 누르면 `POST /goal {"goal":"카카오톡 프로필 사진 바꾸기"}`를 전송합니다. 지원 범위는 프로필 사진 변경뿐입니다. `GET /status`로 source_age_ms/active를 확인하고 `POST /stop {}`으로 서버 안내를 중지합니다. 음성은 지원 기기에서 on-device를 우선 사용하지만 미지원 시 Apple 인식 서버를 사용할 수 있음을 화면·권한 설명에 표시했습니다. 30초 제한, 권한 거부/마이크 오류 시 글 입력, 한국어 TTS, 연속 동일 안내/30초 내 반복 문장 읽기 억제가 있습니다. 음성 인식 결과는 자동 실행하지 않습니다.

HTTPS 주소와 보정 폭/높이는 UserDefaults, 토큰은 기기 한정·잠금 해제 상태 Keychain에 저장합니다. 저장 후 자녀 설정은 접히며 다시 열 수 있습니다. 보정 완료 상태/포인터 위치는 영구 복원하지 않습니다. 재연결 후 오래된 위치 추정으로 자동 이동하는 것을 막기 위해 기준 확인이 필요합니다. 자동 보정은 대상 포인터를 실시간 관측할 경로가 없으므로 해결했다고 주장할 수 없습니다. 매 프레임 clear/wait는 보정을 유지하므로 정상 연결 동안 자동 연속 안내는 가능합니다.

clear/wait/204/이동 실패는 빨간 중지 상태와 한국어 음성으로 이전 포인터를 눌러서는 안 된다고 알립니다. 시스템 포인터는 현재 위치에 남고 OS 자동 숨김 설정에 의존합니다. 숨김·절대 위치 정확도·음성 권한/오디오 동작은 실제 iPhone에서 미검증입니다.
