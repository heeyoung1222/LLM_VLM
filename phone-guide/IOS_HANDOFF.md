> **최우선 사용자 지시 — 2026-11-25:** iPhone 우선이다. 실제 검증 가능한 기기는 iPhone 16/13이며 Android를 우선으로 바꾸지 않는다. iPhone 16의 실제 카카오톡에서 동작하는 안내 표시를 검증해야 한다. Android 가상폰 성공과 문서/합성 검사를 iPhone 성공으로 집계하지 않는다. Android 후속 개발·실험은 보류한다. Flutter 전면 전환도 iPhone 표시 경로를 먼저 입증한 뒤 판단한다. 다음 iPhone 후보는 시스템 연속 번호/격자이며, 실제 표시 유지·ReplayKit 포함·직접 터치 후 갱신·음성에 의한 의도치 않은 실행 방지를 각각 검증해야 한다. 현재 성공이 확정된 후보는 아니다.

# 실제 아이폰 원격 안내 — 계정·기기 검증 인계

## 2026-11-26 PiP 실기 확인과 Capture 0.5 보강

### 0.5 실기 결과와 0.6 출력 수정

iPhone16에서 0.5 업데이트 메시지를 수신했고, 실제 카카오톡 편집 후보가 62초/13개 관찰에서 유효하게 유지됐다. 캡처 나이가 58초까지 증가해도 source_state=unchanged로 유지되고, 시계 변경 후 새 캡처도 도착했다. 이것은 서버 안내 유효성의 증거다. 사용자는 작은 창이 실제로도 검정이며 글씨가 전혀 보이지 않는다고 보고했다. PiP 내용 표시 성공은 아니다.

0.6 후보는 preventsCapture=false, BGRA/little-endian 픽셀, DisplayImmediately 샘플 첨부, 2Hz 마지막 렌더 프레임 재출력으로 표시 경로를 보강한다. 원인 하나가 실기로 확정된 것은 아니다. 표시될 안내창에는 청록색 네 면 테두리를 넣고, 서버 OCR/모델 입력에서 그 테두리가 둘러싼 영역만 마스킹한다. 합성 검사에서 이동/축소/부분 재생 컨트롤/단색 사진 거절과 좌표 보존을 확인한다. 실제 창의 리사이즈/가림 조건은 새 실기 게이트다. raw 화면 수신과 안내창 내부 표시는 같은 성공 지표로 취급하지 않는다.

source-view-status는 인증된 출처 역할만 허용하는 엄격한 필드 목록으로 PiP 활성, 레이어 준비/상태/보호 가림, 출력 프레임 수와 수신 안내 수만 보고한다. 이미지·OCR·계정·토큰을 진단에 넣지 않는다. 진단은 이동/클릭을 생성하지 않는다. 다음 검증에서는 ready/obscured/frames/guides와 실제 PiP 글씨/확대 영역을 함께 대조한다.

0.6 Python 98건 통과. 최초 빌드 45827916512는 isReadyForDisplay의 iOS17.4 가용성 검사 누락으로 실패했고 수정했다. 실행 45828106881에서 Capture0.6(6)/Bridge/Swift 계약 검사가 통과했다. build/ios-run-45828106881에 산출물을 보관했다. 서버 수정 적용과 observe 모드 복원, 기존 터널로 개인 설정 IPA 준비를 완료했다. 사용자 기기에 표시되는 글씨 확인은 여전히 남아 있으며 재설치 요청 전에 개발팀 측 다운로드 바이트 일치 검증까지 수행한다.

출력 근거: https://developer.apple.com/documentation/avfoundation/avsamplebufferdisplaylayer/preventscapture ; https://developer.apple.com/documentation/coremedia/kcmsampleattachmentkey_displayimmediately .

사용자가 iPhone16에서 0.4의 작은 PiP 창이 뜬다고 확인했다. 서버 수신 화면에서는 preventsCapture 때문에 PiP 영역이 검은 사각형으로 보이며, 처음에는 상단 편집 버튼을 가렸다. 창을 아래로 옮긴 뒤 상단 편집은 보이지만 아래 나와의 채팅/새 게시물을 가렸다. 실제 OCR의 고유한 상단 ‘프로필 편집’과 중하단 ‘AI 프로필 꾸미기’ 두 상자를 함께 확인하는 경로를 추가했다. 꾸미기 앞 별 아이콘이 > 또는 <로 인식되는 제한된 변형도 허용한다. 실제 수신 화면에서 model_called=false, mode=point, profile_decoration_layout을 확인했다. 원본 사진은 디스크/저장소에 보관하지 않았다. 아직 PiP에 목표 확대가 지속 표시된 실기 성공은 아니다.

