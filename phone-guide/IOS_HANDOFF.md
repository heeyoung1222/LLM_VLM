# 실제 아이폰 원격 안내 — 계정·기기 검증 인계

## 2026-11-21 빌드 검증 갱신

새 비공개 저장소 `heeyoung1222/LLM_VLM`의 `codex/iphone-prototypes`에 소스 업로드를 완료했습니다. Actions [실행 44915793539](https://github.com/heeyoung1222/LLM_VLM/actions/runs/44915793539)에서 두 앱 컴파일·Swift 계약 검사·unsigned IPA 생성이 모두 통과했고 방송 확장의 버전을 맞췄습니다. 계산 무료 사용량 잔여와 Actions 초과 지출 $0 차단은 계정 화면에서 읽어 확인했으며 설정 변경은 하지 않았습니다. 아래의 클라우드 실행 인증이 없다는 이전 제약은 해소됐습니다. 무료 계정으로 서명·설치하고 실제 카카오톡을 안내하는 검증은 남아 있습니다.

## 완료 여부

소스와 Windows 검증 도구를 준비한 상태이며 설치 가능한 서명 앱, 실제 카카오톡 자동 안내 완료본이 아니다. 실제 두 기기에서 확인된 것은 기존 BT Remote의 수동 포인터 이동·터치다. 자녀가 지속적으로 원격 조작하는 방식은 완료 기준에 포함하지 않는다. 부모님 쪽 주 아이폰·보조 아이폰은 Bluetooth 범위 안에 두며 PC는 원격 HTTPS로 통신하도록 구성한다. Android 구현은 별도로 유지한다.

## 개발팀이 준비한 무료 빌드 경로

`python prepare_ios_build.py`가 개인 설정·토큰·기존 프로젝트 데이터 없이 `build/iphone-source-review.zip`을 만든다. ZIP에는 두 앱 소스, AGPL 라이선스, XcodeGen 설정, GitHub Actions workflow, 로컬 IPA 설정 도구와 SHA256 목록만 있다. 저장소 업로드·공개·계정 로그인·유료 등록은 자동으로 수행하지 않는다.

승인된 비공개 저장소에 소스를 올려 표준 macOS runner에서 두 앱 컴파일과 Swift 계약 검사를 실행해 통과했다. 원격 artifact는 하루 보관 뒤 만료될 수 있으나 로컬 `build/ios-run-44915793539/`에 unsigned IPA 두 개를 보관했다. 다시 빌드할 때도 무료 잔여 사용량과 초과 지출 차단을 확인한다. 큰 runner를 선택하지 않는다.

빌드가 통과하면 하루 보관되는 `unsigned-prototypes-NOT-installed` artifact를 내려받는다. Capture IPA에는 비활성 예시 주소만 들어 있어 바로 방송에 사용할 수 없다. `configure_capture_ipa.py <unsigned-input.ipa> <new-configured.ipa> --endpoint https://HOST/frame`로 **PC 안에서** source 토큰을 입력한다. 이 도구는 서명 전 확장 Info.plist만 바꾸며 Apple 계정·비밀번호를 받지 않는다. 서명된 IPA 수정은 거절한다. 설정 후 IPA는 개인 연결 토큰을 포함하므로 공개 저장소·공개 artifact로 올리지 않는다.

## 사용자만 직접 할 수 있는 작업

저장소 인증·빌드는 개발팀이 처리했다. 남은 소유자 작업은 Apple 구성 요소 설치의 Windows 관리자/약관 승인, Apple 계정 인증, USB 연결·컴퓨터 신뢰·개발자 모드, 무료 서명 도구의 기기 설치 승인과 화면 방송 시작 동의다. Apple 암호를 채팅이나 코드에 적지 않는다. AltStore Classic의 Windows 공식 설치 절차에 따라 검증하며 방송 extension을 제거하면 화면 입력 기능이 없어지므로 유지해야 한다. 사용자가 두 기기에서 무료 서명 앱 실행과 iPhone 16 방송 수신, 수동 포인터 이동을 확인했다. 자동 안내 정확도는 아직 실기 검증 전이다. Personal Team 7일 갱신 부담을 숨기거나 영구 무료 배포처럼 설명하지 않는다.

## 설치 후 개발팀과 확인할 순서

1. 주 폰에서 방송 시작→실제 카카오톡으로 전환→새 프레임 자동 수신 증거. 수동 캡처 업로드는 사용하지 않는다.
2. 보조 폰에서 요청 음성·명령 수신→9개 위치 포인터 오차 측정. 포인터 속도·회전·연결을 바꿨을 때 잘못된 안내를 중지하는지 확인한다. BLE 큐 수신 ACK와 실제 포인터 도착은 다르다.
3. PC와 부모님 쪽 Wi-Fi를 분리해 인터넷 왕복 시험. 터널 종료/재접속/화면 잠금/앱 복귀/방송 중단을 확인한다.
4. 실제 카카오톡의 글자·아이콘 탐지와 사진 선택 대기→미리보기→사용자 완료 확인을 검증한다. 현재 글자 없는 버튼 위치를 추정해서 표시하지 않는다.
5. clear/wait는 시스템 커서를 숨기지 못한다. 보조 폰에서 이전 커서를 누르지 말라는 음성·화면 경고를 주지만, 어르신에게 충분한지는 별도 사용성 검증이 필요하다.

## 남은 개발 제약

아이폰 자동 포인터 정밀 보정, 글자 없는 아이콘의 신뢰할 수 있는 탐지, 최종 결과 확인, 캡처 앱 설정을 무료 서명 제약 안에서 매번 재설치 없이 변경하는 UX는 완료하지 못했다. 현재 capture endpoint를 바꾸려면 IPA 재설정·재서명/설치가 필요하다. 인증·실기 확인 없이 "모든 개발 완료, 사용자 확인만 남음"으로 보고하지 않는다.

공식 참고: [AltStore Windows](https://faq.altstore.io/altstore-classic/how-to-install-altstore-windows), [Apple 무료 계정](https://developer.apple.com/help/account/basics/about-your-developer-account/), [GitHub Actions 과금](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## 2026-11-24 실제 화면 보강

현재 카카오톡의 오른쪽 위 프로필 편집과 아래 나와의 채팅·새 게시물 배치를 OCR 상자로 확인한다. 말풍선이 ㅇ으로 인식되는 경우를 제한적으로 허용한다. 실제 제공 화면의 탐지와 회귀 검사 55건이 통과했다. 개인 사진은 저장소에 넣지 않았다.

Capture 0.2는 ReplayKit 콜백 안에서 JPEG 인코딩을 끝내며, 메모리의 마지막 JPEG를 1초 간격으로 전송한다. 정지 화면의 전송 유지 목적이며 반복 전송은 새 화면 캡처의 증거가 아니다. 일시정지·종료 때 캐시와 요청을 폐기한다. 네이티브 빌드와 기기 재설치 후 정지 화면 유지·화면 전환·방송 종료 시험이 필요하다.
