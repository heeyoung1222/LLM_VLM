# 지금 뭐 눌러?

멀리 사는 부모님의 실제 휴대폰 화면을 읽고 누를 위치와 한국어 음성으로 안내하는 개발 시제품입니다.

- iPhone 16: ReplayKit 화면 입력
- 보조 iPhone 13: 음성 요청·안내, Bluetooth 시스템 포인터 이동
- PC: 로컬 OCR/VLM과 인증 중계

현재는 소스 단계이며 자동 안내의 실제 기기 검증은 완료하지 않았습니다. 기존 BT Remote의 수동 포인터 연결 성공과 구분합니다.

## 빌드

Actions의 Compile iPhone prototypes를 수동 실행합니다. 비공개 저장소는 무료 잔여 한도와 초과 과금 차단을 확인한 후에만 실행하세요. 자동 push 실행은 설정하지 않았습니다.

빌드 성공 시 unsigned IPA 두 개가 제공됩니다. 서명·설치·실기 시험은 별도입니다. 캡처 IPA는 비활성 설정으로 빌드하며 개인 토큰은 PC에서 configure_capture_ipa.py로 넣습니다. Apple 계정은 코드나 Actions에 입력하지 않습니다.

절차와 미해결 항목은 [인계 문서](phone-guide/IOS_HANDOFF.md), 라이선스는 [보조폰 문서](phone-guide/ios-bridge/README.md)를 확인하세요.

## Windows 검사

Python에 Pillow, rapidocr, onnxruntime을 설치한 뒤 phone-guide 폴더에서 python -m unittest test_iphone_relay.py test_ios_guidance.py test_configure_capture_ipa.py test_guide_contract.py 를 실행합니다. 모의·계약 테스트는 실제 iPhone 또는 VLM 정확도 검증과 다릅니다.

## 확인한 빌드 결과

2026-11-21 GitHub Actions [첫 실행](https://github.com/heeyoung1222/LLM_VLM/actions/runs/44915547705)에서 두 iOS 앱 컴파일, Swift 계약 검사, unsigned IPA 생성이 통과했습니다. 방송 extension 포함도 확인했습니다. 무료 서명·설치·실제 카카오톡 자동 안내는 아직 검증하지 않았습니다.

이 계정의 무료 잔여 계산량과 Actions 초과 지출 $0 차단을 화면에서 확인한 후 실행했습니다. 설정은 변경하지 않았습니다.
