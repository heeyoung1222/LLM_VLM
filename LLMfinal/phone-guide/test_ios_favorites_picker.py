"""Observed, non-personal iOS picker chrome; no live photo fixtures."""
import unittest
from unittest.mock import patch
import ios_guidance as ios

TITLE = ('즐겨찾기v', [381, 73, 618, 116])
CLOSE = ('×', [48, 72, 143, 117])


class FavoritesPickerTests(unittest.TestCase):
    def analyze(self, labels, previous='point:profile_album'):
        with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw', return_value={'mode': 'unclear'}) as model:
            result = ios.analyze_ios('프로필 사진 변경', previous, 'mock-image')
            return result, model.called

    def test_observed_chrome_waits_without_model_or_target(self):
        for previous in ('point:profile_album', 'wait:photo'):
            result, called = self.analyze([TITLE, CLOSE], previous)
            self.assertFalse(called)
            self.assertEqual(result['step'], 'wait:photo')
            self.assertEqual(result['observed_step'], 'wait:photo')
            self.assertEqual(result['mode'], 'wait')
            self.assertNotIn('box', result)
            self.assertNotIn('visual_anchors', result)

    def test_missing_duplicate_or_wrong_geometry_not_observed(self):
        cases = [[TITLE], [CLOSE], [TITLE, TITLE, CLOSE], [TITLE, CLOSE, CLOSE],
                 [('즐겨찾기', [381, 400, 618, 443]), CLOSE],
                 [TITLE, ('×', [800, 72, 900, 117])],
                 [('가족 사진', TITLE[1]), CLOSE],
                 [TITLE, ('×', [48, 72, 55, 117])]]
        for labels in cases:
            with self.subTest(labels=labels):
                result, _ = self.analyze(labels)
                self.assertNotEqual(result.get('observed_step'), 'wait:photo')

    def test_unrelated_history_and_security_still_block(self):
        for previous in ('', 'wait:self_profile', 'confirm:profile_save', 'wait:profile_camera'):
            result, _ = self.analyze([TITLE, CLOSE], previous)
            self.assertNotEqual(result.get('observed_step'), 'wait:photo')
        result, called = self.analyze([TITLE, CLOSE, ('비밀번호', [200, 300, 600, 350])])
        self.assertFalse(called)
        self.assertEqual(result['mode'], 'unclear')

    def test_confirmation_overlay_does_not_keep_picker(self):
        for label in ('확인', '완료', '프로필 편집'):
            result, _ = self.analyze([TITLE, CLOSE, (label, [800, 72, 940, 116])])
            self.assertNotEqual(result.get('observed_step'), 'wait:photo')


if __name__ == '__main__':
    unittest.main()
