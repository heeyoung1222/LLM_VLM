"""Check the phone guide boundary without running a handset or Ollama."""
import base64
import json
import unittest
from io import BytesIO
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from PIL import Image

from model_guidance import infer_raw, prepare_image
from server import Handler, ThreadingHTTPServer, analyze
from smoke_model import screenshot

PROFILE = "카톡 프사 바꿔줘"
BUTTON = ("완료", [80, 220, 280, 300])
WAIT = {"mode": "wait", "text": "원하는 사진을 고르세요.", "step": "wait:photo"}


def heading(label):
    return [(label, [35, 42, 420, 116])]


def action(label):
    return [(label, BUTTON[1])]


class GuideHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/guide"
        cls.image = screenshot("사진 선택", [])

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def send(self, payload):
        request = Request(self.url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.code, json.load(response)

    def test_valid_wait_payload_returns_no_box(self):
        with patch("server.analyze", return_value=WAIT) as mock:
            status, payload = self.send({"goal": PROFILE, "image": self.image})
        self.assertEqual(200, status)
        self.assertEqual(WAIT, payload)
        self.assertNotIn("box", payload)
        mock.assert_called_once()

    def test_invalid_input_never_calls_model(self):
        invalid_jpeg = base64.b64encode(b"\xff\xd8invalid-jpeg").decode()
        for payload in (
            {"goal": PROFILE, "image": invalid_jpeg}, {"goal": PROFILE, "image": "not base64"},
            {"goal": "  ", "image": self.image}, {"goal": PROFILE, "image": self.image, "previous": []},
            ["not", "an", "object"],
        ):
            with self.subTest(payload=payload if self.image not in str(payload) else "invalid goal/previous"):
                with patch("server.analyze") as mock:
                    status, body = self.send(payload)
                self.assertEqual(400, status, body)
                self.assertNotIn("box", body)
                mock.assert_not_called()

    def test_503_when_provider_is_unavailable(self):
        with patch("server.analyze", side_effect=URLError("offline")):
            status, body = self.send({"goal": PROFILE, "image": self.image})
        self.assertEqual(503, status)
        self.assertNotIn("box", body)

    def check_flow(self, goal, screens):
        # Test the real HTTP handler and guidance state machine. OCR labels and
        # optional VLM decisions are supplied by this simulated Android client.
        previous = ""
        for labels, raw_decision, expected in screens:
            with (
                self.subTest(goal=goal, previous=previous, expected=expected),
                patch("server.recognize", return_value=labels),
                patch("server.infer_raw", return_value=raw_decision or {}),
            ):
                status, payload = self.send({"goal": goal, "image": self.image, "previous": previous})
                self.assertEqual(200, status, payload)
                self.assertEqual(expected, payload["step"])
                if expected.startswith(("point:", "confirm:")):
                    self.assertEqual("point", payload["mode"])
                    self.assertEqual(BUTTON[1], payload["box"])
                else:
                    self.assertEqual("wait", payload["mode"])
                    self.assertNotIn("box", payload)
                previous = payload["step"]

    def test_profile_workflow_selection_back_and_verify(self):
        self.check_flow(PROFILE, [
            (action("프로필 편집"), None, "point:프로필 편집"),
            (heading("사진 선택"), None, "wait:photo"),
            ([], None, "wait:photo"),  # A transition or scrolling hides the title.
            (heading("사진 미리보기") + action("완료"), None, "confirm:완료"),
            (heading("사진 선택"), None, "wait:photo"),  # Back to the picker.
            (heading("사진 미리보기") + action("완료"), None, "confirm:완료"),
            (heading("내 프로필"), {"mode": "done"}, "wait:verify"),
        ])

    def test_contact_workflow_waits_for_contact_and_recipient(self):
        self.check_flow("카톡으로 연락처 보내줘", [
            (heading("연락처"), None, "wait:contact"),
            (action("공유"), None, "point:공유"),
            (action("카카오톡"), None, "point:카카오톡"),
            (heading("받는 사람 선택"), None, "wait:recipient"),
            ([], None, "wait:recipient"),
            (heading("연락처 공유") + action("보내기"), None, "confirm:보내기"),
        ])

    def test_wallpaper_workflow_waits_for_photo_and_target(self):
        self.check_flow("배경화면 바꿔줘", [
            (action("배경화면 및 스타일"), None, "point:배경화면 및 스타일"),
            (action("갤러리"), None, "point:갤러리"),
            (heading("사진 선택"), None, "wait:photo"),
            (heading("배경화면 미리보기") + action("적용"), None, "confirm:적용"),
            (heading("배경화면 적용 위치"), None, "wait:wallpaper_target"),
            (heading("배경화면 미리보기") + action("완료"), None, "confirm:완료"),
        ])

    def test_font_workflow_phone_and_chat_wait_for_size(self):
        self.check_flow("휴대폰 전체 글씨 크게", [
            (action("글자 크기 및 스타일"), None, "point:글자 크기 및 스타일"),
            (heading("글자 크기 및 스타일"), None, "wait:font_size"),
            ([], None, "wait:font_size"),
        ])
        self.check_flow("카톡 글씨 크게", [
            (action("화면"), None, "point:화면"),
            (action("글자 크기 설정"), None, "point:글자 크기 설정"),
            (heading("글자 크기 설정"), None, "wait:font_size"),
        ])

    def test_photo_workflow_waits_for_chat_and_photo(self):
        self.check_flow("카톡으로 받은 사진 찾아줘", [
            (heading("채팅"), None, "wait:chat_room"),
            (action("사진 및 동영상"), None, "point:사진 및 동영상"),
            (heading("사진 및 동영상"), None, "wait:photo"),
            ([], None, "wait:photo"),
        ])
        self.check_flow("갤러리에 저장한 사진 찾기", [
            (action("앨범"), None, "point:앨범"),
            (action("카카오톡"), None, "point:카카오톡"),
            (heading("KakaoTalk"), None, "wait:photo"),
        ])

    def test_sound_workflow_distinguishes_mode_and_volume(self):
        self.check_flow("전화 벨소리가 안 나", [
            (heading("소리 모드"), None, "wait:sound_mode"),
            (action("음량"), None, "point:음량"),
            (heading("음량"), None, "wait:volume"),
        ])
        self.check_flow("동영상 소리가 안 나", [
            (action("음량"), None, "point:음량"),
            (heading("음량"), None, "wait:volume"),
            ([], None, "wait:volume"),
        ])

    def test_same_input_recovers_after_provider_interruption(self):
        payload = {"goal": PROFILE, "image": self.image, "previous": "wait:photo"}
        with patch("server.recognize", return_value=action("계속")), patch(
            "server.infer_raw", side_effect=[URLError("interrupted"), {"mode": "wait", "choice": "photo"}],
        ) as mock:
            error_status, error_body = self.send(payload)
            ok_status, ok_body = self.send(payload)
        self.assertEqual(503, error_status)
        self.assertNotIn("box", error_body)
        self.assertEqual((200, WAIT), (ok_status, ok_body))
        self.assertEqual(2, mock.call_count)


class GuideModelFallbackTests(unittest.TestCase):
    def run_guide(self, raw, labels=(), previous=""):
        image = screenshot("사진 선택", [])
        with patch("server.recognize", return_value=labels), patch("server.infer_raw", return_value=raw):
            return analyze(PROFILE, previous, image)

    def test_model_point_without_unique_ocr_evidence_is_not_highlighted(self):
        for labels in ([], [("취소", BUTTON[1])], [BUTTON, ("완료", [80, 400, 280, 480])]):
            with self.subTest(labels=labels):
                result = self.run_guide({"mode": "point", "label": "완료", "box": [1, 2, 3, 4]}, labels)
                self.assertEqual("unclear", result["mode"])
                self.assertNotIn("box", result)

    def test_selection_remains_waiting_for_model_only_point(self):
        result = self.run_guide({"mode": "point", "label": "지난주"}, [("지난주", BUTTON[1])], "wait:photo")
        self.assertEqual(WAIT, result)

    def test_selection_can_continue_to_grounded_confirm(self):
        result = self.run_guide({"mode": "confirm", "label": "완료", "box": [1, 2, 3, 4]},
                                heading("사진 미리보기") + [BUTTON], "wait:photo")
        self.assertEqual("point", result["mode"])
        self.assertEqual("confirm:완료", result["step"])
        self.assertEqual(BUTTON[1], result["box"])

    def test_generic_confirmation_on_unrelated_screen_never_highlights(self):
        image = screenshot("일반 팝업", ["완료"])
        controls = (
            (PROFILE, "wait:photo", "완료"),
            ("카톡으로 연락처 보내줘", "wait:recipient", "보내기"),
            ("배경화면 바꿔줘", "wait:wallpaper_target", "적용"),
        )
        for goal, previous, button in controls:
            labels = heading("일반 팝업") + action(button)
            with (
                self.subTest(goal=goal),
                patch("server.recognize", return_value=labels),
                patch("server.infer_raw", return_value={"mode": "confirm", "label": button}) as model,
            ):
                result = analyze(goal, previous, image)
                self.assertEqual("unclear", result["mode"])
                self.assertNotIn("box", result)
                model.assert_not_called()

    def test_model_done_only_asks_user_to_verify(self):
        result = self.run_guide({"mode": "done", "finished": True}, [("사진 미리보기", BUTTON[1])], "wait:photo")
        self.assertEqual("wait:verify", result["step"])
        self.assertNotIn("box", result)


class ModelBoundaryTests(unittest.TestCase):
    def test_resized_image_keeps_raster_aspect(self):
        data = BytesIO()
        Image.new("RGB", (1080, 2400)).save(data, format="JPEG")
        prepared = prepare_image(base64.b64encode(data.getvalue()).decode())
        with Image.open(BytesIO(base64.b64decode(prepared))) as image:
            self.assertLess(image.height, 2400)
            self.assertAlmostEqual(1080 / 2400, image.width / image.height, places=3)

    def test_malformed_or_inapplicable_model_output_is_discarded(self):
        for model_text in ("invalid json", '{"mode":"wait","choice":"recipient"}', '{"mode":"point","label":[]}'):
            response = BytesIO(json.dumps({"message": {"content": model_text}}).encode())
            with self.subTest(model_text=model_text), patch("model_guidance.urlopen", return_value=response):
                self.assertEqual({}, infer_raw("profile", "profile", "route", "", "image", [], ("photo",), "local"))


if __name__ == "__main__":
    unittest.main()
