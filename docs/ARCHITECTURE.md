# 기술 구조와 구현 방법

[소개](../README.md) · [실행](SETUP.md) · [실험](EVALUATION.md)

![시스템 파이프라인](assets/system-pipeline.png)

위 그림은 코드 구조를 설명하는 도식입니다. [실제 안내 캡처](DEMO.md)는 별도로 구분합니다.

## 1. 현재 경로

최종 경로는 **iPhone 16 → PC → 같은 iPhone의 PiP**입니다. `ios-bridge/`와 `android-assistive-lab/`은 초기 대안 연구입니다. `server.py`는 공통·초기 API이며 현재 iPhone 진입점은 `iphone_relay.py`입니다.

`SampleHandler.swift`는 ReplayKit 비디오를 JPEG로 변환해 `/frame`으로 전송합니다. 긴 변 최대 1024px, 최대 초당 한 장, 동시 업로드 한 개입니다. 설정값이며 처리량·지연 보장은 아닙니다. 오디오는 전송하지 않습니다.

서버는 기본 `127.0.0.1:8783`이며 HTTPS 터널 뒤에 둡니다. `Authorization: Bearer …`로 source 토큰을 비교합니다. 특정 기기의 하드웨어 신원을 인증하는 방식은 아닙니다.

## 2. OCR

`screen_text.py`가 문구·점수·사각형을 추출합니다.

| 설정 | 값 | 의미 |
| :--- | :--- | :--- |
| 언어 | `LangRec.KOREAN` | 한국어 인식 |
| 인식기 | `OCRVersion.PPOCRV5`, `ModelType.MOBILE` | 한국어 모바일 문자 인식기 |
| 방향 분류 | `Global.use_cls=False` | 화면 방향이 일정해 방향 분류 생략 |
| 점수 필터 | 0.75 이상 | 낮은 점수 제외, 정확도 75%라는 뜻 아님 |
| 좌표 | 0–1000 정규화 | 화면 크기와 별개로 위치 전달 |

문자 인식기와 영역 검출기의 버전은 구분합니다. 검출 모델은 RapidOCR 기본 구성·다운로드 결과에 따르므로 모든 단계가 PP-OCRv5라는 의미는 아닙니다. 첫 실행은 모델 다운로드가 필요할 수 있습니다.

## 3. 단계별 규칙

`ios_guidance.py`는 문구·배치와 이전에 **관찰한 단계**를 결합합니다.

| 관찰 화면 | 현재 행동 |
| :--- | :--- |
| 내 프로필 | 프로필 편집 |
| 편집 화면 | 작은 카메라 |
| 사진 메뉴 | 앨범에서 사진/동영상 선택 |
| 사진 목록 | 사용자가 사진 선택 |
| 미리보기 | 원하는 사진이면 확인 |
| 새 사진 반영 후 편집 | 완료로 저장 |
| 저장 후 프로필 | 결과 화면 확인 |

이전 안내만으로 선택·저장 성공을 가정하지 않습니다. 카메라 아이콘은 상대적 텍스트로 안내하며 모델이 만든 좌표를 쓰지 않습니다. 현재 행동 하나만 전달합니다.

iOS 27에서 관측한 ‘즐겨찾기’ 하위 선택 화면은 해당 고정 제목·좌측 닫기 표시의 고유성 및 상단 배치, 이전 앨범 진입 단계가 모두 맞을 때 선택 대기로 처리합니다. 확인·완료·보안 화면은 별도로 제외하고, 개인 앨범명이나 사진을 근거로 삼지 않습니다.

## 4. VLM 보조 판단

[왜 사용하는지와 현재 한계](VLM_RATIONALE.md) · [추가 기여 비교 계획](VALIDATION_PLAN.md)

규칙 판단이 어려우면 `model_guidance.py`가 Ollama의 로컬 `/api/chat`을 호출합니다. 기본 모델은 `qwen3.5:2b`입니다.

입력은 화면 이미지·OCR 후보·목표·이전 단계·제한된 경로 설명입니다. 출력은 허용된 행동·대상 문구·선택 종류의 JSON입니다. 아래는 형식 예시입니다.

