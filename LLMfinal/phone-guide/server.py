"""Local vision endpoint for the Android phone guide."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
from time import perf_counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from model_guidance import infer_raw, prepare_image
from screen_text import CONFIRM_HEADERS, match_screen, recognize
import re

TASKS = {
    "profile": (
        "카카오톡 내 프로필 사진 변경",
        "카카오톡 실행 → 친구 화면에서 내 프로필 → 프로필 편집 → 사진 메뉴 → 앨범 → 사진 선택 → 미리보기/적용",
    ),
    "contact": (
        "연락처 카드 한 건을 카카오톡으로 공유",
        "연락처 앱 → 연락처 선택 → 공유 → 카카오톡 → 받는 사람 선택 → 확인/보내기",
    ),
    "wallpaper": (
        "안드로이드 휴대폰 배경화면 변경",
        "휴대폰 설정에서 배경화면 관련 메뉴 또는 홈 화면 배경화면 메뉴 → 갤러리 → 사진 선택 → 미리보기 → 홈/잠금 화면 선택 → 적용",
    ),
    "font_phone": ("휴대폰 전체 글씨 크게", "설정 → 디스플레이 → 글자 크기 및 스타일 → 글자 크기 선택"),
    "font_chat": ("카카오톡 글씨 크게", "카카오톡 → 더보기 → 설정 → 화면 → 글자 크기 → 원하는 크기 선택"),
    "photo_chat": ("카카오톡 받은 사진 찾기", "채팅 → 받은 채팅방 직접 선택 → 채팅방 메뉴 → 사진·동영상 → 사진 직접 선택"),
    "photo_gallery": ("저장한 사진을 갤러리에서 찾기", "갤러리 → 최근 사진 또는 앨범 → 카카오톡 앨범 → 사진 직접 선택"),
    "sound_ring": ("전화 벨소리 점검", "소리 설정 → 무음·진동 여부 확인 → 소리 모드 또는 벨소리 음량 확인 → 사용자가 음량 선택"),
    "sound_media": ("동영상 소리 점검", "소리 설정 → 음량 → 미디어 음량 확인 → 사용자가 음량 선택. 영상이 개별 음소거되었는지도 필요하면 안내"),
}
CHOICES = {
    "photo": "원하는 사진을 고르세요.",
    "contact": "보낼 연락처를 고르세요.",
    "recipient": "받을 사람을 고르세요.",
    "wallpaper_target": "홈 화면이나 잠금 화면 중 원하는 곳을 고르세요.",
    "font_size": "글씨 크기를 읽기 편한 크기로 조절하세요. 충분히 확인한 뒤 돌아가세요.",
    "chat_room": "사진을 받은 채팅방을 고르세요.",
    "volume": "원하는 소리 크기를 직접 조절하세요.",
    "sound_mode": "벨소리를 듣고 싶으면 소리 모드를 선택하세요.",
}
TASK_CHOICES = {
    "profile": ("photo",), "contact": ("contact", "recipient"),
    "wallpaper": ("photo", "wallpaper_target"),
    "font_phone": ("font_size",), "font_chat": ("font_size",),
    "photo_chat": ("chat_room", "photo"), "photo_gallery": ("photo",),
    "sound_ring": ("volume", "sound_mode"), "sound_media": ("volume",),
}
MODEL = os.environ.get("PHONE_GUIDE_MODEL", "qwen3.5:2b")


def task_for(goal):
    compact = "".join(goal.split())
    if any(word in compact for word in ("글씨", "글자", "폰트")):
        return "font_chat" if "카톡" in compact or "카카오톡" in compact else "font_phone"
    if any(word in compact for word in ("소리", "음량", "무음", "진동")):
        return "sound_ring" if any(word in compact for word in ("벨소리", "전화", "무음", "진동")) else "sound_media"
    if "사진" in compact and any(word in compact for word in ("받은", "찾", "저장", "어디서", "어디있", "보고싶")):
        return "photo_gallery" if "갤러리" in compact or "저장" in compact else "photo_chat"
    if any(word in compact for word in ("배경화면", "잠금화면", "홈화면")):
        return "wallpaper"
    if any(word in compact for word in ("연락처", "주소록", "번호")):
        return "contact"
    if any(word in compact for word in ("프사", "프로필", "카톡사진", "카카오톡사진")):
        return "profile"
    return None


def guide_result(raw, task=None):
    mode = raw.get("mode")
    label = raw.get("label")
    box = raw.get("box")
    if mode == "wait" and raw.get("choice") in CHOICES:
        choice = raw["choice"]
        text = CHOICES[choice]
        if choice == "volume":
            text = "‘벨소리’ 음량을 확인하고 원하는 크기로 조절하세요." if task == "sound_ring" else "‘미디어’ 음량을 확인하고 원하는 크기로 조절하세요."
        return {"mode": mode, "text": text, "step": "wait:" + choice}
    if mode in ("point", "confirm") and isinstance(label, str) and 0 < len(label.strip()) <= 32:
        label = label.strip()
        valid_box = (isinstance(box, list) and len(box) == 4
                     and all(type(value) is int and 0 <= value <= 1000 for value in box)
                     and 12 <= box[2] - box[0] <= 760 and 12 <= box[3] - box[1] <= 380)
        if valid_box:
            confirm = mode == "confirm"
            return {"mode": "point", "box": box, "step": mode + ":" + label,
                    "text": f"선택한 내용이 맞으면 ‘{label}’을 누르세요." if confirm else f"‘{label}’을 누르세요."}
    if mode == "done":
        return {"mode": "wait", "text": "원하는 결과가 화면에 보이면 ‘안내 끝내기’를 눌러 주세요.", "step": "wait:verify"}
    return {"mode": "unclear", "text": "누를 곳이 아직 확실하지 않아요. 작업할 앱 화면을 열어 주세요.", "step": ""}


def analyze(goal, previous, image, *, allow_model=True, model_timeout=105, probe_model=False):
    task = task_for(goal)
    if task is None:
        return {"mode": "done", "text": "예를 들어 ‘글씨를 크게 하고 싶어’처럼 원하는 일을 말해 주세요.", "step": ""}
    title, route = TASKS[task]
    try:
        labels = recognize(image, profile_header_retry=(task == "profile"))
    except Exception:
        labels = []
    if not labels:
        choice = previous.removeprefix("wait:")
        if previous.startswith("wait:") and choice in TASK_CHOICES[task]:
            return guide_result({"mode": "wait", "choice": choice}, task)
        return guide_result({})
    grounded = match_screen(task, labels)
    if grounded:
        return guide_result(grounded, task)
    if not allow_model:
        return None
    if model_timeout == 105 and not probe_model:
        raw = infer_raw(task, title, route, previous, image, labels, TASK_CHOICES[task], MODEL)
    else:
        raw = infer_raw(task, title, route, previous, image, labels, TASK_CHOICES[task], MODEL,
                        timeout=model_timeout, probe=probe_model)
    if not isinstance(raw, dict):
        return guide_result({})
    if raw.get("mode") in ("point", "confirm"):
        # Never draw a circle from model coordinates alone.
        label = str(raw.get("label", "")).replace(" ", "")
        if raw["mode"] == "confirm" or label in {"완료", "적용", "설정", "확인", "보내기", "전송", "배경화면설정"}:
            pattern = CONFIRM_HEADERS.get(task)
            if not pattern or not any(box[1] < 175 and re.fullmatch(pattern, title) for title, box in labels):
                return guide_result({})
        if previous.startswith("wait:"):
            # Selection screens can contain OCR-readable names. A model point
            # at one of those names does not establish that selection ended.
            if raw["mode"] != "confirm" or label not in {"완료", "적용", "설정", "확인", "보내기", "전송"}:
                choice = previous.removeprefix("wait:")
                if choice in TASK_CHOICES[task]:
                    return guide_result({"mode": "wait", "choice": choice}, task)
                return guide_result({})
        matches = [box for text, box in labels if text.replace(" ", "") == label]
        if len(matches) != 1:
            return guide_result({})
        raw["box"] = matches[0]
    if raw.get("mode") == "wait" and raw.get("choice") not in TASK_CHOICES[task]:
        return guide_result({})
    return guide_result(raw, task)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def send_json(self, status, data, elapsed_ms=None):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if elapsed_ms is not None:
            self.send_header("Server-Timing", f"guide;dur={elapsed_ms:.1f}")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass

    def do_GET(self):
        if self.path == "/iphone":
            body = Path(__file__).with_name("iphone.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_json(200 if self.path == "/health" else 404, {"service": "phone-guide"})

    def do_POST(self):
        start = perf_counter()
        if self.path != "/guide":
            self.send_json(404, {"error": "not found"})
            return
        try:
            address = ipaddress.ip_address(self.client_address[0])
            if not (address.is_private or address.is_loopback):
                self.send_json(403, {"error": "local network only"})
                return
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 3_000_000:
                raise ValueError
            body = self.rfile.read(size)
            if len(body) != size:
                raise ValueError
            data = json.loads(body)
            if not isinstance(data, dict):
                raise ValueError
            goal, image, previous = data["goal"], data["image"], data.get("previous", "")
            if not all(isinstance(value, str) for value in (goal, previous, image)):
                raise ValueError
            if not goal.strip() or len(goal) > 250 or len(previous) > 100:
                raise ValueError
            image = prepare_image(image)
        except (ValueError, KeyError, TypeError, OSError):
            self.send_json(400, {"error": "invalid request"})
            return
        try:
            result = analyze(goal, previous, image)
            self.send_json(200, result, elapsed_ms=(perf_counter() - start) * 1000)
        except (OSError, ValueError, KeyError, TypeError):
            self.send_json(503, {"error": "local model unavailable"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    print(f"Phone guide: http://{args.host}:{args.port}", flush=True)
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()
