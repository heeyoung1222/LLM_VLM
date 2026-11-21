"""Ground common navigation steps in visible Korean UI text."""
import base64
import re
from functools import lru_cache
from threading import Lock

LOCK = Lock()
BLOCKED_PROMPTS = re.compile(
    r"앱권한|권한요청|권한을허용|액세스(?:를)?허용|허용하시겠|허용하겠습니까|"
    r"화면공유(?:를)?시작|화면녹화(?:를)?시작|다른앱위에표시|모든파일에대한접근|"
    r"비밀번호(?:를)?입력|비밀번호확인|PIN(?:번호)?입력|지문(?:으로)?인증|본인인증|인증번호(?:를)?입력|"
    r"결제를?확인|결제를?진행|결제수단|보안경고|보안위험|앱삭제(?:를)?확인",
    re.IGNORECASE,
)

WAIT = {
    "profile": [
        ("photo", r"^(사진 선택|사진 고르기|최근 사진|사진 및 동영상|사진 및 동영상 선택)$"),
    ],
    "contact": [
        ("recipient", r"^(받는 사람 선택|대화 상대 선택|전송 대상 선택|공유할 친구 선택)$"),
        ("contact", r"^(연락처|연락처 선택|모든 연락처)$"),
    ],
    "wallpaper": [
        ("photo", r"^(사진 선택|사진 고르기|최근 사진|사진 및 동영상|사진 및 동영상 선택)$"),
        ("wallpaper_target", r"^(배경화면 적용 위치|배경화면 설정 위치|홈 화면 및 잠금 화면)$"),
    ],
    "font_phone": [("font_size", r"^(글자 크기 및 스타일|글꼴 크기|글자 크기|글꼴 크기 및 스타일)$")],
    "font_chat": [("font_size", r"^(글자 크기 설정|글자 크기|폰트 크기)$")],
    "photo_chat": [
        ("chat_room", r"^(채팅|채팅 목록)$"),
        ("photo", r"^(사진 선택|사진, 동영상|사진·동영상|사진 및 동영상|사진/동영상)$"),
    ],
    "photo_gallery": [("photo", r"^(최근 사진|KakaoTalk|카카오톡)$")],
    "sound_ring": [
        ("volume", r"^(음량|볼륨)$"),
        ("sound_mode", r"^(소리 모드)$"),
    ],
    "sound_media": [("volume", r"^(음량|볼륨|미디어 음량)$")],
}
BUTTONS = {
    "profile": [
        ("confirm", r"^(완료|적용|설정|확인)$"),
        ("point", r"^(앨범에서 ?사진 ?선택|앨범에서 ?선택|앨범|갤러리)$"),
        ("point", r"^프로필 ?편집$"),
    ],
    "contact": [
        ("confirm", r"^(보내기|전송|확인)$"),
        ("point", r"^(카카오톡|KakaoTalk)$"),
        ("point", r"^(연락처 공유|공유)$"),
    ],
    "wallpaper": [
        ("confirm", r"^(완료|적용|배경화면 설정|확인)$"),
        ("point", r"^(갤러리|내 사진|사진에서 선택|사진)$"),
        ("point", r"^(배경화면 및 스타일|배경화면과 스타일|배경화면)$"),
    ],
    "font_phone": [
        ("point", r"^(글자 크기 및 스타일|글꼴 크기 및 스타일|글꼴 크기|글자 크기)$"),
        ("point", r"^디스플레이$"),
    ],
    "font_chat": [
        ("point", r"^(글자 크기 설정|글자 크기|폰트 크기)$"),
        ("point", r"^화면$"),
        ("point", r"^(전체 설정|설정|더보기)$"),
    ],
    "photo_chat": [
        ("point", r"^(사진, 동영상|사진·동영상|사진 및 동영상|사진/동영상|톡게시판)$"),
        ("point", r"^(채팅방 메뉴|채팅)$"),
    ],
    "photo_gallery": [("point", r"^(KakaoTalk|카카오톡|앨범|최근 사진)$")],
    "sound_ring": [("point", r"^(음량|볼륨)$"), ("point", r"^(소리 및 진동|소리와 진동)$")],
    "sound_media": [("point", r"^(음량|볼륨)$"), ("point", r"^(소리 및 진동|소리와 진동)$")],
}
CONFIRM_HEADERS = {
    "profile": r"^(?:(?:프로필 ?)?사진 ?)?미리 ?보기$",
    "contact": r"^(연락처 공유|연락처 보내기|연락처 전송|전송 확인|보내기 확인)$",
    "wallpaper": r"^(배경화면 미리보기|배경화면 설정|배경화면 적용|미리보기)$",
}


