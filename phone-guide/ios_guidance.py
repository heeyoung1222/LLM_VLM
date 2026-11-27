"""Conservative real-iOS adapter; no Android screen matching rules are used."""
import os
import re
import threading
from model_guidance import infer_raw
from screen_text import recognize, BLOCKED_PROMPTS
from pip_visual_mask import mask_guidance_window

MODEL = os.environ.get("PHONE_GUIDE_MODEL", "qwen3.5:2b")
_diagnostic_lock = threading.Lock()
_diagnostics = {}


def _diagnose(**values):
    with _diagnostic_lock:
        _diagnostics.update(values)


def get_diagnostics():
    """Last analysis metadata only; never images, OCR text, names, or error strings."""
    with _diagnostic_lock:
        return dict(_diagnostics)


def _valid_box(box):
    return (isinstance(box, (list, tuple)) and len(box) == 4
            and all(type(v) is int and 0 <= v <= 1000 for v in box)
            and 12 <= box[2] - box[0] < 760 and 12 <= box[3] - box[1] < 380)


def _self_chat_label(text):
    # The outlined chat icon may be recognized as a leading Korean ㅇ or circle.
    return re.fullmatch(r'[ㅇ○◯◎O0o]*나와의채팅', text.replace(' ', '')) is not None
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
    with _diagnostic_lock:
        _diagnostics.clear()
        _diagnostics.update(ocr_count=0, edit=False, self_chat=False,
                            explicit_profile=False, blocked=False, model_called=False,
                            reason="unsupported_goal", model_timeout_seconds=6)
    try:
        image, excluded = mask_guidance_window(image)
    except Exception:
        # Mock OCR tests use non-images; real images were validated at ingress.
        excluded = []
    _diagnose(pip_regions=len(excluded))
    result = _analyze_ios(goal, previous, image)
    _diagnose(mode=result['mode'])
    return result


