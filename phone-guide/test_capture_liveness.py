"""Source lifecycle and static-image contracts; not real-iPhone verification."""
import threading
import unittest
from iphone_relay import capture_metadata
from iphone_relay_state import RelayState
from test_iphone_relay import settled

SESSION = '11111111-1111-1111-1111-111111111111'


def metadata(sample=1, image=1, session=SESSION):
    return {'session': session, 'sample_seq': sample, 'image_seq': image}


class CaptureLivenessTests(unittest.TestCase):
    def make_state(self):
        now = [100.]
        state = RelayState(lambda *a: {'mode': 'point', 'box': [500, 70, 790, 115],
                                       'text': '프로필 편집'}, clock=lambda: now[0])
        state.movement_enabled = False
        state.submit(100000, '프사', b'image', frame_ref='a'*64, captured_at=100000,
                     client_version='0.5', capture_state=metadata())
        settled(state)
        return state, now

    def test_static_60_seconds_keeps_visual_guide_without_new_capture_or_ble(self):
        state, now = self.make_state()
        for second in range(1, 61):
            now[0] = 100. + second
            state.heartbeat(100000 + second*1000, 'a'*64, 100000, '0.5', metadata())
            self.assertNotEqual(state.current()['action'], 'move')
            preview = state.preview()
            self.assertTrue(preview['display_valid'])
            self.assertIsNotNone(preview['candidate_box'])
        self.assertFalse(preview['fresh'])
        self.assertEqual(preview['capture_age_ms'], 60000)
        self.assertEqual(preview['source_state'], 'unchanged')
        self.assertEqual(state.image_uploads, 1)
        now[0] += 3
        self.assertFalse(state.preview()['display_valid'])
        self.assertIsNone(state.preview()['candidate_box'])

    def test_new_sample_waiting_for_encode_invalidates_previous_target(self):
        state, now = self.make_state()
        now[0] += 1
        state.heartbeat(101000, 'a'*64, 100000, '0.5', metadata(2, 1))
        preview = state.preview()
        self.assertTrue(preview['display_valid'])
        self.assertTrue(preview['fresh'])
        self.assertTrue(preview['pending_pixels'])
        self.assertFalse(preview['guidance_valid'])
        self.assertEqual(preview['image'], b'image')
        self.assertIsNone(preview['candidate_box'])
        self.assertNotIn('프로필 편집', preview['caption'])
        self.assertEqual(state.current()['action'], 'clear')
        with self.assertRaises(ValueError):
            state.heartbeat(102000, 'a'*64, 101000, '0.5', metadata(2, 2))
        state.submit(103000, '프사', b'image', frame_ref='a'*64, captured_at=101000,
                     client_version='0.5', capture_state=metadata(2, 2))
        settled(state)
        self.assertTrue(state.preview()['display_valid'])
        self.assertIsNotNone(state.preview()['candidate_box'])

    def test_first_recent_image_is_visible_before_analysis_finishes(self):
        now = [100.]
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set(); release.wait(2)
            return {'mode': 'point', 'box': [500, 70, 790, 115], 'text': '프로필 편집'}
        state = RelayState(analyze, clock=lambda: now[0])
        state.submit(100000, '프사', b'first-image', frame_ref='a'*64,
                     captured_at=100000, client_version='0.8', capture_state=metadata(2, 1))
        try:
            self.assertTrue(started.wait(1))
            preview = state.preview()
            self.assertTrue(preview['display_valid'])
            self.assertEqual(preview['image'], b'first-image')
            self.assertIsNone(preview['candidate_box'])
            self.assertNotIn('프로필 편집', preview['caption'])
        finally:
            release.set(); settled(state)
        # Late analysis of pixels known to have a newer pending sample cannot
        # restore an actionable instruction, even though the JPEG stays visible.
        self.assertIsNone(state.preview()['candidate_box'])
        self.assertNotIn('프로필 편집', state.preview()['caption'])

    def test_pending_recent_image_still_expires_on_source_disconnect(self):
        state, now = self.make_state()
        now[0] += 1
        state.heartbeat(101000, 'a'*64, 100000, '0.8', metadata(2, 1))
        self.assertTrue(state.preview()['display_valid'])
        now[0] += 3
        preview = state.preview()
        self.assertLess(preview['capture_age_ms'], 8000)
        self.assertFalse(preview['display_valid'])
        self.assertIsNone(preview['candidate_box'])
        self.assertIsNone(preview['caption'])

    def test_pending_heartbeats_do_not_extend_capture_age_or_static_lease(self):
        state, now = self.make_state()
        capture_stamp, last_seen = state.capture_stamp, state.last_seen
        for second in range(1, 9):
            now[0] = 100. + second
            state.heartbeat(100000 + second*1000, 'a'*64, 100000, '0.8', metadata(second+1, 1))
            preview = state.preview()
            self.assertEqual(preview['display_valid'], second < 8)
            self.assertIsNone(preview['candidate_box'])
        self.assertEqual(state.capture_stamp, capture_stamp)
        self.assertEqual(state.last_seen, last_seen)
        self.assertEqual(preview['capture_age_ms'], 8000)
        self.assertEqual(preview['source_state'], 'stale')
        self.assertIsNone(preview['caption'])

    def test_legacy_clients_keep_capture_ttl_without_new_transport_lease(self):
        for version in ('0.3', '0.4'):
            with self.subTest(version=version):
                now = [100.]
                state = RelayState(lambda *a: {'mode': 'wait', 'text': '대기'}, clock=lambda: now[0])
                state.submit(100000, '프사', b'legacy', frame_ref='a'*64,
                             captured_at=100000, client_version=version)
                settled(state)
                now[0] += 4
                self.assertTrue(state.preview()['display_valid'])
                now[0] += 4
                self.assertFalse(state.preview()['display_valid'])

    def test_pause_rejects_late_inflight_packet_and_new_session_can_resume(self):
        state, now = self.make_state()
        self.assertFalse(state.suspend_source('22222222-2222-2222-2222-222222222222'))
        self.assertTrue(state.suspend_source(SESSION))
        self.assertIsNone(state.preview()['image'])
        self.assertFalse(state.preview()['display_valid'])
        with self.assertRaises(ValueError):
            state.submit(101000, '프사', b'image', frame_ref='a'*64, captured_at=101000,
                         capture_state=metadata())
        state.submit(102000, '프사', b'new', frame_ref='b'*64, captured_at=102000,
                     capture_state=metadata(session='22222222-2222-2222-2222-222222222222'))
        settled(state)
        self.assertTrue(state.preview()['display_valid'])
        self.assertFalse(state.suspend_source(SESSION))
        state.stop()
        self.assertFalse(state.preview()['display_valid'])

    def test_old_heartbeat_cannot_create_static_lease(self):
        state, now = self.make_state()
        now[0] += 10
        state.heartbeat(110000, 'a'*64, 100000, '0.3')
        self.assertFalse(state.preview()['display_valid'])

    def test_invalid_or_invented_capture_metadata_rejected(self):
        self.assertIsNone(capture_metadata({}))
        self.assertEqual(capture_metadata({'capture_state': metadata()}), metadata())
        for value in ({}, metadata(1, 2), metadata(True, 1), metadata(0, 0),
                      metadata(session='no'), dict(metadata(), extra=True)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                capture_metadata({'capture_state': value})

    def test_slow_analysis_still_has_eight_second_budget(self):
        now = [100.]
        started, release = threading.Event(), threading.Event()
        def analyze(*a):
            started.set(); release.wait(2)
            return {'mode': 'point', 'box': [500, 70, 790, 115]}
        state = RelayState(analyze, clock=lambda: now[0])
        state.submit(100000, '프사', b'image', frame_ref='a'*64, captured_at=100000,
                     capture_state=metadata())
        self.assertTrue(started.wait(1))
        now[0] += 9
        state.heartbeat(109000, 'a'*64, 100000, '0.5', metadata())
        release.set(); settled(state)
        self.assertIsNone(state.preview()['candidate_box'])


if __name__ == '__main__':
    unittest.main()
