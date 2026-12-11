# 지금 뭐 눌러? — 휴대폰 화면 기반 음성 안내

사용자의 실제 iPhone 화면을 읽고, 다음에 누를 위치와 한국어 음성 안내를 제공하는 개발 시제품입니다.

[자료 안내](docs/guide/README.md) · [기존 상세 문서와 개발 이력](docs/guide/history.md)

## 프로젝트 요약

| 항목 | 내용 |
|---|---|
| 입력 기기 | iPhone 16의 ReplayKit 화면 |
| 안내 기기 | iPhone 13의 음성·Bluetooth 포인터 |
| 처리 | PC의 OCR/VLM과 인증 중계 |
| 진행 상태 | 컴파일·화면 수신·포인터 확인 이력은 있으나 전체 자동 안내와 최신 재연결 검증은 미완료 |

## 시스템 구성

iPhone 16 화면 수신 → PC의 화면 인식·안내 판단 → iPhone 13의 음성·포인터 안내 순서로 동작합니다. 실제 사용자 화면에서 관측한 현재 단계에 맞는 행동을 안내하는 것이 목표입니다.

## 현재 증거를 읽는 방법

README의 날짜별 개발 기록은 문서 폴더의 이전 README에 보존했습니다. 최신 상태는 IOS_HANDOFF.md의 위쪽 기록을 먼저 확인합니다. 이 문서에는 0.10 연결 문제와 0.11 수정 전달, 실제 기기 확인 대기가 기록되어 있습니다.

빌드 통과, 서버 프레임 수신, 포인터 이동, 사용자가 보는 안내 성공은 각각 다른 검증입니다. 현재 자료만으로 전체 기능 완료를 주장하지 않습니다.

## 실행과 검증

Actions의 Compile iPhone prototypes는 수동 실행입니다. 실제 실행 전에 계정의 실행 한도와 비용 설정을 확인합니다. unsigned IPA 생성 이후의 서명·설치·기기 검증은 별도 절차입니다.

Windows에서 필요한 라이브러리와 테스트 명령, 앱 설정 방법은 인계 문서 및 원래 README에 보존했습니다. 토큰과 개인 IPA, 사용자 화면은 문서에 첨부하지 않습니다.

## 자료와 코드

| 바로가기 | 용도 |
|---|---|
| [phone-guide/IOS_HANDOFF.md](<phone-guide/IOS_HANDOFF.md>) | 최신 검증 상태와 다음 작업 |
| [phone-guide/ios-capture/README.md](<phone-guide/ios-capture/README.md>) | 화면 캡처 앱 |
| [phone-guide/ios-bridge/README.md](<phone-guide/ios-bridge/README.md>) | 음성·포인터 보조 앱과 라이선스 |
| [phone-guide/INSTALL_PREPARATION.md](<phone-guide/INSTALL_PREPARATION.md>) | 설치 준비와 검사 |
| [phone-guide/RESTORE_AFTER_PROJECT.md](<phone-guide/RESTORE_AFTER_PROJECT.md>) | 설정 복원 |
| [.github/workflows/compile.yml](<.github/workflows/compile.yml>) | 수동 빌드 워크플로 |