0.5는 ReplayKit 콜백에서 즉시 렌더한 독립 CGImage 한 장만 유지하고, 1초 worker가 최신 이미지를 JPEG로 만든다. 이전의 콜백 1초 제한으로 마지막 전환 프레임을 버릴 수 있던 경로를 제거했다. 원래 CMSampleBuffer나 원본 픽셀을 콜백 밖에서 참조하지 않는다. sample_seq/image_seq로 새 화면이 아직 인코딩 중이면 이전 후보를 숨긴다. 같은 캡처 시각을 새 시각으로 바꾸지 않는다.

인증된 0.5 출처의 방송 세션과 최신 샘플/이미지 일치 메시지가 3초 이내 도착할 때만 정지 화면의 시각 안내를 유지한다. 캡처 나이는 그대로 증가하며 fresh=false, display_valid=true, source_state=unchanged와 ‘화면 변화 대기 중’을 표시한다. 이는 새 캡처가 아니라 활성 출처가 보고한 마지막 변경 없는 화면이다. 새 샘플, pause/end, 끊김, 이전 세션의 지연 패킷은 이전 안내를 무효화한다. 중단 콜백 전송은 best effort이므로 서버 lease가 별도로 만료된다. 기존 0.3/0.4 메시지는 이 lease를 만들 수 없다. 모델 한 호출의 8초 예산과 BLE 이동 만료는 늘리지 않는다. 이 수정의 실기 CPU/메모리, 60초 유지, 직접 터치 직후 갱신, 중단 시험은 새 빌드 설치 후 검증해야 한다.

개발 검사: 정지 60초/캡처 나이 보존/단절/인코딩 대기/중단·이전 패킷/세션 변경/구형 클라이언트/역할 분리/느린 분석을 포함한 Python 94건이 통과했다. Actions 실행 45826109599에서 iOS Capture 0.5(5), Bridge, Swift 계약 검사가 통과했다. 로컬 build/ios-run-45826109599에 unsigned 산출물을 보관했다. 기존 실행 중 터널 주소·역할 토큰으로 개인 IPA를 설정했고 외부 다운로드의 SHA256 일치, 서버 health, AltServer 실행을 확인했다. 서버는 observe 모드로 복원했다. 0.5를 iPhone16에 실제 설치하고 60초 안내 유지·터치 후 변경·방송 종료를 확인하는 것은 남아 있다. 주간 잔여는 2026-11-26 작업 중 65%로 확인했으며 잔여 8% 이하 중지 조건을 유지한다. 완료 후 RESTORE_AFTER_PROJECT.md에 따라 개발자 모드·프로젝트 앱 신뢰·AssistiveTouch 등 프로젝트 변경 설정을 복구한다. 기존 VPN은 임의 변경하지 않는다.

공식 수명/렌더 근거: https://developer.apple.com/documentation/replaykit/rpbroadcastsamplehandler/processsamplebuffer(_:with:) ; https://developer.apple.com/documentation/coreimage/cicontext/createcgimage(_:from:format:colorspace:deferred:) .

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

## 2026-11-25 전송 중단 점검

USB로 iPhone 16의 Capture 0.2(2) 설치를 확인했다. 실제 카카오톡 프로필 프레임과 편집 버튼 인식이 서버에 도착했다. 이후 localhost.run 로그에서 무료 대역폭 제한으로 지연 60초/분, 기존 도메인 제거와 새 도메인 발급을 확인했다. 이는 전송 지연과 기존 주소 무효화의 증거이며, iOS 방송 자체 종료 원인은 확정하지 못했다. 프로젝트 관련 신규 crash/JetSam 보고서는 발견하지 못했다.

