# iPhone 화면 입력 및 PiP 안내

[소개](../../README.md) · [실행](../../docs/SETUP.md) · [구조](../../docs/ARCHITECTURE.md)

최종 iPhone 16 기능 검증에 사용한 앱·방송 확장입니다. 소스 버전은 **0.12 (12)**입니다. 사용자가 시작한 방송을 PC로 보내고 같은 iPhone의 PiP에 안내를 표시합니다.

| 파일 | 역할 |
| :--- | :--- |
| `CaptureApp.swift` | 홈·시작·종료·표시 시험·캡처 모드 |
| `SampleHandler.swift` | 화면 JPEG 전송 |
| `CaptureRelayFeed.swift` | 세션·안내 수신 |
| `GuidanceFrameFactory.swift` | 화면·확대·문구 영상 |
| `PiPGuidanceController.swift` | AVKit PiP 제어 |
| `SharedRelaySettings.swift` | App Group origin 저장·확장 전달 |
| `RelaySettingsPanel.swift` | 주소·전달 상태 UI |
| `Tests/` | 프레임·모드·설정 검사 |
| `project.yml` | 타깃·확장·entitlement |

macOS·Xcode·XcodeGen에서 예시를 `Private.xcconfig`로 복사·비공개 설정 후 `bash build-unsigned.sh`를 실행합니다. unsigned는 Apple 서명·설치 성공을 뜻하지 않습니다. App Group 서명·등록이 필요합니다.

토큰은 확장 설정에 포함되고 origin은 공유 설정으로 변경합니다. 완전한 무재설치 주소 재연결은 실기 검증이 남아 있습니다. 일반·발표 캡처 모드는 구분하며 캡처 모드에서는 안내창 마스킹을 수행합니다. 오디오 전송·다른 앱 자동 조작은 없습니다.
