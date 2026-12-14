> **과거 개발 기록:** 당시 상태를 보존한 문서입니다. 최종 현황은 루트 README와 docs/EVALUATION.md를 우선하세요.

# 지금 뭐 눌러?

멀리 사는 부모님의 실제 휴대폰 화면을 읽고 누를 위치와 한국어 음성으로 안내하는 개발 시제품입니다.

- iPhone 16: ReplayKit 화면 입력
- 보조 iPhone 13: 음성 요청·안내, Bluetooth 시스템 포인터 이동
- PC: 로컬 OCR/VLM과 인증 중계

현재는 소스 단계이며 자동 안내의 실제 기기 검증은 완료하지 않았습니다. 기존 BT Remote의 수동 포인터 연결 성공과 구분합니다.

## 빌드

Actions의 Compile iPhone prototypes를 수동 실행합니다. 비공개 저장소는 무료 잔여 한도와 초과 과금 차단을 확인한 후에만 실행하세요. 자동 push 실행은 설정하지 않았습니다.

빌드 성공 시 unsigned IPA 두 개가 제공됩니다. 서명·설치·실기 시험은 별도입니다. 캡처 IPA는 비활성 설정으로 빌드하며 개인 토큰은 PC에서 configure_capture_ipa.py로 넣습니다. Apple 계정은 코드나 Actions에 입력하지 않습니다.

절차와 미해결 항목은 [인계 문서](../../phone-guide/IOS_HANDOFF.md), 라이선스는 [보조폰 문서](../../phone-guide/ios-bridge/README.md)를 확인하세요.

## Windows 검사

Python에 Pillow, rapidocr, onnxruntime을 설치한 뒤 phone-guide 폴더에서 python -m unittest test_iphone_relay.py test_ios_guidance.py test_configure_capture_ipa.py test_guide_contract.py 를 실행합니다. 모의·계약 테스트는 실제 iPhone 또는 VLM 정확도 검증과 다릅니다.

## 확인한 빌드 결과

2026-11-21 GitHub Actions [첫 실행](https://github.com/heeyoung1222/LLM_VLM/actions/runs/44915547705)에서 두 iOS 앱 컴파일, Swift 계약 검사, unsigned IPA 생성이 통과했습니다. 방송 extension 포함도 확인했습니다. 무료 서명·설치·실제 카카오톡 자동 안내는 아직 검증하지 않았습니다.

이 계정의 무료 잔여 계산량과 Actions 초과 지출 $0 차단을 화면에서 확인한 후 실행했습니다. 설정은 변경하지 않았습니다.

## 2026-11-23 설치 전 준비

AltServer 사용자 폴더 설치, 공식 Apple 설치 파일 서명·해시, unsigned IPA 패키지를 확인했습니다. 서버의 첫 OCR 초기화 지연을 수정했고 실제 HTTP/외부 HTTPS의 합성 안내·대기·중지 검증과 회귀46건이 통과했습니다. 실제 아이폰·무료 서명 성공과는 구분합니다. [개발팀 선행 결과](../../phone-guide/INSTALL_PREPARATION.md)를 참고하세요. 개인 토큰·설정한 IPA·설치 파일은 이 저장소에 넣지 않았습니다.

## 2026-11-24 실기 중 수정

사용자가 두 iPhone의 실제 앱 설치, ReplayKit 화면 수신, Bridge 방향키에 따른 포인터 이동을 확인했습니다. 전체 AI 안내는 아직 통과하지 않았습니다. 한글 등록 이름 오류3009는 unsigned IPA의 앱/확장 표시 이름을 ASCII로 바꾸어 설치 성공을 확인했습니다. 화면 공유 버튼 대비/크기 수정은 소스에만 반영했으며 현재 설치본에는 반영하지 않았습니다. 화면의 작은 변화로 분석이 계속 폐기되는 문제는 실제 OCR 근거 두 영역을 현재 프레임에서 재검증하여 완화하고, 영역 변화/목표 변경/종료 시 취소합니다. 관련 검사54건 통과, 실제 카카오톡 자동 이동은 재검증 대기입니다. 이미지를 파일로 저장하지 않으며 비교에 필요한 최신/근거 이미지만 메모리에서 유지합니다. 완료 후 설정 복원은 RESTORE_AFTER_PROJECT.md를 따릅니다.