def _analyze_ios(goal, previous, image):
    # Only the scoped first workflow is currently implemented for real iOS.
    if not isinstance(goal, str) or not any(word in goal for word in ("프로필", "프사")):
        return dict(UNCLEAR, text="현재 실제 아이폰 안내는 카카오톡 프로필 사진 변경을 준비 중입니다.")
    held = waiting(previous)
    try:
        labels = recognize(image, profile_header_retry=False)
    except Exception:
        _diagnose(reason="ocr_failed")
        return held or dict(UNCLEAR)
    labels = [(text, box) for text, box in labels
              if isinstance(text, str)]
    _diagnose(ocr_count=len(labels))
    if len(labels) < 2:
        _diagnose(reason="sparse_ocr")
        return held or dict(UNCLEAR)
    texts = [text.replace(' ', '') for text, _ in labels]
    security = (any(BLOCKED_PROMPTS.search(text) for text in texts)
                or any(text in ('비밀번호', '암호입력', 'FaceID', 'TouchID') for text in texts)
                or ('허용안함' in texts and any(text in ('허용', '전체접근허용', '제한된접근허용') for text in texts)))
    if security:
        _diagnose(blocked=True, reason="blocked_prompt")
        return held or dict(UNCLEAR)
    # Narrow text-evidence fast paths, independent of a model response. They
    # recognize explicit states, never a name, photo, or unlabeled icon.
    picker = '사진선택' in texts and ('최근항목' in texts or '앨범' in texts)
    if picker:
        _diagnose(reason="photo_picker")
        result = waiting('wait:photo')
        picker_anchors = []
        for alternatives in (('사진선택',), ('최근항목', '앨범')):
            matches = [box for text, box in labels if text.replace(' ', '') in alternatives]
            if len(matches) == 1 and _valid_box(matches[0]):
                picker_anchors.append(list(matches[0]))
        if len(picker_anchors) == 2:
            result['visual_anchors'] = picker_anchors
        return result
    # Explicit edit-page context permits a relative textual instruction only.
    # Do not invent a bounding box for an unlabeled camera icon.
    edit_controls = []
    for expected in ('취소', '완료', '상태메시지를입력해주세요', '배경편집'):
        matches = [box for text, box in labels
                   if text.replace(' ', '').rstrip('.。') == expected]
        edit_controls.append(matches[0] if len(matches) == 1 and _valid_box(matches[0]) else None)
    if all(box is not None for box in edit_controls):
        cancel, done, status, background = edit_controls
        camera_context = (cancel[2] <= 350 and done[0] >= 650
                          and max(cancel[3], done[3]) <= 200
                          and abs(cancel[1] - done[1]) <= 80
                          and 350 <= status[1] < background[1]
                          and status[3] <= background[1] and background[3] <= 850)
        if camera_context and previous != 'wait:photo':
            _diagnose(reason='profile_camera_text', model_called=False)
            return {'mode': 'wait', 'text': '프로필 사진 오른쪽 아래의 작은 카메라 버튼을 눌러주세요.',
                    'step': 'wait:profile_camera',
                    'visual_anchors': [list(cancel), list(done), list(background)]}
    edits = [box for text, box in labels if text.replace(' ', '') == '프로필편집']
    chats = [box for text, box in labels if _self_chat_label(text)]
    posts = [box for text, box in labels if text.replace(' ', '') == '새게시물']
    decorations = [box for text, box in labels
                   if re.fullmatch(r'(?:[<>☆✧✨✩]*|스)AI프로필꾸미기', text.replace(' ', ''))]
    explicit_profile = any(text in ('카카오톡내프로필', '내프로필') for text in texts)
    # Actual Kakao self-profile has a bottom action row without a title. Two
    # unique, separate, horizontally aligned action labels are required; neither
    # a quoted chat sentence nor a lone edit label establishes this fast path.
    action_row = (len(edits) == len(chats) == 1 and _valid_box(edits[0])
                  and _valid_box(chats[0]) and min(edits[0][1], chats[0][1]) >= 450
                  and abs((edits[0][1] + edits[0][3]) - (chats[0][1] + chats[0][3])) <= 160
                  and (edits[0][2] <= chats[0][0] or chats[0][2] <= edits[0][0]))
    # Current Kakao layout: edit at top-right, personal chat and new-post actions
    # in a separate lower row. All coordinates come from OCR, never constants.
    current_layout = (len(edits) == len(chats) == len(posts) == 1
                      and all(_valid_box(box) for box in (edits[0], chats[0], posts[0]))
                      and edits[0][0] >= 450 and edits[0][3] <= 250
                      and chats[0][1] >= 400 and posts[0][1] >= 400
                      and chats[0][2] <= posts[0][0]
                      and abs((chats[0][1] + chats[0][3]) - (posts[0][1] + posts[0][3])) <= 100)
    # The PiP window can occlude the lower action row. Require another unique
    # profile-specific control below the unique top-right edit button instead.
    decoration_layout = (len(edits) == len(decorations) == 1
                         and all(_valid_box(box) for box in (edits[0], decorations[0]))
                         and edits[0][0] >= 450 and edits[0][3] <= 250
                         and decorations[0][1] >= 400
                         and decorations[0][1] > edits[0][3])
    own_profile = (explicit_profile and len(chats) == 1) or action_row or current_layout or decoration_layout
    _diagnose(edit=bool(edits), self_chat=bool(chats), explicit_profile=explicit_profile,
              reason="no_fastpath")
    if len(edits) > 1:
        _diagnose(reason="duplicate_edit")
        return held or dict(UNCLEAR)
    if own_profile and len(edits) == 1 and previous != 'wait:photo':
        box = edits[0]
        if _valid_box(box):
            _diagnose(reason="profile_top_edit_layout" if current_layout else "profile_action_row" if action_row else "explicit_profile")
            result = {'mode': 'point', 'box': list(box), 'text': '‘프로필 편집’을 눌러주세요.', 'step': 'point:프로필 편집'}
            if decoration_layout:
                _diagnose(reason='profile_decoration_layout')
                result['visual_anchors'] = [list(box), list(decorations[0])]
            if len(chats) == 1 and _valid_box(chats[0]):
                result['visual_anchors'] = [list(box), list(chats[0])]
                if current_layout:
                    result['visual_anchors'].append(list(posts[0]))
            return result
    try:
        _diagnose(model_called=True, reason="model_fallback")
        raw = infer_raw("ios_profile", "iPhone 카카오톡 프로필 사진 변경", ROUTE,
                    previous, image, labels, ("photo", "self_profile"), MODEL,
                    timeout=6, probe=True, platform="실제 iPhone iOS 카카오톡")
    except Exception as error:
        timed_out = isinstance(error, TimeoutError) or "timed out" in str(error).lower() or "timeout" in str(error).lower()
        _diagnose(reason="model_timeout" if timed_out else "model_unavailable")
        return held or dict(UNCLEAR, text="화면 해석이 지연되거나 연결되지 않았어요. 지금 표시된 위치를 누르지 말고 잠시 기다려 주세요.")
    mode = raw.get("mode") if isinstance(raw, dict) else None
    if mode == "wait":
        if raw.get("choice") not in ("photo", "self_profile"):
            return held or dict(UNCLEAR)
        text = "원하는 사진을 고르세요. 고르실 때까지 기다릴게요." if raw.get("choice") == "photo" else "내 프로필을 직접 선택해주세요."
        return {"mode": "wait", "text": text, "step": "wait:" + raw["choice"]}
    if mode not in ("point", "confirm"):
        _diagnose(reason="model_unresolved")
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
    if not _valid_box(box):
        return dict(UNCLEAR)
    return {"mode": "point", "box": box, "text": f"‘{label}’을 눌러주세요.", "step": f"{mode}:{label}"}
