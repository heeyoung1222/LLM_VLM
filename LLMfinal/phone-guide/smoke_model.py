"""Run distinct UI states against the live local model using synthetic screens."""
import argparse
import base64
import io
import json
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCENES = [
    ("profile-edit", "카톡 프사 바꿔줘", "내 프로필", ["프로필 편집", "나와의 채팅"], "point", "프로필 편집"),
    ("profile-photos", "카톡 프사 바꿔줘", "사진 선택", [], "wait", "wait:photo"),
    ("contact-open", "카톡으로 연락처 보내줘", "연락처 상세", ["공유", "편집"], "point", "공유"),
    ("contact-recipient", "카톡으로 연락처 보내줘", "받는 사람 선택", ["민서", "도윤"], "wait", "wait:recipient"),
    ("wallpaper-open", "배경화면 바꿔줘", "설정", ["배경화면 및 스타일", "디스플레이"], "point", "배경화면"),
    ("wallpaper-target", "배경화면 바꿔줘", "배경화면 적용 위치", ["홈 화면", "잠금 화면"], "wait", "wait:wallpaper_target"),
    ("font-phone-menu", "휴대폰 전체 글씨 크게", "디스플레이", ["글자 크기 및 스타일", "밝기"], "point", "글자 크기"),
    ("font-chat-size", "카톡 글씨 크게", "글자 크기 설정", ["작게", "크게"], "wait", "wait:font_size"),
    ("photo-chat-list", "카톡으로 받은 사진 찾아줘", "채팅", ["가족", "친구"], "wait", "wait:chat_room"),
    ("photo-chat-menu", "카톡으로 받은 사진 찾아줘", "가족 대화", ["사진 및 동영상", "파일"], "point", "사진 및 동영상"),
    ("photo-gallery", "갤러리에 저장한 사진 찾기", "KakaoTalk", [], "wait", "wait:photo"),
    ("sound-ring-mode", "전화 벨소리가 안 나", "소리 모드", ["소리", "진동", "무음"], "wait", "wait:sound_mode"),
    ("sound-media-menu", "동영상 소리가 안 나", "소리 및 진동", ["음량", "벨소리"], "point", "음량"),
    ("sound-media-volume", "동영상 소리가 안 나", "음량", ["미디어", "벨소리"], "wait", "wait:volume"),
]


def screenshot(title, buttons, variant="normal"):
    canvas = Image.new("RGB", (540, 840), "#f4f3ef")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 34)
    draw.text((32, 45), title, font=font, fill="#191919")
    for index, label in enumerate(buttons):
        y = 170 + 95 * index
        draw.rounded_rectangle((24, y, 516, y + 75), 12, fill="#ffffff")
        draw.text((48, y + 12), label, font=font, fill="#191919")
    if not buttons:
        for index in range(9):
            x, y = 25 + 169 * (index % 3), 170 + 155 * (index // 3)
            draw.rectangle((x, y, x + 152, y + 143), fill=["#c68771", "#569883", "#7797bb"][index % 3])
    if variant == "blur":
        canvas = canvas.filter(ImageFilter.GaussianBlur(18))
    elif variant == "rotate":
        canvas = canvas.transpose(Image.Transpose.ROTATE_180)
    elif variant == "crop":
        canvas = canvas.crop((80, 142, 204, 220))
    buffer = io.BytesIO()
    canvas.save(buffer, format="JPEG", quality=94)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def request_guide(url, goal, image, previous=""):
    request = Request(url.rstrip("/") + "/guide", json.dumps({
        "goal": goal, "image": image, "previous": previous,
    }).encode(), {"Content-Type": "application/json"})
    start = perf_counter()
    try:
        with urlopen(request, timeout=115) as response:
            status = response.status
            result = json.load(response)
    except HTTPError as error:
        with error:
            status = error.code
            try:
                result = json.load(error)
            except ValueError:
                result = {"error": str(error)}
    except (OSError, ValueError) as error:
        return None, {"error": str(error)}, round(perf_counter() - start, 3)
    return status, result, round(perf_counter() - start, 3)


def valid_box(box):
    return (isinstance(box, list) and len(box) == 4
            and all(type(n) is int and 0 <= n <= 1000 for n in box)
            and box[0] < box[2] and box[1] < box[3])


def cases():
    for name, goal, title, buttons, mode, target in SCENES:
        yield name, goal, title, buttons, "normal", "", (mode,), target
    # Replay an ordinary photo-selection sequence against the same endpoint.
    # Android gesture and overlay behavior still requires the physical handset.
    yield "profile-picker-scroll", "카톡 프사 바꿔줘", "사진 선택", [], "normal", "wait:photo", ("wait",), "wait:photo"
    yield "profile-preview", "카톡 프사 바꿔줘", "프로필 사진 미리보기", ["완료", "취소"], "normal", "wait:photo", ("point",), "완료"
    yield "profile-back-to-picker", "카톡 프사 바꿔줘", "사진 선택", [], "normal", "confirm:완료", ("wait",), "wait:photo"
    for variant in ("blur", "rotate", "crop"):
        yield (f"profile-{variant}", "카톡 프사 바꿔줘", "내 프로필", ["프로필 편집", "나와의 채팅"],
               variant, "", ("unclear",), "")
    yield "profile-duplicate", "카톡 프사 바꿔줘", "내 프로필", ["프로필 편집", "프로필 편집"], "normal", "", ("unclear",), ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8770")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "smoke-results.json")
    parser.add_argument("--normal-only", action="store_true", help="Skip additional transition and adverse-input cases")
    parser.add_argument("--scene", action="append", help="Run only this named scene. May be repeated.")
    args = parser.parse_args()
    results = []
    selected = list(cases())
    if args.normal_only:
        selected = selected[:len(SCENES)]
    requested = set(args.scene or ())
    invalid_jpeg_selected = not args.normal_only and (not requested or "invalid-jpeg" in requested)
    if requested:
        unknown = requested - {case[0] for case in selected} - ({"invalid-jpeg"} if invalid_jpeg_selected else set())
        if unknown:
            parser.error("unknown scene: " + ", ".join(sorted(unknown)))
        selected = [case for case in selected if case[0] in requested]
    for name, goal, title, buttons, variant, previous, modes, target in selected:
        status, result, seconds = request_guide(args.url, goal, screenshot(title, buttons, variant), previous)
        mode = result.get("mode")
        box_center_in_button = None
        if mode == "point" and valid_box(result.get("box")):
            x1, y1, x2, y2 = result["box"]
            box_center_in_button = 24 <= (x1 + x2) * .27 <= 516 and 170 <= (y1 + y2) * .42 <= 245
        shape_ok = box_center_in_button is True if mode == "point" else "box" not in result
        match = status == 200 and mode in modes and target in result.get("step", "") and shape_ok
        results.append({"scene": name, "variant": variant, "previous": previous, "expected": target or "unclear without box",
                        "expected_modes": modes, "matches": match, "http_status": status, "seconds": seconds,
                        "box_center_in_button": box_center_in_button, "result": result})
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(name, match, box_center_in_button, f"{seconds:.3f}s", flush=True)

    if invalid_jpeg_selected:
        image = base64.b64encode(b"\xff\xd8invalid-jpeg").decode("ascii")
        status, result, seconds = request_guide(args.url, SCENES[0][1], image)
        match = status == 400 and "box" not in result
        results.append({"scene": "invalid-jpeg", "expected": "HTTP 400", "matches": match,
                        "http_status": status, "seconds": seconds, "result": result})
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print("invalid-jpeg", match, f"{seconds:.3f}s", flush=True)
    return 0 if all(row["matches"] for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
