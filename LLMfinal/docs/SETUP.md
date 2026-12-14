# 설치 및 실행

[소개](../README.md) · [구조](ARCHITECTURE.md) · [보안](SECURITY.md)

[재현 환경 상세](REPRODUCIBILITY.md)에서 현재 PC 관찰값과 미확인 기기 조건을 구분했습니다.

## 준비물

서버는 Python 3.11·Ollama·OCR/모델용 자원이 필요합니다. 앱 빌드는 macOS·Xcode·XcodeGen, 설치는 App Group과 방송 확장을 보존하는 서명 환경이 필요합니다. 실기 검증은 iPhone 16이며 deployment target iOS 15.0이 모든 기기 검증을 뜻하지 않습니다.

보조폰·AssistiveTouch는 PiP에 필요하지 않습니다. USB는 설치·기기 신뢰에 사용할 수 있으나 화면 전송은 HTTPS입니다.

## 1. 코드와 Python

```powershell
git clone https://github.com/heeyoung1222/LLM_VLM.git
cd LLM_VLM/LLMfinal
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s phone-guide -p "test_*.py"
```

의존성 파일은 로컬 확인 버전이며 전체 전이 lock은 아닙니다. 검사는 실제 iPhone·모델 평가를 대체하지 않습니다.

## 2. 모델

Ollama를 설치·실행한 뒤:

```powershell
ollama pull qwen3.5:2b
ollama list
```

서비스가 없으면 별도 터미널에서 `ollama serve`를 실행합니다. 기본 API `http://127.0.0.1:11434`는 외부 공개하지 않습니다. 첫 모델 다운로드·OCR 초기화에는 시간이 걸릴 수 있습니다.

## 3. 인증값과 서버

아래는 **새 환경용**입니다. 기존 앱은 기존 source 토큰을 안전하게 재사용해야 합니다. 임의 변경하면 연결되지 않습니다.

```powershell
function New-RelayToken {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    [Convert]::ToBase64String($bytes)
}
$env:IPHONE_SOURCE_TOKEN = New-RelayToken
$env:IPHONE_BRIDGE_TOKEN = New-RelayToken
python phone-guide/iphone_relay.py --host 127.0.0.1 --port 8783
```

토큰은 현재 터미널에만 존재합니다. 앱 설정 패키지를 만들 때까지 환경을 유지하고 재실행용 값은 개인 보안 저장소로 관리합니다. Windows `start_iphone_relay.ps1`는 별도 DPAPI 저장소를 관리하므로 임시 토큰 방식과 섞어 쓰지 않습니다.

다른 터미널에서 cloudflared 등 HTTPS 터널을 실행합니다.

```powershell
cloudflared tunnel --url http://127.0.0.1:8783 --protocol http2
```

출력된 HTTPS origin을 사용합니다. 임시 주소는 재시작하면 바뀔 수 있습니다. `/health` 응답은 서버 생존만 확인합니다.

## 4. iPhone 빌드·서명

macOS에서:

```bash
cd phone-guide/ios-capture
cp Private.example.xcconfig Private.xcconfig
# 주소와 source 토큰을 Private.xcconfig에 비공개로 설정
bash build-unsigned.sh
```

`Private.xcconfig`는 Git 제외 파일입니다. Xcode는 `//`를 주석 처리하므로 예시의 `https:/$()/...` 표기를 유지합니다. App Group은 `group.org.phoneguide.capture`이며 앱과 확장이 설정을 공유합니다.

예시 구성으로 빌드한 unsigned IPA는 Windows에서 연결값을 넣을 수도 있습니다. 서버를 중지한 **동일한 토큰 환경의 터미널**에서 실행 후 서버를 다시 켭니다. 파일명과 주소는 예시입니다.

```powershell
python phone-guide/configure_capture_ipa.py capture-unsigned.ipa capture-configured.ipa --endpoint https://YOUR-HTTPS-HOST/frame
```

환경변수가 없으면 숨김 입력으로 source 토큰을 요청합니다. 서버와 동일한 값을 사용합니다. 결과는 Apple 서명된 설치 앱이 아니며 적절한 서명·설치가 추가로 필요합니다. AltStore에서는 방송 확장을 유지합니다. Apple 계정 정보는 서버·소스·Actions에 입력하지 않습니다.

Actions `Compile iPhone prototypes`는 수동 및 지정 브랜치의 capture/workflow 변경 push에 실행됩니다. 개인 토큰 없는 예시 구성입니다. Python workflow는 Python·의존성 변경 시 실행됩니다.

## 5. 안내 사용

1. 앱의 **안내 시작** 선택
2. iOS 방송 선택에서 해당 확장을 선택해 사용자 동의로 방송 시작
3. PiP가 보이면 카카오톡 **내 프로필** 열기
4. 편집 → 카메라 → 앨범 → 사진 선택 → 확인 → 완료를 안내에 따라 직접 수행
5. 앱 안내와 iOS 방송을 각각 종료

일반 모드는 캡처 보호를 유지합니다. 발표 캡처 모드는 안내·방송을 중지한 상태에서 명시적으로 켜며 초록 테두리를 화면 안에 모두 둡니다.

## 주소 변경 및 문제 해결

기존 안내와 방송을 먼저 종료한 뒤 새 HTTPS origin을 앱 **연결 설정**에 저장합니다. 안내·방송을 다시 시작한 다음 **설정 전달 확인**으로 확장이 새 설정을 읽었는지 확인합니다. 전달 확인은 설정 읽기 확인이며 실제 화면 수신·PiP 표시 성공과는 별도로 확인해야 합니다. 토큰은 origin과 별개이며 UI에서 바꾸는 값이 아닙니다. 두 주소 사이의 완전한 무재설치 재연결은 추가 실기 검증이 남아 있습니다.

| 증상 | 확인 |
| :--- | :--- |
| 새 화면 대기 | 방송·HTTPS·PC·source 토큰 |
| 검정 PiP | 화면 수신과 영상 표시를 구분, 표시 시험 |
| 위치 불명확 | 현재 문구·단계·가림, 성공 추정 금지 |
| 인증 오류 | source/bridge 혼동·재시작 시 값 변경 |
| 공유 설정 불가 | App Group 서명·등록·컨테이너 |
| 모델 실패 | `ollama list`·11434·모델 이름 |

서버·터널은 각각 Ctrl+C로 종료합니다. 실패 지점 확인 전 반복 재설치하지 않습니다.


## AltStore와 안내 앱이 함께 열리지 않을 때

[AltStore 공식 안내](https://faq.altstore.io/altstore-classic/your-altstore)에 따르면 무료 서명 앱은 유효기간이 지나면 열리지 않을 수 있습니다. 앱이 설치되어 보이거나 버전 조회가 된다는 사실만으로 실행 가능하다고 판단하지 않습니다.

앱을 먼저 삭제하지 말고, 표시되는 오류·AltServer 실행·USB 신뢰·서명 유효성을 구분해 확인합니다. Apple 계정 인증은 본인이 공식 AltServer 창에 직접 입력하며 저장소·채팅에 공유하지 않습니다. 주소 변경만으로 서명을 갱신할 수는 없습니다. 주소 재연결 기능 검증과 Apple 서명 유효기간 관리는 별개입니다.
