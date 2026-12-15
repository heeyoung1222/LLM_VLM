# 최종 발표자료

- [PowerPoint 발표자료](Final_Presentation.pptx) — 편집 가능한 20장
- [동일본 PDF](Final_Presentation.pdf) — 같은 최종 PowerPoint를 Microsoft PowerPoint에서 PDF로 내보낸 20쪽
- [제작 소스](source/build_deck.mjs)

## 구성과 근거

서론, 기존 연구, 방법론, 실험, 결론, 향후 계획 순서입니다. 논문·공식 API·저장소 근거는 각 슬라이드의 발표자 노트에 있습니다. 실제 안내 문구는 개인 사진과 앨범을 제외한 발췌본이며, 합성 아이콘 화면과 설명용 구조도는 실제 앱 캡처와 구분했습니다.

실제 사용자 확인 1회, 서버 회귀 검사 146건, 평가 도구 검사 4건을 서로 다른 근거로 표기했습니다. 후속 카메라 식별 시험의 A/B 관찰과 보류 기준 실패, 6초 제한 초과, 현재 앱 미연동을 함께 담았습니다. 과제 성공률·VLM 필수성·고령 사용자 효과를 입증했다고 주장하지 않습니다.

## 검토 기록

- 모든 슬라이드의 PowerPoint 렌더를 확인하고, 잔존 편집 가이드 화살표와 표의 짧은 줄바꿈을 수정했습니다
- 9개 편집 가능한 표의 126개 셀은 가로·세로 가운데 정렬입니다
- 편집 가능한 슬라이드 본문에 문장 끝 온점이 없습니다
- 실제 문구 발췌 이미지의 기존 문장부호는 원본 증거 그대로 유지했습니다
- PowerPoint 20장과 PDF 20쪽이 일치하며 발표자 노트 20개를 포함합니다
- 제출 파일 XML에서 이메일과 개인 PC 절대 경로가 검출되지 않았습니다
- 사용자 원본 PowerPoint와 원본 전체 앨범·사진 화면은 이 폴더에 복사하지 않았습니다

## 제작 소스 재실행

완성된 `Final_Presentation.pptx` 자체를 디자인 입력으로 사용할 수 있으므로 별도의 개인 원본 템플릿이 필요하지 않습니다. 스크립트는 해당 입력을 읽기 전용으로 가져와 표지와 본문 틀을 재사용합니다. `docs/assets`와 `evaluation/camera-calibration`의 공개 가능한 이미지를 사용합니다.

아래 명령은 `LLMfinal/presentation`에서 실행합니다. `<...>`는 설치된 환경의 경로로 바꿉니다.

```text
<bundled-node> source/build_deck.mjs Final_Presentation.pptx <runtime-node-modules> <presentation-skill-directory>
```

필요한 제작 환경은 Node.js 24, `@oai/artifact-tool` 2.8.194, Codex Presentations 26.1130.10127의 `container_tools/artifact_tool_utils.mjs`, 원래 스타일의 나눔스퀘어 네오 Bold·Heavy 글꼴입니다. 임의의 시스템 패키지 대신 이 제작에 사용한 번들 런타임과 패키지를 지정합니다. 이 환경은 앱·서버를 실행하는 Python 환경과 별개입니다.

재생성 결과는 `build/candidate.pptx`에 저장하며 최종 파일을 자동 덮어쓰지 않습니다. 완성 PowerPoint를 입력으로 사용한 재생성을 실행해 20장과 전체 편집 가능한 문구가 일치함을 확인했습니다. 생성 환경에 따라 글꼴 대체나 배치 차이가 발생할 수 있어 제출본 교체 전 PowerPoint에서 확인해야 합니다. PDF는 최종 PowerPoint를 열어 PDF 형식으로 내보냅니다. 공개 저장소에는 중간 렌더와 개인 환경의 절대 경로가 있는 검사 로그를 포함하지 않습니다.
