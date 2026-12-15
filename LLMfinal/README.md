# 지금 뭐 눌러? · iPhone 화면 기반 단계별 안내

**현재 화면을 읽고, 지금 해야 할 행동 하나를 작은 창으로 안내하는 iPhone 보조 시스템**

익숙하지 않은 앱에서 여러 메뉴를 거쳐야 하는 사용자를 위해, 긴 설명 대신 현재 상황에 맞는 안내를 제공합니다. 카카오톡 프로필 사진 변경을 대상으로 화면 수신부터 한국어 안내 표시까지 구현한 연구 시제품입니다.

[기술 구조](docs/ARCHITECTURE.md) · [설치 및 실행](docs/SETUP.md) · [실험과 한계](docs/EVALUATION.md) · [보안](docs/SECURITY.md) · [향후 계획](docs/ROADMAP.md) · [VLM을 쓰는 이유](docs/VLM_RATIONALE.md) · [재현 환경](docs/REPRODUCIBILITY.md)

## 최종 과제 제출 구성

교수님 지정 폴더명 **`LLMfinal`** 안에 코드·데이터·발표자료를 함께 배치했습니다

| 필수 항목 | 제출 위치 |
| :---: | :---: |
| 코드 | [phone-guide/](phone-guide/) · [scripts/](scripts/) |
| 데이터·정답·실험 결과 | [데이터 안내](DATA.md) · [evaluation/](evaluation/) |
| 재현 방법 | [REPRODUCE.md](REPRODUCE.md) |
| 실제 발표자료 | [presentation/](presentation/)의 사용자 제공 PPTX·PDF |

## 실제 안내 장면

![앨범 선택·사진 확인·프로필 저장의 실제 PiP 안내](docs/assets/actual-guidance-sequence.png)

사용자 제공 실기 캡처에서 **작은 창의 안내 문구를 그대로 발췌**했습니다. 이 도식에는 개인 사진·이름·앨범이 있는 전체 화면을 포함하지 않았습니다. 각 단계의 문구를 새로 그린 목업이 아닙니다. [장면별 설명과 원본 발췌](docs/DEMO.md)

## 프로젝트 요약

| 항목 | 최종 제출 범위 |
| :--- | :--- |
| 실제 검증 기기 | iPhone 16 |
| 검증 작업 | 카카오톡 내 프로필 사진 변경 |
| 입력 | ReplayKit Broadcast Upload Extension의 화면 |
| 분석 | PC 한국어 OCR + 관찰된 단계 규칙 + 필요 시 로컬 VLM |
| 표시 | 같은 iPhone의 AVKit Picture in Picture(PiP) 작은 창 |
| 사용자 역할 | 사진 선택과 모든 실제 버튼 조작 |
| 모델 학습 | 추가 학습·파인튜닝 없이 사전학습 모델 활용 |

**실제 기기에서 프로필 편집 → 카메라 메뉴 → 앨범 → 사진 확인 → 완료 저장의 연속 안내를 확인했습니다.** 단일 기기·작업의 기능 검증이며 일반화 성능이나 고령 사용자 효과를 입증한 결과는 아닙니다.

## 시스템 구성

![시스템 전체 파이프라인](docs/assets/system-pipeline.png)

실제 캡처와 구분되는 구현 설명용 피규어입니다. OCR/규칙 우선 경로와 선택적 VLM 경로를 분리했습니다.

<details>
<summary>편집 가능한 Mermaid 구조도</summary>

```mermaid
flowchart LR
    A[iPhone ReplayKit 화면] -->|HTTPS · 인증 토큰| B[PC Python 서버]
    B --> C[한국어 OCR]
    C --> D[화면과 이전 관찰 단계 판별]
    D -->|규칙 판단이 어려운 경우| E[Ollama · Qwen3.5:2b]
    E --> F[화면 근거와 최신성 검증]
    D --> F
    F --> G[같은 iPhone의 PiP 안내]
    G --> H[사용자가 직접 누름]
    H --> A
```

</details>

사진 미리보기에서는 **‘확인’**, 프로필 편집 화면에서는 **‘완료’**를 안내합니다. 이전 단계만으로 선택·저장 성공을 가정하지 않습니다.

> 초기에는 iPhone 13의 Bluetooth 포인터도 실험했으나 최종 경로는 **iPhone 16 + PC + PiP**입니다. 보조폰과 AssistiveTouch는 현재 PiP 안내의 필수 요소가 아닙니다.

## 기술 구성

| 계층 | 기술 | 역할 |
| :--- | :--- | :--- |
| 앱·방송 확장 | Swift / SwiftUI / ReplayKit | 사용자 동의 아래 화면 전달, 안내 제어 |
| 분석 서버 | Python 표준 HTTP 서버 | 인증·프레임 수신·세션·만료 관리 |
| OCR | RapidOCR / ONNX Runtime | 한국어 문구·위치 추출 |
| VLM | Ollama / Qwen3.5:2b | 규칙으로 판단하기 어려운 화면의 보조 해석 |
| 표시 | CoreVideo / CoreMedia / AVKit | 화면·확대 영역·문구를 PiP 영상으로 구성 |
| 연결 | HTTPS 터널 / Bearer 토큰 | 암호화 전송 및 요청 인증 |