```json
{"mode": "confirm", "label": "완료", "choice": ""}
```

허용된 mode/choice를 검증하고 실제 OCR 후보와 대응되는 위치만 사용합니다. OCR/규칙 결과를 VLM 성능으로 집계하지 않습니다.

| 파라미터 | 값 |
| :--- | :--- |
| temperature | 0 |
| num_ctx | 4096 |
| num_predict | 160 |
| think / stream | false / false |
| iOS 요청 제한 | 6초 |

6초는 타임아웃이며 평균 응답 시간이 아닙니다. 추가 학습·파인튜닝·RAG·강화학습은 없습니다. 소형 모델의 로컬 실행을 우선했으며 모델 간 우열은 비교하지 않았습니다.

## 5. 최신성 및 PiP

`iphone_relay_state.py`는 순서·최신성·세션·만료를 관리합니다. 분석 중 화면이 바뀌면 근거 영역을 재검증하고 불일치한 위치를 폐기합니다. 종료·중단·시간 초과 시 비우거나 대기합니다. 모든 UI 변화의 무오류 보장은 아닙니다.

`CaptureRelayFeed.swift`가 `/source-preview`를 받아 화면·확대·문구를 구성합니다. `GuidanceFrameFactory.swift`가 640×480 영상을 만들고 **IOSurface 기반 CVPixelBuffer → CMSampleBuffer → AVSampleBufferDisplayLayer → AVKit PiP**로 표시합니다. 실제 카카오톡 버튼 위 임의 오버레이나 자동 터치가 아닙니다.

명시적 발표 캡처 모드에서는 안내창이 입력에 재포함될 수 있어 `pip_visual_mask.py`로 초록 테두리 영역을 가립니다. 테두리를 확인하지 못하면 분석을 보류합니다.

![PiP 영상 생성 과정](assets/pip-rendering.png)

## 주요 API

| 경로 | 인증 역할 | 용도 |
| :--- | :--- | :--- |
| `GET /health` | 없음 | 서버 생존, 분석 성공 증거 아님 |
| `POST /frame` | source | 화면 업로드 |
| `POST /source-session` | source | 표시 세션 시작 |
| `GET /source-preview` | source | 안내 데이터 |
| `POST /source-paused` | source | 표시 중단 |
| `GET /status` | bridge | 개발용 상태 |
| `POST /stop` | source 또는 bridge | 안내 중지 |

전체 요청 형식은 [서버 코드](../phone-guide/iphone_relay.py)와 HTTP 계약 검사를 기준으로 합니다.


## 공식 기술 출처

아래는 구현에 사용한 API·도구의 공식 문서입니다. 도구 자체의 기능 설명과 본 프로젝트의 실험 결과를 구분합니다. 확인 기준은 2026-12-14입니다.

| 자료 | 관련 구현 |
| :--- | :--- |
| [Apple ReplayKit · RPBroadcastSampleHandler](https://developer.apple.com/documentation/replaykit/rpbroadcastsamplehandler) | 방송 확장과 샘플 버퍼 처리 |
| [Apple AVKit · PiP content source](https://developer.apple.com/documentation/avkit/avpictureinpicturecontroller/init%28contentsource%3A%29) | 샘플 버퍼 레이어 기반 PiP |
| [RapidOCR 파라미터](https://rapidai.github.io/RapidOCRDocs/main/install_usage/rapidocr/parameters/) | 인식기·방향 분류 구성 |
| [Ollama Chat API](https://docs.ollama.com/api/chat) | 로컬 모델 요청과 JSON 응답 |
| [Ollama Qwen3.5:2b](https://ollama.com/library/qwen3.5:2b) | 사용 모델 태그 |

온라인 모델 태그·문서는 변경될 수 있습니다. [현재 환경과 오프라인 모델 식별값](REPRODUCIBILITY.md)을 기록했으며, 실행 모델·기기 버전의 미확인 항목은 과거 실기값으로 소급 추정하지 않았습니다.