@lru_cache(maxsize=1)
def engine():
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

    return RapidOCR(params={
        "Rec.lang_type": LangRec.KOREAN,
        "Rec.ocr_version": OCRVersion.PPOCRV5,
        "Rec.model_type": ModelType.MOBILE,
        "Global.use_cls": False,
    })


def recognize(image, *, profile_header_retry=False):
    import cv2 as cv
    import numpy as np

    matrix = cv.imdecode(np.frombuffer(base64.b64decode(image), np.uint8), cv.IMREAD_COLOR)
    if matrix is None:
        return []
    height, width = matrix.shape[:2]
    with LOCK:
        result = engine()(matrix, use_cls=False)
        labels = read_boxes(result, width, height)
        if labels or not profile_header_retry or height < width * 1.7:
            return labels
        # Longer portrait screenshots can drown out sparse toolbar text.
        # This retry may recover a chooser heading, never a tappable control.
        top = matrix[:height // 5]
        header_result = engine()(top, use_cls=False)
    picker_pattern = WAIT["profile"][0][1]
    return [
        (text, box) for text, box in read_boxes(header_result, width, height)
        if box[1] < 175 and re.fullmatch(picker_pattern, text)
    ]


def read_boxes(result, width, height):
    if result.boxes is None:
        return []
    labels = []
    for points, text, score in zip(result.boxes, result.txts, result.scores):
        if score < .75:
            continue
        left, top = points.min(axis=0)
        right, bottom = points.max(axis=0)
        coords = [max(0, int(left / width * 1000) - 15), max(0, int(top / height * 1000) - 9),
                  min(1000, int(right / width * 1000) + 15), min(1000, int(bottom / height * 1000) + 9)]
        labels.append((" ".join(text.split()), coords))
    return labels


def match_screen(task, labels):
    # Never use a generic confirmation on permission, payment or security screens.
    compact = {"".join(text.split()) for text, _ in labels}
    if any(BLOCKED_PROMPTS.search(text) for text in compact) or (
        "허용안함" in compact and compact.intersection({"허용", "앱사용중에만허용", "이번만허용", "한번만허용"})
    ):
        return {"mode": "unclear"}
    # A list title takes priority over incidental buttons inside that list.
    headers = [text for text, box in labels if box[1] < 175]
    if task == "profile" and "적용 결과" in headers and "선택한사진을적용했어요" in compact:
        return {"mode": "done"}
    if task == "wallpaper" and "홈 화면" in [text for text, _ in labels] and "잠금 화면" in [text for text, _ in labels]:
        return {"mode": "wait", "choice": "wallpaper_target"}
    for choice, pattern in WAIT[task]:
        if any(re.fullmatch(pattern, text) for text in headers):
            if choice != "contact" or not any(text in ("공유", "편집") for text, _ in labels):
                return {"mode": "wait", "choice": choice}
    if task == "profile":
        friends_heading = next((box for text, box in labels if text == "친구" and box[1] < 110), None)
        if friends_heading:
            own_profile = [
                (text, box) for text, box in labels
                if text in {"내 프로필", "내프로필"} and 0 < box[0] < box[2] < 1000
                and friends_heading[3] < box[1] < box[3] <= 310
            ]
            if len(own_profile) > 1:
                return {"mode": "unclear"}
            if own_profile:
                text, box = own_profile[0]
                return {"mode": "point", "label": text, "box": box}
    for mode, pattern in BUTTONS[task]:
        # A right-side navigation action can be above the body on an iPhone.
        # Require a separate preview title aligned with that action.
        preview_titles = [
            box for text, box in labels
            if task == "profile" and mode == "confirm" and box[1] < 175
            and box[2] < 700 and re.fullmatch(CONFIRM_HEADERS[task], text)
        ]
        matches = [
            (text, box) for text, box in labels
            if 0 < box[0] < box[2] < 1000 and 0 < box[1] < box[3] < 1000
            and re.fullmatch(pattern, text)
            and (box[1] >= 160 or (
                box[0] >= 720 and text in {"완료", "적용", "확인"}
                and any(abs(box[1] - title[1]) <= 35 for title in preview_titles)
            ))
        ]
        if len(matches) > 1:
            return {"mode": "unclear"}
        if len(matches) == 1:
            label, box = matches[0]
            if mode == "confirm" and not any(
                re.fullmatch(CONFIRM_HEADERS[task], title) for title in headers
            ):
                return {"mode": "unclear"}
            return {"mode": mode, "label": label, "box": box}
    return None
