# 최종 제출물 재현

## 1. Python 환경 준비

Python **3.11**을 사용합니다. 저장소에서 `LLMfinal` 폴더로 들어간 뒤 가상 환경과 공개 의존성을 설치합니다. 이 설치 단계에는 인터넷이 필요합니다. 모델이나 휴대폰은 필요하지 않습니다.

Windows PowerShell:

```powershell
cd LLMfinal
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

macOS/Linux에서는 `python3.11 -m venv .venv`와 `.venv/bin/python -m pip install -r requirements.txt`를 사용합니다. 이후 명령의 `python`은 준비한 환경의 Python을 뜻합니다. Windows에서는 `.\.venv\Scripts\python.exe`, macOS/Linux에서는 `.venv/bin/python`으로 바꿔 실행할 수 있습니다. 패키지 버전 목록은 `requirements.txt`이며, 모든 OS·CPU 조합의 실행을 보장하는 잠금 파일은 아닙니다.

## 2. 기본 재현: 모델 호출 없는 오프라인 점검

저장소 루트에서:

```console
python LLMfinal/scripts/reproduce.py
```

또는 `LLMfinal` 안에서:

```console
python scripts/reproduce.py
```

실행 위치와 관계없이 스크립트 자신의 위치를 기준으로 최종 제출 폴더를 찾습니다. 기본 명령은 다음을 수행합니다.

1. 공개 합성 평가 JSON의 파싱과 JPEG/PNG 디코딩을 검사합니다.
2. 저장된 protocol/design/dataset/이미지 해시 연결을 검사합니다. JSON의 Windows CRLF 차이만 별도로 허용하고 검사 결과에 기록합니다.
3. 보존된 A/B/C 및 구성요소 실험 결과를 재집계합니다. 이미지 아이콘 시험은 저장된 `content`의 JSON을 다시 읽어 정답 일치·사용 불가 출력·텍스트 조건 추측·엄격 양성 여부를 계산합니다.
4. `phone-guide`의 자동 검사와 `scripts/test_evaluation.py`의 4개 검사를 별도 프로세스에서 실행합니다. 현재 제출 기준 폰 코어 검사는 146개이며, 보고서에는 실제 실행 개수가 기록됩니다.
5. 새 보고서를 `LLMfinal/runs/<UTC timestamp>/report.json`에 생성합니다. 기존 기록은 덮어쓰지 않습니다. 명령의 종료 코드가 0이고 출력이 `PASS`이면 해당 오프라인 점검이 통과한 것입니다. 실패하면 `report.json`의 실패 검사와 테스트 출력 끝부분을 확인합니다.

이 명령은 Ollama를 기동하거나 모델을 내려받지 않고, 휴대폰을 조작하거나 토큰을 복호화하지 않습니다. 의존성 설치가 끝난 환경에서는 모델 서버 없이 실행할 수 있습니다. 앱 코드와 평가 도구의 단위/HTTP 모의 검사는 실행하지만 실제 모델 추론과 휴대폰 실기 시험을 재수행하지 않습니다.

과거 결과의 `adapter_sha256`, `evaluator_sha256`, `model_adapter_sha256`는 **당시 코드의 출처 기록**입니다. 현재 소스와 같아야 한다고 검사하지 않습니다. 전체 요청 본문을 보존하지 않은 `request_sha256`도 독립 복원하지 않습니다. 역사적 A/B/C 행에는 point 상자 원본이 없으므로 저장된 target-region 통과 여부를 재채점할 수 없습니다. `recorded_passed`와 mode·호출 수·예외 재집계를 구분해서 확인해야 합니다. `{}`는 유효한 `unclear` 판단으로 세지 않습니다.

재현 스크립트 자체의 소규모 검사만 실행하려면:

```console
python scripts/test_reproduce.py
```

## 3. 별도 선택 실행: 실제 OCR 또는 모델 추론

다음은 기본 오프라인 재현에 포함되지 않습니다. 반드시 `LLMfinal` 안에서 실행하고 **존재하지 않는 새 출력 경로**를 사용합니다. 보존된 `evaluation/**/results*.json`을 덮어쓰지 마세요.

실제 OCR/규칙 조건만 새로 측정:

```console
python scripts/evaluate_ios.py --dataset evaluation/synthetic/cases.json --conditions A --output runs/new-rules.json
```

이 명령은 VLM을 호출하지 않지만, 최초 OCR 실행에서 OCR 가중치 다운로드가 필요할 수 있습니다. 다운로드와 실제 OCR 계산을 기본 오프라인 분석 재현과 구분하세요.

로컬 Ollama와 평가에 쓰인 `qwen3.5:2b`가 이미 준비된 경우에만 A/B/C를 새로 측정할 수 있습니다.

```console
python scripts/evaluate_ios.py --dataset evaluation/synthetic/cases.json --conditions ABC --output runs/new-abc.json
```

Ollama 설치·기동·모델 다운로드는 기본 스크립트가 처리하지 않습니다. 기존 component probe를 다시 실행하려면 해당 `scripts/probe_*.py --help`와 `evaluation/README.md`의 명령을 확인해 새 `--output`을 지정하세요. 과거와 같은 모델 이름만으로 같은 모델 bytes를 보장하지 않으므로 digest·옵션·시간 제한도 비교해야 합니다. 새 모델 실행은 결과·시간이 달라질 수 있습니다.

## 4. 재현 범위와 실기 범위

오프라인 PASS는 **자동 검사 + 공개 기록의 해시 및 분석 재현**을 뜻합니다. 원래 모델 답을 새 추론으로 재생성했다는 뜻도, 실제 아이폰 동작을 재검증했다는 뜻도 아닙니다.

실제 iPhone 안내는 macOS/Xcode 빌드와 사용자 계정 서명·설치, ReplayKit 화면 공유 동의, 해당 기기/앱 버전에 대한 별도 확인이 필요합니다. 평가 입력에는 실제 개인 사진·전체 실기 화면을 포함하지 않으며 개인 토큰도 제외합니다. 별도 발표자료는 사용자가 지정한 원본 그대로이므로 파일 안의 화면·사진은 유지합니다. 실기 관찰 기록은 사용자 확인에 따른 단일 기기 관찰이며 반복 성공률 자료가 아닙니다.

세 구성요소 실험의 엄격 양성 기준은 보존 결과에서 모두 실패했습니다. 별도 카메라 조건에서 두 이미지의 A→B 구분은 관찰됐지만, 텍스트 조건 안전 보류 실패와 생산 6초 제한 초과를 함께 해석해야 합니다. 소규모 합성 결과로 VLM 필수성·우월성·현재 앱 성능 향상을 주장하지 않습니다.

## 제출 폴더 별도 복사 검증 · 2026-12-15

Git에 제출할 파일만 새 임시 폴더에 복사하고 기존 작업 폴더 없이 실행함<br>
기본 오프라인 점검 PASS · 폰 코어 146건 · 평가 도구 4건 · 재현 도구 검사 3건 통과함<br>
별도 실제 OCR/규칙 재실행은 합성 6개 케이스 중 6개 기대 출력 일치, 그중 3개는 올바른 판단 보류임<br>
모델 호출 0회이며 PC 내부 함수 시간 중앙값 0.7565초임<br>
[새 실행 기록](evaluation/results/submission-fresh-rules.json)은 기존 기록과 별도로 보존함<br>
이 결과는 실제 iPhone 지연이나 작업 성공률·VLM 효과를 뜻하지 않음
