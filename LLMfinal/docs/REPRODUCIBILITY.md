# 재현 환경과 기록 범위

[소개](../README.md) · [실행](SETUP.md) · [원시 환경 기록](environment/current.json)

## 현재 PC에서 확인한 환경

관찰일은 **2026-12-14**입니다. 아래는 지금 확인한 PC 상태이며, 과거 모든 실기 실험이 같은 버전에서 실행됐다는 뜻은 아닙니다.

| 항목 | 확인값 |
| :--- | :--- |
| 운영체제 | Windows 11 Home · 10.0.26300 |
| CPU | Intel Core i7-10510U @ 1.80GHz |
| 설치 메모리 | OS 보고값 약 15.8 GiB |
| 그래픽 장치 | Intel UHD Graphics / NVIDIA GeForce MX250 |
| Python | 3.11.9 |
| Ollama CLI | 0.40.16 |
| 현재 Ollama 서버 | 추가 관찰에서 0.40.16 직접 확인, 최초 PC 기록과 분리 |
| 앱 소스 | 0.12 (12), Swift 5 설정, deployment target iOS 15.0 |

그래픽 장치가 있다는 사실이 GPU 추론을 사용했다는 증거는 아닙니다. GPU 오프로딩·양자화·당시 메모리 사용량은 미확인입니다. Xcode·XcodeGen 정확 버전과 CI runner 이미지는 고정하지 않았습니다.

## Python 직접 의존성

| 패키지 | 버전 |
| :--- | :--- |
| Pillow | 12.3.0 |
| rapidocr | 3.10.0 |
| onnxruntime | 1.32.0 |
| numpy | 2.4.6 |
| opencv-python-headless | 5.1.0.95 |

`requirements.txt`와 일치합니다. 전체 전이 의존성 lock은 아니므로 후속 실험에서는 사용 환경의 전체 의존성도 개인 정보 없는 형태로 보존할 계획입니다.

## 모델 식별

태그는 `qwen3.5:2b`입니다. 현재 로컬 디스크의 태그 manifest를 읽어 다음 SHA-256을 기록했습니다.

```text
ae1e257587aba65399b17e22000128fae7d5e9ae02ecc300cb9106c461eaf494
```

이 값은 **현재 오프라인 manifest 파일의 해시**입니다. 서버가 실제 로드한 모델 digest나 과거 실기 당시 모델과 동일하다는 증거는 아닙니다. manifest 안의 모델·projector·하위 manifest digest는 [JSON 기록](environment/current.json)에 원문 값으로 보존했습니다. 복수 항목이 있어 최상위 model layer를 실행된 모델로 단정하지 않았습니다. 온라인 태그를 다시 내려받으면 내용이 달라질 수 있습니다.

후속 실험은 실행 서버 버전, `/api/tags`의 해당 태그 digest, `/api/show`의 모델 정보와 실행 자원을 함께 기록한 뒤 진행합니다. 토큰·원본 화면·기기 일련번호는 환경 기록에서 제외합니다.

## 실제 기기 기록

| 항목 | 상태 |
| :--- | :--- |
| 기존 실기 기종 | iPhone 16, 사용자 확인 |
| 현재 iOS·빌드 | **27.2.1 · 24B156**, 연결 기기에서 직접 확인 |
| 당시 iOS·빌드 | 과거 성공 실기의 버전은 미기록 |
| 현재 카카오톡 앱 버전 | **26.10.3 · build 2026.12.3.1**, 사용자 확인 및 연결 기기 조회 |
| 현재 안내 앱 | **0.12 (12)**, 연결 기기 조회 |
| 당시 카카오톡 버전 | 현재 버전과 동일했는지는 미확인 |
| USB 추가 관찰 | iPhone 16 1대에서 버전·앱 정보 확인 |
| 당시 모델 digest·Ollama 서버 버전 | 미기록 |

**26.10.3은 카카오톡 앱 버전이며 iOS 운영체제 버전이 아닙니다.** [사용자 확인 기록](environment/device-report.json)은 자동 PC 수집 파일과 분리해 보존합니다. iPhone 16의 연결·화면 수신·PiP·단계 안내는 실기로 확인했으며, 버전 번호의 미기록과 구분합니다.

추가 연결 관찰의 기기·서버 버전과 모델 digest는 [runtime-observation.json](environment/runtime-observation.json)에 별도 기록했습니다. 최초 PC 수집 당시의 미연결 상태를 덮어쓰지 않았으며, 현재 관찰로 과거 실기 버전을 소급 확정하지 않습니다.

## 기록 재생성

```powershell
python scripts/collect_environment.py --recorded-on YYYY-MM-DD --output runs/new-environment.json
```

`YYYY-MM-DD`에는 실제 관찰일을 입력하며 기존 환경 기록을 덮어쓰지 않습니다. Ollama CLI가 PATH나 기본 설치 위치에 없으면 `--ollama-bin`으로 실행 파일을 지정할 수 있으며 지정 경로는 출력 파일에 남기지 않습니다. 이 도구는 PC 사양·직접 의존성·현재 로컬 모델 식별 정보만 수집합니다. 기기 식별자·사용자명·개인 경로·IP·토큰·화면은 출력하지 않으며 기기 앱 버전 수집 기능은 없습니다. Ollama 서버도 시작하지 않습니다.

재현 실험 결과에는 소스 commit, 환경 JSON, 기기·앱 버전, 평가 조건, 샘플 수를 함께 남기는 것을 원칙으로 합니다.


## 연결 이후 모델 관찰

로컬 Ollama API에서 서버 0.40.16과 `qwen3.5:2b`의 태그 digest `0689d44085e06d165161a8a9a1731344278cfb5aade63a3c3dbdb48ab54b130a`를 확인했습니다. 모델 적재 상태도 관찰했지만, B/C 비교 요청이 제한시간 내 응답하지 않아 적재 성공을 추론 성공으로 간주하지 않았습니다. [실행 결과](../evaluation/README.md)를 함께 읽어야 합니다.


재개 초기에는 앱 실행 문제가 보고됐으나 Refresh All과 개발자 신뢰 설정 후 실제 안내를 재개했습니다. 현재 버전 조합에서 즐겨찾기 선택 화면을 서버에서 보강한 뒤 사진 선택·확인·완료 저장까지 사용자가 안내가 맞다고 확인했습니다. 이는 1회 기능 흐름 확인이며 반복 성능·통제된 주소 전환 검증과 구분합니다.
