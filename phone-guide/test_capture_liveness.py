"""Source lifecycle and static-image contracts; not real-iPhone verification."""
import threading
import unittest
import test_iphone_relay as relay_test_support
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
        state.heartbeat(102000, 'a'*64, 101000, '0.5', metadata(2, 2))
        settled(state)
        self.assertTrue(state.preview()['display_valid'])
        self.assertIsNotNone(state.preview()['candidate_box'])
        self.assertEqual(state.image_uploads, 1)
        self.assertEqual(state.status()['cached_heartbeat_analyses'], 1)

    def test_known_cached_heartbeat_recovers_after_expiry_without_another_image(self):
        state, now = self.make_state()
        now[0] = 109.
        self.assertEqual(state.current()['action'], 'clear')
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set(); release.wait(2)
            return {'mode': 'point', 'box': [500, 70, 790, 115], 'text': '새 안내'}
        state.analyzer = analyze
        state.heartbeat(109000, 'a'*64, 109000, '0.8', metadata(2, 2))
        try:
            self.assertTrue(started.wait(1))
            preview = state.preview()
            self.assertEqual(preview['capture_age_ms'], 0)
            self.assertIsNone(preview['candidate_box'])
            self.assertIsNone(preview['caption'])
            self.assertEqual(state.current()['action'], 'clear')
        finally:
            release.set(); settled(state)
        self.assertIsNotNone(state.preview()['candidate_box'])
        self.assertEqual(state.preview()['caption'], '새 안내')
        self.assertEqual(state.image_uploads, 1)
        self.assertEqual(state.status()['cached_heartbeat_analyses'], 1)

    def test_repeated_old_timestamp_does_not_requeue_unclear_analysis(self):
        now = [100.]
        calls = []
        def analyze(*args):
            calls.append(args)
            return {'mode': 'unclear'}
        state = RelayState(analyze, clock=lambda: now[0])
        state.submit(100000, '프사', b'image', frame_ref='a'*64, captured_at=100000,
                     capture_state=metadata())
        settled(state)
        now[0] = 101.
        state.heartbeat(101000, 'a'*64, 101000, '0.8', metadata(2, 2))
        settled(state)
        timestamp, last_seen = state.capture_stamp, state.last_seen
        for index in range(1, 5):
            now[0] = 101. + index/10
            state.heartbeat(101000+index*100, 'a'*64, 101000, '0.8', metadata(2, 2))
        self.assertEqual(len(calls), 2)
        self.assertEqual(state.status()['cached_heartbeat_analyses'], 1)
        self.assertEqual((state.capture_stamp, state.last_seen), (timestamp, last_seen))
        self.assertIsNone(state.preview()['candidate_box'])

    def test_pending_completion_can_reanalyze_without_advancing_capture_timestamp(self):
        state, now = self.make_state()
        now[0] = 101.
        state.heartbeat(101000, 'a'*64, 100000, '0.8', metadata(2, 1))
        before = (state.capture_stamp, state.last_seen)
        self.assertIsNone(state.preview()['candidate_box'])
        state.heartbeat(102000, 'a'*64, 100000, '0.8', metadata(2, 2))
        settled(state)
        self.assertEqual((state.capture_stamp, state.last_seen), before)
        self.assertIsNotNone(state.preview()['candidate_box'])
        self.assertEqual(state.status()['cached_heartbeat_analyses'], 1)
        self.assertEqual(state.image_uploads, 1)

    def test_queued_cached_result_cannot_survive_pause_stop_or_goal_change(self):
        for boundary in ('pause', 'stop', 'goal'):
            with self.subTest(boundary=boundary):
                state, now = self.make_state()
                now[0] = 109.
                state.current()
                started, release = threading.Event(), threading.Event()
                def analyze(*args):
                    started.set(); release.wait(2)
                    return {'mode': 'point', 'box': [500, 70, 790, 115], 'text': '이전 결과'}
                state.analyzer = analyze
                state.heartbeat(109000, 'a'*64, 109000, '0.8', metadata(2, 2))
                try:
                    self.assertTrue(started.wait(1))
                    if boundary == 'pause':
                        self.assertTrue(state.suspend_source(SESSION))
                    elif boundary == 'stop':
                        state.stop()
                    else:
                        state.set_goal('프사', allow_movement=False)
                finally:
                    release.set(); settled(state)
                self.assertIsNone(state.preview()['candidate_box'])
                self.assertIsNone(state.preview()['caption'])
                self.assertIsNone(state.preview()['image'])
                with self.assertRaises(ValueError):
                    state.heartbeat(110000, 'a'*64, 110000, '0.8', metadata(3, 3))

    def test_cached_recovery_still_rejects_unknown_reference_session_and_regressing_sequence(self):
        state, now = self.make_state()
        now[0] = 101.
        state.heartbeat(101000, 'a'*64, 101000, '0.8', metadata(3, 3))
        before = (state.frame_id, state.capture_stamp, state.last_seen, state.heartbeats)
        invalid = (
            (102000, 'b'*64, metadata(4, 4)),
            (101000, 'a'*64, metadata(4, 4)),
            (102000, 'a'*64, metadata(4, 4, '22222222-2222-2222-2222-222222222222')),
            (102000, 'a'*64, metadata(2, 2)),
        )
        for frame_id, reference, capture_state in invalid:
            with self.subTest(frame_id=frame_id, reference=reference), self.assertRaises(ValueError):
                state.heartbeat(frame_id, reference, 102000, '0.8', capture_state)
        self.assertEqual((state.frame_id, state.capture_stamp, state.last_seen, state.heartbeats), before)
        self.assertEqual(state.status()['cached_heartbeat_analyses'], 0)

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

    def test_preview_observation_reasons_follow_the_same_response_snapshot(self):
        state, now = self.make_state()
        self.assertEqual(state.preview()['reason'], 'ready_target')
        now[0] += 1
        state.heartbeat(101000, 'a'*64, 100000, '0.8', metadata(2, 1))
        pending = state.preview(record_source=True)
        self.assertEqual(pending['reason'], 'pending')
        self.assertTrue(pending['display_valid'])
        self.assertIsNone(pending['candidate_box'])
        transition = state.status()['source_preview_observations']['transitions'][-1]
        self.assertEqual(transition['frame_id'], pending['frame_id'])
        self.assertEqual(transition['capture_age_ms'], pending['capture_age_ms'])
        now[0] += 3
        self.assertEqual(state.preview()['reason'], 'transport_timeout')
        now[0] = 108.
        state.heartbeat(108000, 'a'*64, 100000, '0.8', metadata(3, 1))
        self.assertEqual(state.preview()['reason'], 'capture_timeout')
        self.assertTrue(state.suspend_source(SESSION))
        self.assertEqual(state.preview()['reason'], 'paused')
        state.stop()
        self.assertEqual(state.preview()['reason'], 'stopped')
        state.set_goal('프사', allow_movement=False)
        self.assertEqual(state.preview()['reason'], 'awaiting_image')
        state.analyzer = lambda *a: {'mode': 'unclear', 'text': 'PRIVATE_INSTRUCTION'}
        state.submit(109000, '프사', b'PRIVATE_IMAGE', frame_ref='b'*64,
                     captured_at=109000, capture_state=metadata())
        settled(state)
        self.assertEqual(state.preview()['reason'], 'ready_no_target')

    def test_source_observation_ring_is_bounded_and_counts_requests_not_transitions(self):
        state, now = self.make_state()
        before = state.preview()
        self.assertEqual(state.status()['source_preview_observations']['request_count'], 0)
        self.assertEqual(state.preview(record_source=True), before)
        for index in range(40):
            now[0] = 100. + (index+1)/100
            sequence = index+2
            state.heartbeat(100000+(index+1)*10, 'a'*64, 100000, '0.8',
                            metadata(sequence, sequence-1 if index % 2 == 0 else sequence))
            state.preview(record_source=True)
        observation = state.status()['source_preview_observations']
        self.assertEqual(observation['request_count'], 41)
        self.assertEqual(sum(observation['counts'].values()), 41)
        self.assertEqual(len(observation['transitions']), 32)
        for _ in range(3):
            state.preview(record_source=True)
        repeated = state.status()['source_preview_observations']
        self.assertEqual(repeated['request_count'], 44)
        self.assertEqual(repeated['transitions'], observation['transitions'])
        allowed = {'request_seq', 'reason', 'frame_id', 'capture_age_ms',
                   'transport_age_ms', 'observed_at'}
        self.assertTrue(all(set(item) == allowed for item in repeated['transitions']))

    def test_goal_and_stop_reset_source_observations_without_changing_display(self):
        state, now = self.make_state()
        original = state.preview()
        state.preview(record_source=True)
        state.record_heartbeat_rejection('image required')
        self.assertEqual(state.preview(), original)
        old_generation = state.status()['source_preview_observations']['session_generation']
        state.stop()
        stopped = state.status()
        self.assertEqual(stopped['source_preview_observations']['request_count'], 0)
        self.assertFalse(stopped['source_preview_observations']['transitions'])
        self.assertGreater(stopped['source_preview_observations']['session_generation'], old_generation)
        self.assertFalse(any(stopped['source_heartbeat_rejections'].values()))
        state.preview(record_source=True)
        self.assertEqual(state.status()['source_preview_observations']['counts']['stopped'], 1)
        state.set_goal('프사', allow_movement=False)
        self.assertEqual(state.status()['source_preview_observations']['request_count'], 0)

    def test_authenticated_source_handler_only_records_filtered_preview_and_heartbeat_errors(self):
        fixture = relay_test_support.HTTPTests(methodName='runTest')
        fixture.setUp()
        try:
            state = fixture.server.state
            self.assertEqual(fixture.request('/source-preview')[0], 401)
            self.assertEqual(fixture.request('/source-preview', fixture.bridge)[0], 401)
            fixture.request('/preview', fixture.bridge)
            fixture.request('/status', fixture.bridge)
            self.assertEqual(state.status()['source_preview_observations']['request_count'], 0)
            code, preview = fixture.request('/source-preview', fixture.source)
            self.assertEqual(code, 200)
            self.assertEqual(set(preview), {'frame_id', 'fresh', 'display_valid', 'source_state',
                                            'image', 'candidate_box', 'caption', 'capture_age_ms'})
            self.assertEqual(state.status()['source_preview_observations']['request_count'], 1)
            self.assertNotIn('source_preview_observations', fixture.request('/preview', fixture.bridge)[1])
            heartbeat = {'frame_id': 1, 'frame_ref': 'a'*64, 'captured_at': 1, 'client_version': '0.8'}
            self.assertEqual(fixture.request('/heartbeat', fixture.bridge, heartbeat)[0], 401)
            self.assertEqual(fixture.request('/heartbeat', fixture.source, heartbeat)[0], 409)
            self.assertEqual(state.status()['source_heartbeat_rejections']['image_required'], 1)
            state.frame_id = 1
            self.assertEqual(fixture.request('/heartbeat', fixture.source, heartbeat)[0], 409)
            self.assertEqual(state.status()['source_heartbeat_rejections']['stale_frame'], 1)
            state.stop()
            self.assertEqual(fixture.request('/heartbeat', fixture.source, heartbeat)[0], 409)
            self.assertEqual(state.status()['source_heartbeat_rejections']['session_stopped'], 1)
            self.assertEqual(fixture.request('/status', fixture.source)[0], 401)
        finally:
            fixture.tearDown()


if __name__ == '__main__':
    unittest.main()