0.3은 최초 또는 변경 JPEG만 전송하고 서버가 확인한 동일 JPEG는 SHA256 참조와 캡처 시각만 전송한다. 전송 성공 나이와 실제 캡처 나이를 구분하며, 같은 캡처 시각을 재전송해도 안내 만료를 연장하지 않는다. 서버 재시작/목표 변경으로 참조를 잃으면 409 후 새 JPEG를 요구한다. 실패 요청은 최대 16초 재시도 대기를 적용하며 URL·토큰·화면 내용을 기록하지 않는 상태코드/소요시간 로그를 추가했다. 58건 회귀 검사 통과. 네이티브 빌드 및 기기 실증은 별도 확인한다.

무료 임시 도메인은 장시간 원격 지원 기반으로 적합하지 않다. 대역폭 절감이 도메인 자동 변경을 해결하지 않으며, 안정 주소가 확보되기 전 추가 설치를 사용자에게 반복 요청하지 않는다.

## 2026-11-25 시계 차이와 재안내

USB lockdown date와 PC UTC 비교에서 약 4초 시계 차이를 관찰했다. 0.3 frame_id는 발신 시각(epoch ms)이므로 같은 기기 frame_id-captured_at 차이로 전송 시점 캡처 나이를 계산하고 수신 이후 경과를 더하도록 서버를 보정했다. 절대 시계 차이 때문에 TTL이 짧아지는 문제를 피한다. 네트워크 수신 전 지연은 이 추정치에 포함되지 않으며 전송 지연 검증은 별도 필요하다. 정지된 캡처 시각만 반복하는 heartbeat는 여전히 안내 수명을 연장하지 않는다. 시계 차이 회귀 포함 59건 통과.

Bridge는 보정 전에 본 command_id를 seen에 넣어 보정 후 동일 명령을 다시 실행하지 않는다. 이 경우 서버 목표를 새로 발급해 ID를 갱신해야 한다. ACK는 실제 이동 성공 증거가 아니다. 사진 공유 등으로 앱이 백그라운드에 가면 polling과 보정이 중지되는 현재 UX도 남아 있다.

## Bridge 0.2 진단 보강

아이폰 13이 인증된 /bridge-status로 Bluetooth 연결 기기 수, 보정 유효 여부, 명령 ID, 이동 단계, 시도/큐 수락/거부 횟수를 보낸다. PC는 수신 나이도 확인한다. 화면·사진·OCR·토큰·장치 식별자는 진단에 포함하지 않는다. 세션 UUID와 증가 순번으로 뒤늦게 도착한 이전 메시지는 거절한다. 허용 필드 이외 데이터도 거절한다. UI에는 연결/이동 상태를 한국어로 표시하고 서버 응답 표시를 자동 갱신한다. CoreBluetooth 수락은 물리 포인터 도착 증거가 아니다. 진단이 제어 명령을 생성/재실행하지 않도록 검사했다. Python 회귀 검사 62건 통과. 새 Bridge 설치 후 실기 확인이 필요하며 Capture 0.3 재설치는 필요 없다.

Bridge 0.2 추가 수정: 보정/연결이 없어 실행하지 못한 move는 소비(seen 등록)하지 않는다. 기준 확인 뒤에도 아직 유효한 명령이면 한 번 실행하고 등록한다. 만료/잘못된 명령은 계속 거절한다. 보정 전 수신만으로 명령이 사라지는 문제를 줄이며 자동 재보정이나 자동 클릭은 추가하지 않는다.

## 2026-11-25 포인터 표시 실패 이후의 검증 상태

사용자는 자동 가리기를 끈 화면을 제공했고, Bridge 0.2에서 host_count=1, calibrated=true, 전송 시도 85/수락 85/거부 0을 관찰한 뒤에도 포인터가 사라졌다고 보고했다. 표시 유지 성공은 확인하지 못했다. 이후 같은 목표에 대한 상대 이동량이 0이면 send 루프가 실행되지 않은 채 queued가 될 수 있는 경로도 확인했다. 수락/queued를 물리 위치나 표시 유지의 증거로 취급하지 않는다.

사용자에게 보정·설정·설치를 반복 요청하는 대신 PC 조회 전용 진단 화면을 추가했다. loopback 전용 임시 capability URL로 수신 JPEG, 캡처 나이/연결 메시지 나이, OCR 후보 상자, BLE/보정 및 전송 횟수를 대조한다. 이미지·토큰을 로그나 디스크에 남기지 않는다. 브라우저에 역할 토큰을 내보내지 않으며, proxy는 status/preview GET만 허용하고 다른 Host와 경로를 거절한다. UI의 상자는 AI가 찾은 후보이고 실제 iPhone 포인터 표시 여부는 항상 미확인으로 표시한다. 오래된 화면은 이전 수신 화면으로 표시하고 후보 상자를 숨긴다.

