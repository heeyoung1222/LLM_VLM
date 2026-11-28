"""Synthetic development reload checks, never phone or image-file tests."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import threading
import unittest

from guidance_reload import GuidanceReloader
from iphone_relay_state import RelayState
from test_iphone_relay import settled

SOURCE = '''
seen = None
def analyze_ios(goal, previous, image):
    global seen
    seen = previous
    return {'mode': 'wait', 'text': 'new-rule', 'step': previous}
def get_diagnostics():
    return {'seen_previous': seen}
'''
META = {'session': '11111111-1111-1111-1111-111111111111', 'sample_seq': 1, 'image_seq': 1}


class GuidanceReloadTests(unittest.TestCase):
    def state(self):
        now = [100.]
        state = RelayState(lambda *a: {'mode': 'wait', 'text': 'old-rule',
                                       'step': 'confirm:profile_save'}, clock=lambda: now[0])
        state.movement_enabled = False
        state.submit(100000, '프사', b'memory-only-image', frame_ref='a'*64,
                     captured_at=100000, capture_state=META)
        settled(state)
        return state, now

    def test_success_preserves_history_image_capture_and_source_state(self):
        state, now = self.state()
        original = (id(state), state.previous, state.latest_image, state.frame_id,
                    dict(state.capture_state), state.capture_stamp, state.last_seen, state.goal)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'adapter.py'
            path.write_text(SOURCE, encoding='utf8')
            loader = GuidanceReloader(path, state)
            with redirect_stdout(io.StringIO()):
                self.assertTrue(loader.poll())
            settled(state)
            current = (id(state), state.previous, state.latest_image, state.frame_id,
                       dict(state.capture_state), state.capture_stamp, state.last_seen, state.goal)
            self.assertEqual(current, original)
            self.assertEqual(state.adapter_diagnostics()['seen_previous'], 'confirm:profile_save')
            self.assertEqual(state.preview()['caption'], 'new-rule')
            self.assertFalse(loader.poll())
            self.assertEqual(loader.loads, 1)

    def test_bad_source_keeps_previous_functions_history_and_epoch(self):
        state, now = self.state()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'adapter.py'
            path.write_text(SOURCE, encoding='utf8')
            loader = GuidanceReloader(path, state)
            with redirect_stdout(io.StringIO()):
                loader.poll()
            settled(state)
            before = (state.analyzer, state.adapter_diagnostics, state.previous,
                      state.session_generation, state.latest_image)
            for bad in ('def invalid(', 'def analyze_ios(one): pass\ndef get_diagnostics(): return {}'):
                path.write_text(bad, encoding='utf8')
                with redirect_stdout(io.StringIO()):
                    self.assertFalse(loader.poll(force=True))
                self.assertEqual((state.analyzer, state.adapter_diagnostics, state.previous,
                                  state.session_generation, state.latest_image), before)
            self.assertEqual(loader.rejections, 2)

    def test_old_inflight_result_cannot_commit_after_reload(self):
        started, release = threading.Event(), threading.Event()
        def old(*args):
            started.set(); release.wait(2)
            return {'mode': 'point', 'box': [10, 10, 100, 100],
                    'text': 'old-result', 'step': 'wait:profile_camera'}
        state = RelayState(old, clock=lambda: 100.)
        state.previous = 'confirm:profile_save'
        state.submit(100000, '프사', b'memory-only-image', frame_ref='a'*64,
                     captured_at=100000, capture_state=META)
        try:
            self.assertTrue(started.wait(1))
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder)/'adapter.py'; path.write_text(SOURCE, encoding='utf8')
                with redirect_stdout(io.StringIO()):
                    GuidanceReloader(path, state).poll()
                self.assertIsNone(state.preview()['candidate_box'])
                release.set(); settled(state)
                self.assertEqual(state.previous, 'confirm:profile_save')
                self.assertEqual(state.preview()['caption'], 'new-rule')
                self.assertIsNone(state.preview()['candidate_box'])
                self.assertGreaterEqual(state.discarded_analyses, 1)
        finally:
            release.set()

    def test_paused_or_stale_source_is_not_reanalyzed(self):
        for boundary in ('paused', 'transport_stale', 'capture_stale'):
            with self.subTest(boundary=boundary):
                state, now = self.state()
                if boundary == 'paused':
                    state.suspend_source(META['session'])
                elif boundary == 'transport_stale':
                    now[0] += 4
                else:
                    now[0] += 9
                    state.heartbeat(109000, 'a'*64, 100000, '0.8')
                history = state.previous
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder)/'adapter.py'; path.write_text(SOURCE, encoding='utf8')
                    with redirect_stdout(io.StringIO()):
                        GuidanceReloader(path, state).poll()
                    self.assertIsNone(state.pending)
                    self.assertFalse(state.running)
                    self.assertEqual(state.previous, history)
                    self.assertIsNone(state.adapter_diagnostics()['seen_previous'])


if __name__ == '__main__': unittest.main()
