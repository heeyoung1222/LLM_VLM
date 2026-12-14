"""Capture-mode policy/echo tests, not physical iPhone screenshot evidence."""
import base64
import io
import unittest
import threading
from unittest.mock import patch
from PIL import Image, ImageDraw
from iphone_relay_state import RelayState
import test_iphone_relay as relay_tests
settled = relay_tests.settled


def screen(marker, interior='white', control='white'):
    image = Image.new('RGB', (480, 1040), (110, 120, 130))
    d = ImageDraw.Draw(image)
    d.rectangle((280, 70, 380, 110), fill=control)
    if marker:
        d.rectangle((50, 620, 450, 920), fill=interior, outline=(0, 220, 180), width=8)
    data = io.BytesIO(); image.save(data, 'JPEG', quality=85)
    return base64.b64encode(data.getvalue()).decode('ascii')


class PresentationCaptureStateTests(unittest.TestCase):
    def test_pip_only_changes_do_not_discard_inflight_analysis_but_ui_changes_do(self):
        entered, release = threading.Event(), threading.Event();calls=[]
        def analyze(*args):
            calls.append(args);entered.set()
            if not release.wait(2): raise AssertionError('test release timed out')
            return {'mode':'point','text':'next','box':[570,70,795,115],'step':'point:profile_album'}
        state=RelayState(analyze)
        state.set_goal('프사',allow_movement=False,presentation_capture=True)
        state.submit(1,'프사',screen(True,interior='white'))
        self.assertTrue(entered.wait(2));generation=state.generation
        state.submit(2,'프사',screen(True,interior='black'))
        self.assertEqual(state.generation,generation)
        release.set();settled(state)
        self.assertEqual(len(calls),1)
        self.assertIsNotNone(state.candidate_box)
        state.submit(3,'프사',screen(True,interior='black',control='black'))
        settled(state)
        self.assertGreater(state.generation,generation)
        self.assertEqual(len(calls),2)

    def test_missing_marker_never_calls_analyzer_or_reuses_target(self):
        called = []
        state = RelayState(lambda *a: called.append(a))
        state.set_goal('프사', allow_movement=False, presentation_capture=True)
        state.previous = 'wait:photo'
        state.candidate_box = [100, 100, 200, 200]
        state.visual_instruction = 'old instruction'
        state.guide_image = screen(True)
        state.guide_goal = '카카오톡 프로필 사진 바꾸기'
        state.command['action'] = 'wait'
        with patch('iphone_relay_state.anchors_match', return_value=True):
            state.submit(1, '프사', screen(False)); settled(state)
        self.assertEqual(called, [])
        self.assertIsNone(state.candidate_box)
        self.assertIsNone(state.visual_instruction)
        self.assertEqual(state.previous, 'wait:photo')
        self.assertEqual(state.anchor_reuses, 0)

    def test_marker_is_removed_before_analysis_and_original_coordinates_remain(self):
        seen = []
        def analyze(goal, previous, image):
            seen.append(Image.open(io.BytesIO(base64.b64decode(image))))
            return {'mode': 'point', 'text': 'next', 'box': [570, 70, 795, 115], 'step': 'point:프로필 편집'}
        state = RelayState(analyze)
        state.set_goal('프사', allow_movement=False, presentation_capture=True)
        state.submit(1, '프사', screen(True)); settled(state)
        self.assertEqual(len(seen), 1)
        self.assertLess(sum(seen[0].getpixel((200, 750))), 90)
        self.assertGreater(min(seen[0].getpixel((320, 90))), 240)
        self.assertEqual(seen[0].size, (480, 1040))
        self.assertEqual(state.candidate_box, [570, 70, 795, 115])
        state.stop(); self.assertFalse(state.presentation_capture)

    def test_normal_mode_does_not_require_marker(self):
        seen = []
        state = RelayState(lambda *a: seen.append(a) or {'mode':'wait','text':'normal'})
        state.set_goal('프사', allow_movement=False)
        state.submit(1, '프사', screen(False)); settled(state)
        self.assertEqual(len(seen), 1)

    def test_inflight_result_cannot_restore_target_after_marker_disappears(self):
        entered, release = threading.Event(), threading.Event()
        def analyze(*args):
            entered.set()
            if not release.wait(2): raise AssertionError('test release timed out')
            return {'mode':'point','text':'obsolete','box':[570,70,795,115],'step':'obsolete'}
        state = RelayState(analyze)
        state.set_goal('프사', allow_movement=False, presentation_capture=True)
        state.previous = 'wait:photo'
        state.submit(1, '프사', screen(True))
        self.assertTrue(entered.wait(2))
        state.submit(2, '프사', screen(False))
        release.set(); settled(state)
        self.assertIsNone(state.candidate_box)
        self.assertIsNone(state.visual_instruction)
        self.assertEqual(state.previous, 'wait:photo')


class PresentationCaptureHTTPTests(unittest.TestCase):
    # Reuse the existing fixture without inheriting its unrelated tests.
    setUp = relay_tests.HTTPTests.setUp
    tearDown = relay_tests.HTTPTests.tearDown
    request = relay_tests.HTTPTests.request
    def test_capture_handshake_and_default_restore(self):
        code, value = self.request('/source-session', self.source, {'presentation_capture': True})
        self.assertEqual(code, 200)
        self.assertTrue(value['presentation_capture'])
        self.assertTrue(self.server.state.presentation_capture)
        code, _ = self.request('/source-session', self.source, {'presentation_capture': 1})
        self.assertEqual(code, 400)
        code, value = self.request('/source-session', self.source, {})
        self.assertEqual(code, 200)
        self.assertFalse(value['presentation_capture'])

    def test_missing_marker_cannot_escape_as_valid_preview(self):
        self.request('/source-session', self.source, {'presentation_capture': True})
        self.request('/frame', self.source, self.payload)
        settled(self.server.state)
        code, preview = self.request('/source-preview', self.source)
        self.assertEqual(code, 200)
        self.assertFalse(preview['display_valid'])
        self.assertFalse(preview['fresh'])
        self.assertIsNone(preview['candidate_box'])
        self.assertIsNone(preview['image'])
        self.assertEqual(self.server.state.status()['source_preview_observations']['last_reason'], 'capture_mask_missing')


if __name__ == '__main__': unittest.main()