서버는 재시작 때 자동 이동을 기본 차단한다. 인증된 /observe는 화면 분석만 수행하며 point 결과도 wait로 변환한다. 일반 /goal 요청은 명시적 안내 시작으로 이동을 허용하므로 검증 중 호출하지 않는다. 조회 API 자체로 이동/클릭/보정은 실행되지 않는다. 출처 역할 토큰이나 인증 없는 사용자는 preview를 볼 수 없다. 중지 시 미리보기 이미지도 폐기한다. 경합·만료·역할 분리·미리보기·loopback proxy를 포함한 검사 68건 통과.

현재 PC 진단 화면에서 실제 프로필 수신과 Bluetooth 연결/보정 데이터 갱신을 확인했다. 포인터 상시 표시의 원인과 해결은 여전히 미확정이다. iOS의 타 앱 위에서 시스템 포인터를 표시·유지했는지 앱이 검증하는 기능은 구현되어 있지 않다. 이 검증을 단순한 큐 수락으로 대체하거나 사용자에게 해결됐다고 보고하지 않는다. 이번 서버/PC 변경은 기존 Capture 0.3 및 Bridge 0.2를 사용하며 휴대폰 재설치를 요구하지 않는다.

## 2026-11-25 대안 검토와 Flutter 판단

팀을 나눠 공식 Apple/Android/Flutter 문서와 기존 구현을 검토했다. Flutter는 공통 UI·접근성 화면·음성 입력 흐름과 코드 재사용에 유용하지만 platform channel/native interop도 결국 각 OS의 공개 API를 호출한다. Flutter로 재작성하는 것만으로 다른 앱 위 iOS 포인터 표시 제한이나 불명확한 실제 표시 상태가 해결되지는 않는다. 먼저 플랫폼별 표시 경로를 입증하고, 그 기능을 Flutter에 연결하는 순서가 적절하다. 기존 앱에 Flutter를 점진적으로 추가할 수 있어 전면 재작성을 시작하지 않았다.

Android14의 별도 실험 패키지 android-assistive-lab(guide.assistive.lab)을 만들었다. 인터넷·자동 클릭·제스처 기능은 없고, 가상 com.kakao.talk의 유일한 ‘프로필 편집’ 접근성 노드 상자로 빨간 타원을 그린다. takeScreenshotOfWindow로 대상 창만 캡처해 자기 오버레이 재캡처를 피하는 구조를 시험했다. 가상 AVD에서 개발팀 테스트 설정으로 접근성 서비스를 활성화했으며 실제 사용자 기기의 승인 절차를 우회한 배포가 아니다. 실제 폰은 명시적 동의가 필요하다.

실제 OS 창/픽셀 검사 결과: 두 화면 캡처 사이 61.43초 동안 타원 유지, 디스플레이 캡처 빨간 픽셀 23,336개, 대상 창 캡처 빨간 픽셀 0개. 타원 안을 가상 사용자 터치로 눌러 fixture EDIT 전환과 기존 타원 제거를 확인했다. 다른 앱 전면에서도 타원이 제거됐다. 근거는 android-assistive-lab/validation-results.json이며, 시험 APK hash와 범위를 기록했다. 이는 실제 카카오톡·어머니 폰·인터넷·AI 전체 안내 성공이 아니다. 모친 기기 버전, 실제 노드 접근성, HTTPS/기기 인증, 음성·원격 전체 경로가 남아 있다. 기존 MediaProjection 구현에는 자기 캡션 재캡처 위험과 인증 없는 /guide가 있어 그대로 외부 공개하지 않는다.

iOS 대안은 공식 Voice Control의 연속 번호/격자 표시를 별도 검증하는 것이다. numbered_guidance.py와 test_numbered_guidance.py는 이미 검출된 번호와 버튼 상자의 유일한 포함 관계, 중복/모호함 거절, 프레임·세션 변경 시 이전 답변 폐기를 합성 데이터로 검사한다. 16건 통과했으며 실제 번호 검출기나 Voice Control 제어가 아니다. KakaoTalk에서 60초 표시, 화면 전환·직접 터치 후 유지, ReplayKit에 번호 포함, 듣기 중지 상태 표시 유지, AI 음성이 자동 터치로 오인되지 않는지 모두 실기 검증 전이다. PiP와 FaceTime을 자율 AI의 임의 위치 오버레이 성공으로 집계하지 않는다.

