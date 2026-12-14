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
| 현재 Ollama 서버 | 실행 중인 버전 확인 불가, 서비스를 새로 시작하지 않음 |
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
| 당시 iOS·빌드 | 미기록 |
| 현재 카카오톡 앱 버전 | **26.10.3**, 사용자 앱 버전정보 확인 |
| 당시 카카오톡 버전 | 현재 버전과 동일했는지는 미확인 |
| PC 점검 시 USB 상태 | 환경 수집 당시 0대, 기존 iPhone 실기 확인과 별개 |
| 당시 모델 digest·Ollama 서버 버전 | 미기록 |

**26.10.3은 카카오톡 앱 버전이며 iOS 운영체제 버전이 아닙니다.** [사용자 확인 기록](environment/device-report.json)은 자동 PC 수집 파일과 분리해 보존합니다. iPhone 16의 연결·화면 수신·PiP·단계 안내는 실기로 확인했으며, 버전 번호의 미기록과 구분합니다.

연결되지 않은 기기를 추정하거나 사용자에게 반복 설치를 요구하지 않았습니다. 다음 실기 실행 전에 iOS·카카오톡 버전을 기록하고 같은 실행의 세션 번호와 묶어 관리할 예정입니다. 지금 확인할 수 있는 값으로 과거 결과를 소급 보완하지 않습니다.

## 기록 재생성

```powershell
python scripts/collect_environment.py --recorded-on 2026-12-14 --output docs/environment/current.json
```

새 날짜에는 `--recorded-on`을 실제 관찰일로 바꿉니다. Ollama CLI가 PATH나 기본 설치 위치에 없으면 `--ollama-bin`으로 실행 파일을 지정할 수 있으며 지정 경로는 출력 파일에 남기지 않습니다. 이 도구는 PC 사양·직접 의존성·현재 로컬 모델 식별 정보만 수집합니다. 기기 식별자·사용자명·개인 경로·IP·토큰·화면은 출력하지 않으며 기기 앱 버전 수집 기능은 없습니다. Ollama 서버도 시작하지 않습니다.

재현 실험 결과에는 소스 commit, 환경 JSON, 기기·앱 버전, 평가 조건, 샘플 수를 함께 남기는 것을 원칙으로 합니다.
