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
_DIAGNOSTIC_STEPS = frozenset(('', 'wait:photo', 'wait:self_profile',
    'wait:profile_camera', 'point:프로필 편집', 'point:profile_album',
    'confirm:profile_photo_preview', 'confirm:profile_save', 'wait:profile_returned'))


def _diagnostic_step(value):
    return value if isinstance(value, str) and value in _DIAGNOSTIC_STEPS else 'other'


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
    held_text = {
        'wait:profile_camera': '사진 메뉴나 편집 화면을 확인하고 있어요. 새 안내를 기다려주세요.',
        'point:profile_album': '사진 선택 화면에서 원하는 사진을 직접 골라주세요.',
        'confirm:profile_photo_preview': '사진 선택 다음 화면을 확인하고 있어요. 잠시 기다려주세요.',
        'confirm:profile_save': '프로필 사진이 원하는 사진으로 보이는지 확인해주세요.',
        'wait:profile_returned': '프로필 화면으로 돌아왔어요. 사진을 확인해주세요.',
    }.get(previous)
    if held_text:
        return {'mode': 'wait', 'text': held_text, 'step': previous}
    return None


def analyze_ios(goal, previous, image):
    with _diagnostic_lock:
        _diagnostics.clear()
        _diagnostics.update(ocr_count=0, edit=False, self_chat=False,
                            explicit_profile=False, blocked=False, model_called=False,
                            reason="unsupported_goal", model_timeout_seconds=6,
                            previous_step=_diagnostic_step(previous))
    try:
        image, excluded = mask_guidance_window(image)
    except Exception:
        # Mock OCR tests use non-images; real images were validated at ingress.
        excluded = []
    _diagnose(pip_regions=len(excluded))
    result = _analyze_ios(goal, previous, image)
    _diagnose(mode=result['mode'], result_step=_diagnostic_step(result.get('step')))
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
        return dict(UNCLEAR, step=previous if held else '')
    # Narrow text-evidence fast paths, independent of a model response. They
    # recognize explicit states, never a name, photo, or unlabeled icon.
    # A foreground action sheet can leave edit controls visible behind it.
    # Classify the observed photo-setting sheet before editor/picker fast paths.
    album_label = '앨범에서사진/동영상선택'
    menu_present = '프로필사진설정' in texts or album_label in texts or '커스텀프로필만들기' in texts
    if menu_present:
        controls = []
        custom_present = '커스텀프로필만들기' in texts
        third_label = '커스텀프로필만들기' if custom_present else '기본이미지적용'
        for alternatives in (('프로필사진설정',), (album_label,)):
            matches = [box for text, box in labels if text.replace(' ', '') in alternatives]
            controls.append(matches[0] if len(matches) == 1 and _valid_box(matches[0]) else None)
        if all(box is not None for box in controls):
            title, album = controls
            optional = [box for text, box in labels if text.replace(' ', '') == third_label]
            optional_valid = (not optional or (len(optional) == 1 and _valid_box(optional[0])
                                              and album[3] <= optional[0][1]))
            bottom = optional[0][3] if optional and optional_valid else album[3]
            cancels = [box for text, box in labels if text.replace(' ', '') == '취소'
                       and _valid_box(box) and box[1] >= bottom]
            centers = [(box[0] + box[2])/2 for box in (title, album) + tuple(cancels)]
            centered = all(400 <= center <= 600 for center in centers) and max(centers)-min(centers) <= 100
            if (optional_valid and len(cancels) == 1 and title[1] >= 250
                    and title[3] <= album[1] and cancels[0][3] <= 980 and centered):
                _diagnose(reason='profile_photo_menu', model_called=False)
                return {'mode': 'point', 'box': list(album),
                        'text': '‘앨범에서 사진/동영상 선택’을 눌러주세요.',
                        'step': 'point:profile_album',
                        'observed_step': 'point:profile_album',
                        'frame_anchors': [list(title), list(album), list(cancels[0])]}
        _diagnose(reason='profile_photo_menu_ambiguous', model_called=False)
        return {'mode': 'wait', 'text': '프로필 사진 메뉴를 확인하고 있어요. 앨범 항목이 보이면 직접 선택해주세요.',
                'step': previous if held else 'wait:profile_camera'}
    # iOS 27 can open the Favorites collection directly, without a photo-title.
    # Require the observed centered fixed header AND aligned top-left close UI,
    # after this workflow's album action. Never infer from personal album names.
    favorite_titles = [box for text, box in labels
                       if re.fullmatch(r'즐겨찾기[\u2228vV]?', text.replace(' ', ''))]
    picker_closes = [box for text, box in labels if text.strip() in ('×', 'X', 'x', '✕')]
    favorite_picker = False
    if (previous in ('point:profile_album', 'wait:photo')
            and len(favorite_titles) == len(picker_closes) == 1
            and not any(text in ('프로필편집', '프로필사진설정', '배경편집', '확인', '완료') for text in texts)):
        title, close = favorite_titles[0], picker_closes[0]
        favorite_picker = (all(_valid_box(box) for box in (title, close))
                           and 35 <= title[1] < title[3] <= 180
                           and 35 <= close[1] < close[3] <= 180
                           and 250 <= title[0] < title[2] <= 750
                           and 0 <= close[0] < close[2] <= 250
                           and close[2] < title[0]
                           and abs((title[1] + title[3]) - (close[1] + close[3])) <= 60)
    if favorite_picker:
        _diagnose(reason='favorites_photo_picker', model_called=False)
        result = waiting('wait:photo')
        result['observed_step'] = 'wait:photo'
        # Validate only an in-flight result; do not persist selection headers.
        result['frame_anchors'] = [list(title), list(close)]
        return result
    picker = '사진선택' in texts and ('최근항목' in texts or '앨범' in texts)
    if picker:
        _diagnose(reason="photo_picker")
        # Headers may remain visible beneath a selection/confirmation sheet.
        # Transition waits must be reanalyzed, not cached by unchanged headers.
        result = waiting('wait:photo')
        titles = [box for text, box in labels if text.replace(' ', '') == '사진선택']
        sections = [box for text, box in labels if text.replace(' ', '') in ('최근항목', '앨범')]
        if (len(titles) == len(sections) == 1
                and all(_valid_box(box) for box in (titles[0], sections[0]))
                and list(titles[0]) != list(sections[0])):
            result['observed_step'] = 'wait:photo'
        return result
    # Observed photo-edit preview has no title: a back icon, the photograph,
    # editing tools and one top-right Confirm. It is not the profile Save page.
    photo_flow = previous in ('point:profile_album', 'wait:photo', 'confirm:profile_photo_preview')
    confirm_boxes = [box for text, box in labels if text.replace(' ', '') == '확인']
    other_context = any(text in ('취소', '완료', '배경편집', '사진선택', '최근항목', '앨범')
                        or text.startswith('상태메시지') for text in texts)
    if (photo_flow and not other_context and len(confirm_boxes) == 1
            and _valid_box(confirm_boxes[0]) and confirm_boxes[0][0] >= 650
            and confirm_boxes[0][3] <= 200):
        _diagnose(reason='profile_photo_preview_confirm', model_called=False)
        return {'mode': 'wait',
                'text': '원하는 사진이면 오른쪽 위 ‘확인’을 눌러주세요.',
                'step': 'confirm:profile_photo_preview'}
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
        if camera_context and previous in ('point:profile_album', 'wait:photo', 'confirm:profile_photo_preview', 'confirm:profile_save'):
            # Returning to this identical editor does not prove selection rather
            # than cancellation. Ask the user to verify the picture, not claim it.
            _diagnose(reason='profile_save_review', model_called=False)
            return {'mode': 'point', 'box': list(done),
                    'text': '프로필 사진이 원하는 사진이면 오른쪽 위 ‘완료’를 눌러 저장하세요.',
                    'step': 'confirm:profile_save'}
        if camera_context:
            _diagnose(reason='profile_camera_text', model_called=False)
            return {'mode': 'wait',
                    'text': '프로필 사진 오른쪽 아래의 작은 카메라 버튼을 눌러주세요.',
                    'step': 'wait:profile_camera'}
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
                         and decorations[0][1] >= 200
                         and decorations[0][1] > edits[0][3])
    own_profile = (explicit_profile and len(chats) == 1) or action_row or current_layout or decoration_layout
    _diagnose(edit=bool(edits), self_chat=bool(chats), explicit_profile=explicit_profile,
              reason="no_fastpath")
    if len(edits) > 1:
        _diagnose(reason="duplicate_edit")
        return held or dict(UNCLEAR)
    if own_profile and previous in ('wait:profile_camera', 'point:profile_album', 'wait:photo',
                                    'confirm:profile_photo_preview', 'confirm:profile_save',
                                    'wait:profile_returned'):
        _diagnose(reason='profile_save_returned', model_called=False)
        return waiting('wait:profile_returned')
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
            return held or dict(UNCLEAR)
    elif held:
        # Visible unique edit text is evidence that the user left the friends
        # list by selecting their own profile; scrolling alone is insufficient.
        if not (previous == 'wait:self_profile' and label == '프로필 편집'):
            return held
    matches = [box for text, box in labels if text.replace(" ", "") == label.replace(" ", "")]
    if len(matches) != 1:
        return held or dict(UNCLEAR)
    box = matches[0]
    if not _valid_box(box):
        return held or dict(UNCLEAR)
    step = 'confirm:profile_photo_preview' if final else f'{mode}:{label}'
    return {"mode": "point", "box": box, "text": f"‘{label}’을 눌러주세요.", "step": step}
