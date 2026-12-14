# 평가 실행 자료

[프로젝트 소개](../README.md) · [평가 설계](../docs/VALIDATION_PLAN.md)

## 실행한 소규모 검사

2026-12-14, 개인정보 없는 개발자 작성 고유 합성 이미지 5개로 구성한 6개 상태 케이스에 실제 로컬 OCR과 현재 규칙을 적용했습니다. **6개가 기대 출력과 일치했으며 그중 3개는 올바른 판단 보류(unclear)**입니다. 실제 아이폰 과제 성공률이 아닙니다.

| 조건 | 실행 수 | 기대 출력 일치 | 판단 보류 | 모델 chat 요청 | 처리시간 중앙값 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| A · OCR/규칙만 | 6 | 6 | 3 | 0 | 0.7187초 |
| B · 이미지 모델 보조 | 미실행 | — | — | — | — |
| C · OCR + 텍스트 모델 보조 | 미실행 | — | — | — | — |

[실제 결과 JSON](results/synthetic-rules-smoke.json) · [정답과 입력 목록](synthetic/cases.json)

시간은 OCR 1회 예열 후 각 화면을 한 번 분석한 **PC 내부 함수 시간**입니다. 전송·처음 시작·PiP 표시 시간과 모델 성능은 포함하지 않습니다. 상태 케이스 6개(고유 이미지 5개)이므로 지연 보장이나 성능 향상 근거로 사용하지 않습니다. 화면은 실제 카카오톡 캡처가 아닌 기존 개발 예시입니다.

한 사례가 fallback까지 도달했으나 A 조건에서 의도적으로 차단했습니다. 그 행의 `reason=model_unavailable`은 adapter의 내부 분류이며 서비스 장애 실험이 아닙니다. `fallback_requested`, 실제 `chat_requests`, HTTP 응답을 받은 `chat_responses`를 구분합니다. HTTP 응답도 올바른 안내의 증거는 아닙니다.

B/C는 모델 서비스 시작이 자동 승인 검토에서 거부되어 실행하지 않았습니다. 미실행 조건을 0점이나 성공으로 집계하지 않았습니다.

## 평가 도구

```powershell
python scripts/test_evaluation.py
python scripts/evaluate_ios.py --dataset evaluation/synthetic/cases.json --conditions A --output evaluation/results/new-rules-run.json
```

Ollama가 준비된 상태에서는 별도 평가 프로세스에서:

```powershell
python scripts/evaluate_ios.py --dataset evaluation/synthetic/cases.json --conditions ABC --output evaluation/results/new-abc-run.json
```

출력 파일은 덮어쓰지 않습니다. 기존 결과와 구분되는 새 이름을 사용하세요. 첫 OCR 호출은 예열로 제외하고 조건 순서는 화면마다 순환합니다. 모델의 콜드 시작 편향이 남아 있어 시간 우열을 단정하지 않습니다.

- A: 현재 OCR·규칙 유지, 모델 fallback만 평가 프로세스에서 차단
- B: 현재 규칙·모델 경로 그대로
- C: B의 `/api/chat` 메시지 이미지 필드만 제거, OCR에는 동일 이미지 사용
- 생산 서버·iPhone 앱 코드는 수정하지 않음, 패치는 각 호출 뒤 복원
- 위치 출력은 mode·step과 정답 버튼 영역 안의 중심점으로 확인
- 사진 직접 선택의 wait는 정답이며 unclear·타임아웃과 분리
- 코드·데이터 해시를 결과에 보존, 이미지·OCR 원문·사용자 목표는 결과에 출력하지 않음

4개 도구 검사가 채점·텍스트 전용 요청·패치 복원을 확인했습니다. [GitHub 새 환경 검사](https://github.com/heeyoung1222/LLM_VLM/actions/runs/49227233912)에서도 기존 서버 142개와 평가 도구 4개 검사를 모두 통과했습니다. 기존 서버의 142개 검사와는 별개입니다. 새로운 실제 화면 평가셋은 아직 없으며, 이 합성 예시를 독립 성능 평가로 부르지 않습니다.

## 직접 확인할 실제 기기 항목

[사용자 실기 절차](../docs/DEVICE_CHECKLIST.md)를 따릅니다. [빈 기록 양식](templates/device-trials.csv)은 결과가 아닌 템플릿입니다. 개인 사진·앨범·이름이 들어가는 원본은 저장소에 커밋하지 않습니다.
