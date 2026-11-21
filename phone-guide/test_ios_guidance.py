"""Mock OCR/model contract checks, not real-iPhone accuracy measurements."""
import unittest
from unittest.mock import patch
import ios_guidance as ios


class IOSGuidanceTests(unittest.TestCase):
    def evaluate(self, raw, labels=None, previous=""):
        if labels is None:
            labels = [("카카오톡", [0, 0, 100, 50]), ("프로필 편집", [20, 100, 200, 160])]
        with patch.object(ios, "recognize", return_value=labels), patch.object(ios, "infer_raw", return_value=raw) as model:
            result = ios.analyze_ios("카카오톡 프로필 사진 변경", previous, "mock-jpeg")
            if model.called:
                self.assertEqual(model.call_args.kwargs["platform"], "실제 iPhone iOS 카카오톡")
            return result

    def test_unique_visible_label_uses_ocr_box(self):
        result = self.evaluate({"mode": "point", "label": "프로필 편집"})
        self.assertEqual(result["box"], [20, 100, 200, 160])

    def test_model_cannot_invent_coordinates(self):
        self.assertEqual(self.evaluate({"mode": "point", "label": "앨범", "box": [1, 2, 3, 4]})["mode"], "unclear")

    def test_duplicate_label_is_unclear(self):
        labels = [("프로필 편집", [0, 0, 100, 50]), ("프로필 편집", [200, 300, 400, 350])]
        self.assertEqual(self.evaluate({"mode": "point", "label": "프로필 편집"}, labels)["mode"], "unclear")

    def test_wait_never_returns_target(self):
        result = self.evaluate({"mode": "wait", "choice": "photo"})
        self.assertEqual(result["mode"], "wait")
        self.assertNotIn("box", result)
        self.assertEqual(self.evaluate({"mode": "point", "label": "프로필 편집"}, previous="wait:photo")["mode"], "wait")

    def test_final_button_requires_preview_context(self):
        labels = [("카카오톡", [0, 0, 100, 50]), ("완료", [20, 100, 200, 160])]
        self.assertEqual(self.evaluate({"mode": "confirm", "label": "완료"}, labels)["mode"], "unclear")

    def test_model_done_is_not_verified_completion(self):
        self.assertEqual(self.evaluate({"mode": "done"})["mode"], "unclear")

    def test_missing_or_sparse_ocr_does_not_call_model(self):
        for labels in ([], [('카카오톡', [0, 0, 100, 50])]):
            with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw') as model:
                self.assertEqual(ios.analyze_ios('프사', '', 'image')['mode'], 'unclear')
                model.assert_not_called()

    def test_malformed_model_is_safe(self):
        for raw in (None, [], {}, {'mode': 'wait'}, {'mode': 'wait', 'choice': 'pay'},
                    {'mode': 'point', 'label': None}, {'mode': 'point', 'label': []}):
            with self.subTest(raw=raw):
                result = self.evaluate(raw)
                self.assertEqual(result['mode'], 'unclear')
                self.assertNotIn('box', result)

    def test_confirm_preview_and_invalid_ocr_boxes(self):
        labels = [('사진 미리보기', [0, 0, 100, 50]), ('완료', [800, 100, 950, 150])]
        self.assertEqual(self.evaluate({'mode': 'confirm', 'label': '완료'}, labels)['box'], [800, 100, 950, 150])
        for box in ([True, 0, 100, 100], [-1, 0, 100, 100], [0, 0, 1000, 1000], [100, 0, 0, 100]):
            self.assertEqual(self.evaluate({'mode': 'point', 'label': '프로필 편집'}, [('카카오톡', [0, 0, 100, 50]), ('프로필 편집', box)])['mode'], 'unclear')

    def test_photo_wait_survives_sparse_screen_and_provider_failure(self):
        self.assertEqual(self.evaluate({}, labels=[], previous='wait:photo')['step'], 'wait:photo')
        with patch.object(ios, 'recognize', side_effect=RuntimeError('OCR unavailable')):
            self.assertEqual(ios.analyze_ios('프사', 'wait:photo', 'image')['step'], 'wait:photo')
        with patch.object(ios, 'recognize', return_value=[('카카오톡', [0, 0, 100, 50]), ('앨범', [100, 100, 200, 150])]), patch.object(ios, 'infer_raw', side_effect=TimeoutError()):
            self.assertEqual(ios.analyze_ios('프사', 'wait:photo', 'image')['step'], 'wait:photo')

    def test_self_profile_wait_only_exits_on_unique_edit(self):
        self.assertEqual(self.evaluate({'mode': 'point', 'label': '프로필 편집'}, previous='wait:self_profile')['mode'], 'point')
        labels = [('카카오톡', [0, 0, 100, 50]), ('앨범', [100, 100, 200, 150])]
        self.assertEqual(self.evaluate({'mode': 'point', 'label': '앨범'}, labels, 'wait:self_profile')['mode'], 'wait')

    def test_photo_wait_exits_only_on_preview_confirm(self):
        labels = [('사진 미리보기', [0, 0, 100, 50]), ('완료', [800, 100, 950, 150])]
        self.assertEqual(self.evaluate({'mode': 'confirm', 'label': '완료'}, labels, 'wait:photo')['mode'], 'point')


if __name__ == "__main__":
    unittest.main()