공식 근거: https://docs.flutter.dev/platform-integration/platform-channels , https://docs.flutter.dev/add-to-app , https://developer.android.com/reference/android/accessibilityservice/AccessibilityService , https://support.apple.com/ko-kr/111778 .
사용자 한도 조건: 주간 잔여 8% 이하에서 작업을 중지하고 현재 상태를 기록한다. 최근 확인은 사용85%, 잔여15%였다.

## 2026-11-25 iPhone 실제 서비스 역추적: PiP 시각 안내 후보

TeamViewer 공식 Visual Guidance KB와 App Store 15.60.1(2024-11-26) 기록에서 화면 방송과 PiP 확대 안내가 iPhone에 제공됨을 확인했다. 공식 KB는 Mobile Device Support add-on 대상이므로 구매 없이 무료로 쓸 수 있다고 보고하지 않는다. 내부 소스/API/entitlement는 비공개여서 우리 구현과 같다고 단정하지 않는다. FaceTime 표시는 Apple 문서상 몇 초 뒤 사라져 지속 표시 근거로 채택하지 않는다.

공개 유사 소스: Chedrian07/afm-screen-translator(MIT)는 ReplayKit→Vision OCR→번역→AVSampleBufferDisplayLayer PiP 위치 지도를 구현한다고 설명한다. App Groups 공유 메모리와 PiP 생명주기, 자기 PiP 재캡처 echo 억제가 중요하다고 명시한다. 소스는 확인했으나 우리 기기에서 원 프로젝트를 실행한 증거는 없다. getsidetrack/swiftui-pipify와 videosdk-live/videosdk-ios-pip-mode-example도 표준 sample buffer PiP 구조의 참고 사례다. 임의 UIWindow로 원래 KakaoTalk 버튼 위에 그리는 방식과 PiP 안 확대 안내는 다르다.

Capture 0.4 후보 소스를 준비했다: 기존 ReplayKit extension과 동일 source-role 설정을 사용하고, host는 source-session/source-preview로 실제 수신 JPEG와 OCR 목표 영역을 받아 공개 AVKit sample-buffer PiP에 축소 화면·확대 영역·설명을 렌더한다. 별도 BLE·보정·보조폰은 이 표시 경로에 필요하지 않다. 카메라 위장, 비공개 API, 새 App Groups 설정을 사용하지 않는다. 자체 layer preventsCapture를 켰지만 PiP에서의 실제 재캡처 제외/검은 가림과 화면 인식 영향은 반드시 실기 확인한다. source-preview는 source-role만 허용하고 다른 기기 진단을 노출하지 않는다. 오래된 입력·실패는 기존 화면/강조를 폐기하는 상태 패널로 전환한다.

첫 실기 게이트: iPhone16 카카오톡 전면에서 PiP 60초 유지, 실제 목표 확대/강조, 직접 터치 후 갱신, 방송과 PiP 공존·자기 영상 재분석 방지, 창 닫기/방송 종료 시 이전 안내 폐기. 컴파일은 실기 성공이 아니다. 3일 계획은 1일차 이 표시 경로의 단일 게이트, 2일차 프로필 편집→사진 선택 대기→적용 흐름, 3일차 다른 네트워크·종료·재연결·사용성 검증으로 제한한다. 원래 버튼 위 직접 원이라는 조건을 충족했다고 주장하지 않는다.

근거: https://www.teamviewer.com/en-us/global/support/knowledge-base/teamviewer-remote/mobile/enhance-ios-remote-support-with-remote-guidance/ ; https://apps.apple.com/us/app/teamviewer-quicksupport/id661649585 ; https://github.com/Chedrian07/afm-screen-translator ; https://github.com/videosdk-live/videosdk-ios-pip-mode-example ; https://developer.apple.com/documentation/avkit/avpictureinpicturecontroller/contentsource-swift.class/init(samplebufferdisplaylayer:playbackdelegate:) .