Qwen은 **모델**, Ollama는 **로컬 실행 도구**입니다. 실시간 화면은 학습 자료가 아닌 추론 입력입니다. OCR/규칙이 우선이므로 모든 안내가 VLM 결과는 아닙니다.

## 왜 VLM을 사용하는가

OCR은 글자·위치를 추출하지만 그 문구가 현재 목표에서 어떤 행동을 뜻하는지까지 결정하지는 않습니다. VLM은 **규칙이 처리하지 못한 일부 화면을 이미지·OCR·목표의 맥락에서 해석하는 보조 수단**으로 도입했습니다.

현재 프로필 변경은 규칙 처리 비중이 큽니다. [이미지 유무 통제 실험](evaluation/visual-context-probe/README.md)도 수행했지만 사전 기준을 충족하지 못해 **VLM의 필수성·성능 향상은 아직 입증하지 못했습니다.** 동일 입력에서 ‘OCR·규칙만’, ‘이미지 포함 모델 보조’, ‘텍스트만 모델 보조’를 비교하고, 추가 해결보다 오류·지연이 크면 사용 범위를 줄일 계획입니다.

- [VLM 도입 근거와 현재 역할](docs/VLM_RATIONALE.md)
- [카메라 아이콘 위치 교환 시험: 관측과 엄격 기준 실패](evaluation/camera-calibration/README.md)
- [성능 비교·지연·재연결의 구체적 검증 계획](docs/VALIDATION_PLAN.md)
- [확인된 iPhone 실기·현재 환경과 미기록 버전](docs/REPRODUCIBILITY.md)

[추가 평가 도구·합성 점검 결과](evaluation/README.md) · [사용자 실기 확인 순서](docs/DEVICE_CHECKLIST.md)

## 빠른 시작

```powershell
git clone https://github.com/heeyoung1222/LLM_VLM.git
cd LLM_VLM/LLMfinal
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/reproduce.py
```

서버는 Python 3.11 기반입니다. 앱 빌드는 macOS·Xcode·XcodeGen이 필요하며, 서명·설치는 별도입니다. **[설치 및 실행](docs/SETUP.md)**에 모델·토큰·HTTPS·방송 시작을 정리했습니다.

## 코드 읽는 순서

| 경로 | 역할 |
| :--- | :--- |
| [ios-capture/](phone-guide/ios-capture/README.md) | 최종 iPhone 앱·방송 확장·Swift 검사 |
| [iphone_relay.py](phone-guide/iphone_relay.py) | 현재 HTTP API 진입점 |
| [iphone_relay_state.py](phone-guide/iphone_relay_state.py) | 프레임·세션·안내 유효성 |
| [ios_guidance.py](phone-guide/ios_guidance.py) | 현재 단계와 행동 판별 |
| [screen_text.py](phone-guide/screen_text.py) | OCR 및 문구 처리 |
| [model_guidance.py](phone-guide/model_guidance.py) | Ollama 요청·응답 검증 |
| [pip_visual_mask.py](phone-guide/pip_visual_mask.py) | 캡처 모드의 안내창 재인식 방지 |
| `phone-guide/test_*.py` | Python 자동 검사 |
| `phone-guide/ios-bridge/` | 초기 Bluetooth 포인터 연구 |
| `phone-guide/android-assistive-lab/` | 초기 비교 실험, 최종 검증 대상 아님 |
| [.github/workflows/](../.github/workflows/) | iOS 빌드 및 Python 회귀 검사 |

코드 경로는 재현성을 위해 유지했습니다. 목적별 문서는 [문서 목록](docs/guide/README.md)에서 확인할 수 있습니다.

## 검증과 남은 과제

| 구분 | 내용 |
| :--- | :--- |
| 실제 확인 | iPhone 16 화면 수신, 홈 화면 PiP 유지, 프로필 변경 단계별 안내 |
| 자동 검사 | 서버 146건 + 평가 도구 4건 + 재현 도구 3건, GitHub Windows 새 환경 통과 |
| 추가 실기 필요 | 주소 변경 후 무재설치 재연결, 다른 기기·네트워크 |
| 미측정 | 성공률·평균 지연·OCR 정확도·VLM 기여도·고령 사용자 효과 |

[GitHub 새 환경 자동 검사도 통과했습니다](https://github.com/heeyoung1222/LLM_VLM/actions/runs/49351164929). 자동 검사는 실제 과제 성공률과 다릅니다. [실험 문서](docs/EVALUATION.md)에서 구분했습니다. 자동 클릭·범용 iPhone 제어·상용 서비스 완성을 주장하지 않습니다.

평가 데이터에는 개인정보 없는 안내 문구 발췌를 사용하며, 토큰·설정 IPA는 제외합니다. 발표자료는 사용자가 지정한 실제 발표 원본으로 별도 보관하며, 포함된 화면·사진은 원본 그대로입니다. 초기 Bluetooth 코드의 AGPL 라이선스는 [제3자 코드 안내](THIRD_PARTY_NOTICES.md)를 확인하세요. 저장소 전체에 임의의 단일 라이선스를 부여하지 않았습니다.

**작성:** 정희영 · **제출 정리:** 2026-12-15
