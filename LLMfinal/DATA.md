# 제출 데이터 안내

[프로젝트 소개](README.md) · [재현하기](REPRODUCE.md)

추가 학습·파인튜닝에 사용한 데이터셋은 없음<br>
아래 자료는 추론 입력, 정답, 회귀 검사 자료와 실행 결과임

| 데이터 | 형태와 위치 | 재현 범위 |
| :---: | :---: | :---: |
| 단계 판별 합성 화면 | [synthetic/](evaluation/synthetic/)의 JPEG·cases.json | 6개 상태 케이스, 고유 이미지 5개에 OCR·규칙 적용 |
| 이미지 유무 비교 | [visual-context-probe/](evaluation/visual-context-probe/)의 JPEG·design.json·results.json | 동일 OCR 문구에서 이미지 포함/제거 비교 |
| 아이콘 위치 교환 | [icon-swap-probe/](evaluation/icon-swap-probe/)의 PNG·protocol.json·results-phase-1.json | 카메라·연필 위치 교환의 최초 실패 결과 |
| 별도 카메라 판별 조건 | [camera-calibration/](evaluation/camera-calibration/)의 PNG·protocol.json·results-phase-1.json | 수정 프롬프트·JSON 형식의 별도 탐색 결과 |
| OCR/규칙·A/B/C 기록 | [results/](evaluation/results/)의 JSON | 당시 결과·조건·지연·실패와 해시 확인 |
| 실기 기능 확인 기록 | [device-observations.json](evaluation/results/device-observations.json) | 사용자 확인 사실이며 반복 성공률은 아님 |
| 재연결 시도 기록 | [reconnection-attempt.json](evaluation/results/reconnection-attempt.json) | 터널 발급 실패로 통제 실기 미완료임 |
| 실제 안내 문구 | [docs/assets/](docs/assets/)의 actual-*.png | 개인 사진·이름을 제외한 실제 PiP 문구 발췌 |
| 환경 기록 | [docs/environment/](docs/environment/)의 JSON | 기기·앱·PC·모델의 기록 시점별 환경 |
| 회귀 검사 입력 | [phone-guide/test_*.py](phone-guide/) 및 [scripts/test_evaluation.py](scripts/test_evaluation.py) | 코드에 포함된 문자열·좌표·생성 영상·모의 요청 |
| 실기 기록 양식 | [device-trials.csv](evaluation/templates/device-trials.csv) | 빈 양식이며 실제 실험 결과가 아님 |

## 공개 범위

개인 사진·이름·전체 앨범·토큰·서명 인증서는 제출하지 않음<br>
실시간 수신 화면은 추론에 사용하며 기본적으로 학습용 저장을 하지 않음<br>
실제 전체 카카오톡 화면의 성능을 합성 데이터만으로 재현하거나 입증했다고 주장하지 않음

## 실행과 해석

공개 파일만으로 자동 검사와 저장 결과 재집계가 가능함<br>
모델 재실행은 별도 Ollama·모델 가중치 설치가 필요하며 하드웨어에 따라 시간·출력이 달라질 수 있음<br>
실기 전체 재현은 iPhone·서명된 앱·화면 방송 동의·HTTPS 연결이 필요함<br>
VLM 비교는 엄격한 성공 기준을 충족하지 못했으며, 관찰된 아이콘 위치 추적을 일반 성능 향상으로 해석하지 않음
