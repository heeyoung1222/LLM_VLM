# 실제 iPhone 자동 안내: 검증 범위와 준비 조건

2026-11-21 조사. 실기 통과 결과가 아니라 구현 후보와 검증 조건이다. FaceTime 사람이 그리는 주석은 포함하지 않는다.

## 수동 캡처 없는 화면 입력

ReplayKit Broadcast Upload Extension의 `RPBroadcastSampleHandler`가 영상 `CMSampleBuffer`를 받아 JPEG로 변환해 Windows relay로 전송하는 경로는 Apple 공식 API에 근거한다. 사용자가 방송을 시작한 뒤 앱을 전환하는 시스템 방송 경로를 사용한다. [Apple handler](https://developer.apple.com/documentation/replaykit/rpbroadcastsamplehandler), [Apple 방송 보안](https://support.apple.com/en-mide/guide/security/seca5fc039dd/web).

이것은 화면 **입력** 경로이며 다른 앱 위 동그라미를 출력하는 API가 아니다. BLE HID 포인터/별도 브리지와 실제 카카오톡 위 포인터 표시를 추가 입증해야 한다. Relay 테스트 통과만으로 iPhone 원격 자동 안내가 완성됐다고 표현하지 않는다. 보호된 화면, 회전, 잠금·중단, 네트워크 단절은 실기에서 검증해야 한다.

시스템 방송은 사용자의 시작 동작과 시스템 확인을 필요로 한다. 새 방송 세션을 무인으로 시작하거나 확인창을 생략하는 완료 기준을 약속하지 않는다. 매 프레임마다 동의하는 구조는 아니지만 종료·중단 후 새 세션은 사용자가 다시 시작해야 한다. 정확한 OS별 확인 화면은 실기 미검증이다. [Apple 방송 선택 UI](https://developer.apple.com/documentation/replaykit/rpsystembroadcastpickerview).

## Windows만 있는 무료 개발 후보

* GitHub Actions 표준 macOS runner에서 Xcode로 unsigned 앱과 방송 extension을 빌드하는 경로는 가능하다. 공개 저장소 표준 runner는 무료이며 비공개는 포함 사용량과 과금 조건을 확인해야 한다. 저장소 공개와 클라우드 실행은 사용자가 결정한다. [GitHub runner 정책](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job).
* Windows AltServer/AltStore Classic은 Apple Account로 서명·설치하는 절차를 제공한다. Apple 계정 입력, 기기 신뢰, 필요한 개발자 설정은 사용자가 직접 수행해야 한다. 계정 정보는 소스·로그·Actions secrets에 임의로 넣지 않는다. [AltStore Windows 설치](https://faq.altstore.io/altstore-classic/how-to-install-altstore-windows).
* 무료 Personal Team 프로비저닝은 7일 만료이며 주기적인 갱신이 필요하다. extension도 App ID를 소비한다. 방송 extension 포함 IPA의 무료 재서명·설치·실행 및 필요한 entitlement 지원은 **아직 검증하지 않았다**. App Groups 등 유료 제한 기능에 의존하지 않는 구성이 우선이다. [Apple 무료 계정 제한](https://developer.apple.com/help/account/basics/about-your-developer-account), [AltStore extension App IDs](https://faq.altstore.io/altstore-classic/app-ids).

따라서 추가 구입 없이 시도할 후보는 있으나, 무료 cloud build + 무료 sideload + 방송 extension의 조합을 본 프로젝트에서 성공했다고 주장할 수 없다. 현재 Windows 로컬 Python 테스트는 인증·명령 만료·오래된 프레임 차단·불명확/선택 대기·클릭 명령 부재만 검증한다.

## 실제 완료 증거

1. 실제 iPhone에 앱과 extension 설치 → 사용자 방송 시작 → 카카오톡 이동 → 수동 업로드 없이 새 프레임 수신.
2. OCR로 확인한 버튼 좌표에 실제 iPhone 포인터 이동. 자동 클릭은 하지 않고 사용자가 직접 누른다.
3. 사진 고르는 동안 wait/clear 유지. 화면 전환·회전·만료·단절 시 이전 좌표 폐기. 모델 불명확이면 포인터를 새로 이동하지 않는다.
4. 종료 시 전송과 입력 중지, 재시작 동의 절차·7일 만료 및 갱신 확인.

위 항목의 실제 기기 증거는 아직 없다.

## 현재 회귀 검사와 남은 차단 조건

`test_iphone_relay.py`의 12개 검사는 로컬 HTTP와 모의 분석을 사용한다. 역할별 인증, 선택 대기, 만료, 같은 JPEG 연속 입력의 지연 결과 도착, 다른 화면/목표의 이전 결과 폐기, 목표 변경·중지·재개, 병렬 잘못된 입력을 검사했다. 실제 모델 정확도나 iPhone·BLE 도착 정확도 검사가 아니다.

현재 보조 iPhone BLE 브리지 소스의 `clear`/`wait`는 남은 이동을 취소할 뿐 기존 시스템 커서를 지우지 못한다. 따라서 “불명확하면 포인터 제거”가 아니라 “새 이동 금지”로 설명해야 한다. 가속·손가락 터치 후 위치·회전·재접속 보정, 보조 앱 foreground 유지, 실제 BLE HID 페어링·9점 오차 측정은 미검증이다. 소스의 버튼 비트 0은 자동 클릭 의도가 없음을 나타내지만 실제 기기에서 의도하지 않은 클릭 0회도 확인해야 한다.

Windows에서는 Xcode iOS SDK 네이티브 빌드를 직접 실행하지 못한다. 현재 설치 가능한 signed IPA·무료 계정으로 extension 포함 설치·방송 권한·실기 실행 증거가 없어 완료를 막고 있다. unsigned 빌드 성공만으로 이 차단 조건이 해소되지 않는다. 클라우드 저장소 생성/공개, Apple 계정 인증, 기기 신뢰·Developer Mode, 방송 시작과 BLE 페어링은 사용자의 조작이 필요하다.
