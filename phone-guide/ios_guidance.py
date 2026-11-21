"""Conservative real-iOS adapter; no Android screen matching rules are used."""
import os
from model_guidance import infer_raw
from screen_text import recognize, BLOCKED_PROMPTS

MODEL = os.environ.get("PHONE_GUIDE_MODEL", "qwen3.5:2b")
UNCLEAR = {"mode": "unclear", "text": "화면을 확인하기 어려워요. 잠시 기다려주세요.", "step": ""}
ROUTE = (
    "실제 iPhone 카카오톡에서 내 프로필 사진 변경. "
    "친구 탭 → 사용자 본인이 자기 프로필 선택 → 프로필 편집 → 프로필 사진 메뉴 → 앨범에서 사진 선택 → 미리보기 확인. "
    "연락처·채팅·사진의 개인별 항목은 사용자가 고른다. 사람의 이름이나 사진을 대신 선택하지 않는다. "
    "카카오톡 화면인지 판단하기 어려우면 unclear. iOS 설정·권한·인증 화면은 unclear. "
    "현재 OCR 글자가 유일하고 실제 버튼임이 분명할 때만 그 글자를 label로 반환한다. "
    "사진 아이콘 등 글자가 없는 버튼 위치는 추정하지 않고 unclear. 사진 선택 화면은 wait photo. "
    "완료/확인/적용도 이번 프로필 사진 변경의 미리보기 화면임이 명확해야 confirm."
)


def waiting(previous):
    if previous == 'wait:photo':
        return {'mode': 'wait', 'text': '원하는 사진을 고르세요. 고르실 때까지 기다릴게요.', 'step': previous}
    if previous == 'wait:self_profile':
        return {'mode': 'wait', 'text': '내 프로필을 직접 선택해주세요.', 'step': previous}
    return None


def analyze_ios(goal, previous, image):
    # Only the scoped first workflow is currently implemented for real iOS.
    if not isinstance(goal, str) or not any(word in goal for word in ("프로필", "프사")):
        return dict(UNCLEAR, text="현재 실제 아이폰 안내는 카카오톡 프로필 사진 변경을 준비 중입니다.")
    held = waiting(previous)
    try:
        labels = recognize(image, profile_header_retry=False)
    except Exception:
        return held or dict(UNCLEAR)
    if len(labels) < 2:
        return held or dict(UNCLEAR)
    texts = [text.replace(' ', '') for text, _ in labels]
    if any(BLOCKED_PROMPTS.search(text) for text in texts):
        return held or dict(UNCLEAR)
    # Narrow text-evidence fast paths, independent of a model response. They
    # recognize explicit states, never a name, photo, or unlabeled icon.
    picker = '사진선택' in texts and ('최근항목' in texts or '앨범' in texts)
    if picker:
        return waiting('wait:photo')
    edits = [box for text, box in labels if text.replace(' ', '') == '프로필편집']
    own_profile = any(text in ('카카오톡내프로필', '내프로필') for text in texts) and '나와의채팅' in texts
    if len(edits) > 1:
        return held or dict(UNCLEAR)
    if own_profile and len(edits) == 1 and previous != 'wait:photo':
        box = edits[0]
        if (len(box) == 4 and all(type(value) is int and 0 <= value <= 1000 for value in box)
                and 12 <= box[2] - box[0] < 760 and 12 <= box[3] - box[1] < 380):
            return {'mode': 'point', 'box': box, 'text': '‘프로필 편집’을 눌러주세요.', 'step': 'point:프로필 편집'}
    try:
        raw = infer_raw("ios_profile", "iPhone 카카오톡 프로필 사진 변경", ROUTE,
                    previous, image, labels, ("photo", "self_profile"), MODEL,
                    timeout=6, probe=True, platform="실제 iPhone iOS 카카오톡")
    except Exception:
        return held or dict(UNCLEAR)
    mode = raw.get("mode") if isinstance(raw, dict) else None
    if mode == "wait":
        if raw.get("choice") not in ("photo", "self_profile"):
            return held or dict(UNCLEAR)
        text = "원하는 사진을 고르세요. 고르실 때까지 기다릴게요." if raw.get("choice") == "photo" else "내 프로필을 직접 선택해주세요."
        return {"mode": "wait", "text": text, "step": "wait:" + raw["choice"]}
    if mode not in ("point", "confirm"):
        # Model-only completion is not evidence that Kakao changed the picture.
        return held or dict(UNCLEAR)
    label = raw.get("label")
    if not isinstance(label, str):
        return held or dict(UNCLEAR)
    label = label.strip()
    allowed = {"친구", "프로필 편집", "앨범", "앨범에서 사진 선택", "사진 선택", "완료", "확인", "적용"}
    if label not in allowed:
        return held or dict(UNCLEAR, text="사진 옆 카메라처럼 글자가 없는 버튼은 직접 눌러 주세요. 위치를 추측해서 표시하지 않아요.")
    final = label in {"완료", "확인", "적용"}
    if final:
        # A generic completion button must not exit a photo-choice wait by itself.
        # Require explicit preview context; actual Kakao variants still need evaluation.
        preview = any("미리보기" in text or "사진 편집" in text for text, _ in labels)
        if mode != "confirm" or not preview:
            return dict(UNCLEAR)
    elif held:
        # Visible unique edit text is evidence that the user left the friends
        # list by selecting their own profile; scrolling alone is insufficient.
        if not (previous == 'wait:self_profile' and label == '프로필 편집'):
            return held
    matches = [box for text, box in labels if text.replace(" ", "") == label.replace(" ", "")]
    if len(matches) != 1:
        return dict(UNCLEAR)
    box = matches[0]
    if not (len(box) == 4 and all(type(v) is int and 0 <= v <= 1000 for v in box)
            and 0 < box[2] - box[0] < 760 and 0 < box[3] - box[1] < 380):
        return dict(UNCLEAR)
    return {"mode": "point", "box": box, "text": f"‘{label}’을 눌러주세요.", "step": f"{mode}:{label}"}
