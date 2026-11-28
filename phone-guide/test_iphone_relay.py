"""Loopback/mocked analysis tests; never claims physical iPhone validation."""
import base64
import io
import json
import threading
import time
import unittest
import urllib.error
import urllib.request

from PIL import Image
from iphone_relay import RelayServer
from iphone_relay_state import RelayState


def settled(state):
    deadline = time.monotonic() + 2
    while state.running and time.monotonic() < deadline:
        time.sleep(.005)
    if state.running:
        raise AssertionError('analysis did not finish')
    return state.current()


class StateTests(unittest.TestCase):
    def test_queued_editor_uses_observed_history_from_stale_ocr(self):
        from unittest.mock import patch
        import ios_guidance as ios
        from test_ios_guidance import EDIT_PAGE_LABELS, PHOTO_MENU_LABELS, PHOTO_PICKER_LABELS
        images = []
        for color in ('red', 'blue'):
            output = io.BytesIO(); Image.new('RGB', (64, 96), color).save(output, 'JPEG')
            images.append(base64.b64encode(output.getvalue()).decode())
        for labels, previous, observed in (
                (PHOTO_MENU_LABELS, 'wait:profile_camera', 'point:profile_album'),
                (PHOTO_PICKER_LABELS, 'point:profile_album', 'wait:photo')):
            with self.subTest(observed=observed):
                with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw') as model:
                    first_result = ios.analyze_ios('프사', previous, images[0])
                    model.assert_not_called()
                self.assertEqual(first_result['observed_step'], observed)
                started, release, editor_started, editor_release = (threading.Event() for _ in range(4))
                editor_previous = []
                def analyze(goal, history, image):
                    if image == images[0]:
                        started.set(); release.wait(2); return first_result
                    editor_previous.append(history); editor_started.set(); editor_release.wait(2)
                    with patch.object(ios, 'recognize', return_value=EDIT_PAGE_LABELS), patch.object(ios, 'infer_raw') as model:
                        result = ios.analyze_ios(goal, history, image)
                        model.assert_not_called()
                        return result
                now = [100.]
                state = RelayState(analyze, clock=lambda: now[0])
                state.movement_enabled = False; state.previous = previous
                metadata = {'session': '11111111-1111-1111-1111-111111111111', 'sample_seq': 1, 'image_seq': 1}
                try:
                    state.submit(100000, '프사', images[0], captured_at=100000, capture_state=metadata)
                    self.assertTrue(started.wait(1))
                    now[0] = 101.
                    state.submit(101000, '프사', images[1], captured_at=101000,
                                 capture_state=dict(metadata, sample_seq=2, image_seq=2))
                    release.set(); self.assertTrue(editor_started.wait(1))
                    self.assertEqual(editor_previous, [observed])
                    self.assertEqual(state.previous, observed)
                    self.assertIsNone(state.preview()['candidate_box'])
                    self.assertIsNone(state.preview()['caption'])
                    self.assertEqual(state.discarded_analyses, 1)
                finally:
                    release.set(); editor_release.set(); settled(state)
                self.assertEqual(state.previous, 'confirm:profile_save')
                self.assertEqual(state.preview()['candidate_box'], EDIT_PAGE_LABELS[1][1])
                self.assertIn('원하는 사진이면', state.preview()['caption'])

    def test_stale_observed_history_cannot_cross_safety_boundaries(self):
        for boundary in ('unmarked', 'ttl', 'photo', 'preview', 'save', 'pause', 'pause_resume', 'goal', 'stop', 'legacy'):
            with self.subTest(boundary=boundary):
                started, release, editor_started, editor_release = (threading.Event() for _ in range(4))
                history = []
                result = {'mode': 'point', 'step': 'point:profile_album',
                          'observed_step': 'point:profile_album', 'box': [150, 655, 850, 690], 'text': 'stale menu'}
                if boundary == 'unmarked': result.pop('observed_step')
                def analyze(goal, previous, image):
                    if image == b'menu':
                        started.set(); release.wait(2); return result
                    history.append(previous); editor_started.set(); editor_release.wait(2)
                    return {'mode': 'wait', 'step': previous, 'text': 'current editor'}
                now = [100.]
                state = RelayState(analyze, clock=lambda: now[0])
                previous = {'photo': 'wait:photo', 'preview': 'confirm:profile_photo_preview',
                            'save': 'confirm:profile_save'}.get(boundary, 'wait:profile_camera')
                state.previous = previous
                metadata = None if boundary == 'legacy' else {
                    'session': '11111111-1111-1111-1111-111111111111', 'sample_seq': 1, 'image_seq': 1}
                try:
                    state.submit(100000, '프사', b'menu', captured_at=100000, capture_state=metadata)
                    self.assertTrue(started.wait(1))
                    now[0] = 109. if boundary == 'ttl' else 101.
                    state.submit(101000, '프사', b'editor', captured_at=101000, capture_state=metadata)
                    if boundary in ('pause', 'pause_resume'):
                        self.assertTrue(state.suspend_source(metadata['session']))
                        if boundary == 'pause_resume':
                            state.submit(102000, '프사', b'resumed editor', captured_at=102000,
                                         capture_state=dict(metadata, session='22222222-2222-2222-2222-222222222222'))
                    elif boundary == 'goal': state.set_goal('프사', allow_movement=False)
                    elif boundary == 'stop': state.stop()
                    release.set()
                    if boundary not in ('pause', 'goal', 'stop'):
                        self.assertTrue(editor_started.wait(1))
                        self.assertEqual(history, [previous])
                    else:
                        settled(state)
                        self.assertFalse(history)
                    self.assertEqual(state.previous, '' if boundary in ('goal', 'stop') else previous)
                    self.assertIsNone(state.preview()['candidate_box'])
                finally:
                    release.set(); editor_release.set(); settled(state)

    def test_modes_and_no_click(self):
        cases = [({'mode': 'point', 'box': [100, 200, 300, 400]}, 'move', [200, 300]),
                 ({'mode': 'wait', 'box': [0, 0, 100, 100]}, 'wait', None),
                 ({'mode': 'unclear'}, 'clear', None),
                 ({'mode': 'done'}, 'clear', None),
                 ({'mode': 'click', 'box': [0, 0, 100, 100]}, 'clear', None),
                 ({'mode': 'point', 'box': [True, 0, 100, 100]}, 'clear', None),
                 ({'mode': 'point', 'box': [900, 0, 100, 100]}, 'clear', None)]
        for result, action, target in cases:
            with self.subTest(result=result):
                state = RelayState(lambda *args: dict(result, text='test'))
                state.submit(1, '프사', b'image')
                command = settled(state)
                self.assertEqual((command['action'], command['target']), (action, target))
                self.assertEqual(set(command), {'v', 'command_id', 'frame_id', 'expires_at', 'action', 'target', 'text'})

    def test_expiry_and_ack(self):
        now = [100.]
        state = RelayState(lambda *a: {'mode': 'point', 'box': [0, 0, 100, 100]}, clock=lambda: now[0], ttl=8)
        state.submit(1, '프사', b'image')
        command = settled(state)
        self.assertTrue(state.ack(command['command_id']))
        now[0] = 109
        self.assertFalse(state.ack(command['command_id']))
        expired = state.current()
        self.assertEqual((expired['action'], expired['target']), ('clear', None))
        self.assertNotEqual(expired['command_id'], command['command_id'])

    def test_late_model_cannot_move_on_new_frame(self):
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set()
            release.wait(2)
            if args[2] == b'new':
                return {'mode': 'wait', 'text': '새 화면 선택 대기'}
            return {'mode': 'point', 'box': [0, 0, 100, 100]}
        state = RelayState(analyze)
        state.submit(1, '프사', b'old')
        self.assertTrue(started.wait(1))
        self.assertFalse(state.submit(2, '프사', b'new'))
        release.set()
        command = settled(state)
        self.assertEqual((command['frame_id'], command['action']), (2, 'wait'))
        with self.assertRaises(ValueError):
            state.submit(2, '프사', b'new')

    def test_provider_failure_clears(self):
        def fail(*args):
            raise RuntimeError('offline')
        state = RelayState(fail)
        state.submit(1, '프사', b'image')
        self.assertEqual(settled(state)['action'], 'clear')

    def test_identical_frames_allow_delayed_analysis_to_arrive(self):
        started, release = threading.Event(), threading.Event()
        calls = []
        def analyze(*args):
            calls.append(args)
            started.set()
            release.wait(2)
            return {'mode': 'point', 'box': [100, 200, 300, 400]}
        state = RelayState(analyze)
        state.submit(1, '프사', 'same-jpeg-base64')
        self.assertTrue(started.wait(1))
        for frame_id in range(2, 6):
            state.submit(frame_id, '프사', 'same-jpeg-base64')
        release.set()
        command = settled(state)
        self.assertEqual((command['frame_id'], command['action'], command['target']), (5, 'move', [200, 300]))
        self.assertEqual(len(calls), 1)

    def test_same_pixels_changed_goal_cannot_reuse_old_result(self):
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set()
            release.wait(2)
            if args[0] == '배경화면':
                return {'mode': 'wait', 'text': '새 목표 선택 대기'}
            return {'mode': 'point', 'box': [0, 0, 100, 100]}
        state = RelayState(analyze)
        state.submit(1, '프사', 'same-jpeg')
        self.assertTrue(started.wait(1))
        state.submit(2, '배경화면', 'same-jpeg')
        release.set()
        self.assertEqual(settled(state)['action'], 'wait')

    def test_identical_stream_does_not_extend_analysis_ttl(self):
        started, release = threading.Event(), threading.Event()
        now = [100.]
        def analyze(*args):
            started.set()
            release.wait(2)
            return {'mode': 'point', 'box': [0, 0, 100, 100]}
        state = RelayState(analyze, clock=lambda: now[0], ttl=8)
        state.submit(1, '프사', 'same-jpeg')
        self.assertTrue(started.wait(1))
        now[0] = 107
        state.submit(2, '프사', 'same-jpeg')
        now[0] = 108
        release.set()
        command = settled(state)
        self.assertEqual((command['action'], command['target']), ('clear', None))


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.source, self.bridge = 's' * 32, 'b' * 32
        self.server = RelayServer(('127.0.0.1', 0), self.source, self.bridge,
                                  analyzer=lambda *a: {'mode': 'wait', 'text': '사진을 고르세요.'})
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = 'http://127.0.0.1:' + str(self.server.server_port)
        image = io.BytesIO()
        Image.new('RGB', (120, 240), 'white').save(image, 'JPEG')
        self.payload = {'frame_id': 1, 'goal': '프사', 'image': base64.b64encode(image.getvalue()).decode()}

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)

    def request(self, path, token=None, data=None):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        request = urllib.request.Request(self.base + path, headers=headers,
                                         data=None if data is None else json.dumps(data).encode())
        try:
            response = urllib.request.urlopen(request, timeout=3)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.code, json.load(response)

    def test_source_session_starts_visual_guidance_without_ble_movement(self):
        self.assertEqual(self.request('/source-session', self.bridge, {})[0], 401)
        self.assertEqual(self.request('/source-session', self.source, {})[0], 200)
        self.assertFalse(self.request('/status', self.bridge)[1]['movement_enabled'])
        self.assertTrue(self.request('/status', self.bridge)[1]['active'])

    def test_display_diagnostics_are_source_only_and_never_issue_movement(self):
        report = {'pip_active': True, 'ready': True, 'layer_status': 1,
                  'obscured': False, 'frames': 20, 'guides': 5}
        self.assertEqual(self.request('/source-view-status', self.bridge, report)[0], 401)
        for invalid in (dict(report, token='secret'), dict(report, frames=True), dict(report, layer_status=3)):
            self.assertEqual(self.request('/source-view-status', self.source, invalid)[0], 400)
        self.assertEqual(self.request('/source-view-status', self.source, report)[0], 200)
        status = self.request('/status', self.bridge)[1]
        self.assertEqual(status['source_view'], report)
        self.assertFalse(status['movement_enabled'])

    def test_capture_lifecycle_role_and_metadata_validation(self):
        import hashlib
        session = '11111111-1111-1111-1111-111111111111'
        self.assertEqual(self.request('/source-paused', self.bridge, {'session': session})[0], 401)
        self.assertEqual(self.request('/source-paused', self.source, {'session': 'invalid'})[0], 400)
        state = {'session': session, 'sample_seq': 1, 'image_seq': 1}
        payload = dict(self.payload, frame_ref=hashlib.sha256(base64.b64decode(self.payload['image'])).hexdigest(),
                       captured_at=1, client_version='0.5', capture_state=state)
        self.assertEqual(self.request('/frame', self.source, dict(payload, capture_state=dict(state, image_seq=2)))[0], 400)
        self.assertEqual(self.request('/frame', self.source, payload)[0], 202)
        settled(self.server.state)
        self.assertTrue(self.request('/source-preview', self.source)[1]['display_valid'])
        self.assertTrue(self.request('/source-paused', self.source, {'session': session})[1]['accepted'])
        self.assertFalse(self.request('/source-preview', self.source)[1]['display_valid'])
        self.assertEqual(self.request('/frame', self.source, dict(payload, frame_id=2))[0], 409)

    def test_source_preview_is_own_feed_only_and_does_not_enable_movement(self):
        self.server.state.analyzer = lambda *a: {'mode': 'point', 'box': [100, 200, 300, 400], 'text': '프로필 편집'}
        self.assertEqual(self.request('/source-preview')[0], 401)
        self.assertEqual(self.request('/source-preview', self.bridge)[0], 401)
        self.request('/frame', self.source, self.payload)
        settled(self.server.state)
        code, preview = self.request('/source-preview', self.source)
        self.assertEqual(code, 200)
        self.assertEqual(preview['candidate_box'], [100, 200, 300, 400])
        self.assertEqual(preview['caption'], '프로필 편집')
        self.assertNotIn('bridge_diagnostic', preview)
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'wait')
        self.request('/stop', self.source, {})
        self.assertIsNone(self.request('/source-preview', self.source)[1]['image'])

    def test_server_restart_defaults_to_no_automatic_movement(self):
        self.server.state.analyzer = lambda *a: {'mode': 'point', 'box': [100, 200, 300, 400]}
        self.request('/frame', self.source, self.payload)
        self.assertEqual(settled(self.server.state)['action'], 'wait')
        self.assertFalse(self.request('/status', self.bridge)[1]['movement_enabled'])
        self.request('/goal', self.bridge, {'goal': '프사'})
        self.request('/frame', self.source, dict(self.payload, frame_id=2))
        self.assertEqual(settled(self.server.state)['action'], 'move')

    def test_observation_preview_is_authorized_and_never_moves(self):
        self.server.state.analyzer = lambda *a: {'mode': 'point', 'box': [100, 200, 300, 400]}
        self.assertEqual(self.request('/preview')[0], 401)
        self.assertEqual(self.request('/preview', self.source)[0], 401)
        self.assertEqual(self.request('/observe', self.source, {})[0], 401)
        self.assertEqual(self.request('/observe', self.bridge, {})[0], 200)
        self.assertEqual(self.request('/frame', self.source, self.payload)[0], 202)
        command = settled(self.server.state)
        self.assertEqual((command['action'], command['target']), ('wait', None))
        preview = self.request('/preview', self.bridge)[1]
        self.assertEqual(preview['image'], self.payload['image'])
        self.assertEqual(preview['candidate_box'], [100, 200, 300, 400])
        self.assertIsNone(preview['physical_pointer_visible'])
        self.assertFalse(preview['movement_enabled'])
        self.assertEqual(self.request('/command', self.bridge)[1], command)
        self.request('/stop', self.bridge, {})
        self.assertIsNone(self.request('/preview', self.bridge)[1]['image'])

    def test_stale_preview_never_shows_candidate_as_current(self):
        now = [100.0]
        self.server.state.clock = lambda: now[0]
        self.server.state.analyzer = lambda *a: {'mode': 'point', 'box': [100, 200, 300, 400]}
        self.request('/observe', self.bridge, {})
        self.request('/frame', self.source, self.payload)
        settled(self.server.state)
        now[0] = 109.0
        preview = self.request('/preview', self.bridge)[1]
        self.assertFalse(preview['fresh'])
        self.assertIsNone(preview['candidate_box'])
        self.assertEqual(preview['image'], self.payload['image'])

    def test_observation_switch_discards_inflight_movement(self):
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set(); release.wait(2)
            return {'mode': 'point', 'box': [100, 200, 300, 400]}
        self.server.state.analyzer = analyze
        self.request('/frame', self.source, self.payload)
        self.assertTrue(started.wait(1))
        self.request('/observe', self.bridge, {})
        release.set()
        self.assertEqual(settled(self.server.state)['action'], 'clear')
        self.request('/frame', self.source, dict(self.payload, frame_id=2))
        self.assertEqual(settled(self.server.state)['action'], 'wait')
        self.assertFalse(self.request('/status', self.bridge)[1]['movement_enabled'])

    def diagnostic_payload(self):
        return {'version': '0.2', 'session_id': '01234567-89ab-cdef-0123-456789abcdef',
                'sequence': 1, 'connected': True, 'calibrated': True, 'host_count': 1,
                'phase': 'queued', 'command_id': '', 'attempted_reports': 4,
                'queued_reports': 3, 'rejected_reports': 1}

    def test_bridge_diagnostics_roles_order_and_no_motion_side_effect(self):
        data = self.diagnostic_payload()
        before = self.request('/command', self.bridge)[1]
        self.assertEqual(self.request('/bridge-status', self.source, data)[0], 401)
        self.assertEqual(self.request('/bridge-status', self.bridge, data)[0], 200)
        self.assertEqual(self.request('/bridge-status', self.bridge, data)[0], 409)
        status = self.request('/status', self.bridge)[1]
        self.assertEqual(status['bridge_diagnostic'], data)
        self.assertGreaterEqual(status['bridge_diagnostic_age_ms'], 0)
        self.assertEqual(self.request('/command', self.bridge)[1], before)
        updated = dict(data, sequence=2, phase='disconnected', connected=False,
                       calibrated=False, host_count=0)
        self.assertEqual(self.request('/bridge-status', self.bridge, updated)[0], 200)
        self.assertEqual(self.request('/bridge-status', self.bridge, data)[0], 409)
        self.assertEqual(self.request('/status', self.bridge)[1]['bridge_diagnostic'], updated)

    def test_bridge_diagnostics_reject_private_or_invalid_fields(self):
        data = self.diagnostic_payload()
        for bad in [dict(data, token='secret'), dict(data, text='personal screen'),
                    dict(data, phase=[]), dict(data, connected=1), dict(data, host_count=2),
                    dict(data, sequence=True), dict(data, queued_reports=999),
                    dict(data, command_id='https://private.example'),
                    dict(data, session_id='not-a-session')]:
            with self.subTest(fields=list(bad)):
                self.assertEqual(self.request('/bridge-status', self.bridge, bad)[0], 400)
        self.assertIsNone(self.request('/status', self.bridge)[1]['bridge_diagnostic'])

    def test_bridge_diagnostic_age_indicates_missing_live_reports(self):
        now = [100.0]
        self.server.state.clock = lambda: now[0]
        self.assertEqual(self.request('/bridge-status', self.bridge, self.diagnostic_payload())[0], 200)
        now[0] = 112.0
        self.assertEqual(self.request('/status', self.bridge)[1]['bridge_diagnostic_age_ms'], 12000)

    def capture_payload(self):
        import hashlib
        return dict(self.payload, frame_ref=hashlib.sha256(base64.b64decode(self.payload['image'])).hexdigest(),
                    captured_at=int(time.time() * 1000), client_version='0.3')

    def test_phone_clock_skew_does_not_expire_new_capture(self):
        now = [1000.0]
        self.server.state.clock = lambda: now[0]
        # Phone clock is five seconds behind the server. Capture is new at send.
        payload = dict(self.capture_payload(), frame_id=995000, captured_at=995000)
        self.assertEqual(self.request('/frame', self.source, payload)[0], 202)
        settled(self.server.state)
        self.assertEqual(self.request('/status', self.bridge)[1]['source_age_ms'], 0)
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'wait')
        now[0] = 1005.0
        touch = {k: v for k, v in payload.items() if k not in ('image', 'goal')}
        # A genuine newer sample of the same JPEG extends the guide.
        self.assertEqual(self.request('/heartbeat', self.source,
            dict(touch, frame_id=1000000, captured_at=1000000))[0], 200)
        now[0] = 1010.0
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'wait')
        # Transport-only heartbeats still cannot refresh the capture.
        self.assertEqual(self.request('/heartbeat', self.source,
            dict(touch, frame_id=1005000, captured_at=1000000))[0], 200)
        now[0] = 1014.0
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'clear')

    def test_heartbeat_roles_reference_and_image_recovery(self):
        payload = self.capture_payload()
        touch = {k: v for k, v in payload.items() if k not in ('image', 'goal')}
        touch['frame_id'] = 2
        self.assertEqual(self.request('/heartbeat', self.bridge, touch)[0], 401)
        self.assertEqual(self.request('/heartbeat', self.source, touch)[0], 409)
        self.assertEqual(self.request('/frame', self.source, dict(payload, frame_ref='0' * 64))[0], 400)
        self.assertEqual(self.request('/frame', self.source, payload)[0], 202)
        settled(self.server.state)
        self.assertEqual(self.request('/heartbeat', self.source, dict(touch, frame_ref='0' * 64))[0], 409)
        self.assertEqual(self.request('/heartbeat', self.source, touch)[0], 200)
        self.assertEqual(self.request('/heartbeat', self.source, touch)[0], 409)
        status = self.request('/status', self.bridge)[1]
        self.assertEqual((status['capture_version'], status['image_uploads'], status['heartbeats']), ('0.3', 1, 1))
        self.assertEqual(self.request('/goal', self.bridge, {'goal': '프사'})[0], 200)
        self.assertEqual(self.request('/heartbeat', self.source, dict(touch, frame_id=3))[0], 409)

    def test_cached_heartbeat_does_not_make_old_capture_fresh(self):
        now = [100.0]
        self.server.state.clock = lambda: now[0]
        payload = dict(self.capture_payload(), captured_at=100000)
        self.assertEqual(self.request('/frame', self.source, payload)[0], 202)
        settled(self.server.state)
        touch = {k: v for k, v in payload.items() if k not in ('image', 'goal')}
        now[0] = 109.0
        self.assertEqual(self.request('/heartbeat', self.source, dict(touch, frame_id=2))[0], 200)
        status = self.request('/status', self.bridge)[1]
        self.assertEqual((status['source_age_ms'], status['transport_age_ms']), (9000, 0))
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'clear')
        # A genuinely newer capture of the authenticated cached JPEG can restart
        # analysis without a redundant full upload; old timestamps above cannot.
        self.assertEqual(self.request('/heartbeat', self.source,
                         dict(touch, frame_id=3, captured_at=109000))[0], 200)
        settled(self.server.state)
        recovered = self.request('/status', self.bridge)[1]
        self.assertEqual(recovered['cached_heartbeat_analyses'], 1)
        self.assertEqual(recovered['image_uploads'], 1)
        self.assertEqual(recovered['source_age_ms'], 0)

    def test_heartbeat_fresh_capture_extends_and_stop_rejects(self):
        now = [100.0]
        self.server.state.clock = lambda: now[0]
        payload = dict(self.capture_payload(), captured_at=100000)
        self.assertEqual(self.request('/frame', self.source, payload)[0], 202)
        settled(self.server.state)
        touch = {k: v for k, v in payload.items() if k not in ('image', 'goal')}
        now[0] = 107.0
        self.assertEqual(self.request('/heartbeat', self.source,
                         dict(touch, frame_id=2, captured_at=107000))[0], 200)
        now[0] = 109.0
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'wait')
        self.assertEqual(self.request('/stop', self.bridge, {})[0], 200)
        self.assertEqual(self.request('/heartbeat', self.source, dict(touch, frame_id=3))[0], 409)

    def test_role_separation(self):
        for token in (None, self.bridge):
            self.assertEqual(self.request('/frame', token, self.payload)[0], 401)
        self.assertEqual(self.request('/command', self.source)[0], 401)
        self.assertEqual(self.request('/ack', self.source, {'command_id': 'x'})[0], 401)

    def test_flow_stale_invalid_and_no_click_endpoint(self):
        self.assertEqual(self.request('/frame', self.source, self.payload)[0], 202)
        settled(self.server.state)
        status, command = self.request('/command', self.bridge)
        self.assertEqual((status, command['action'], command['target']), (200, 'wait', None))
        self.assertEqual(self.request('/ack', self.bridge, {'command_id': command['command_id']})[0], 200)
        self.assertEqual(self.request('/ack', self.bridge, {'command_id': 'wrong'})[0], 409)
        self.assertEqual(self.request('/frame', self.source, self.payload)[0], 409)
        self.assertEqual(self.request('/frame', self.source, dict(self.payload, frame_id=2, image='bad'))[0], 400)
        self.assertEqual(self.request('/click', self.bridge, {})[0], 404)
        self.assertEqual(self.request('/tap', self.bridge, {})[0], 404)

    def test_goal_status_stop_roles_and_resume(self):
        self.assertEqual(self.request('/health')[0], 200)
        self.assertEqual(self.request('/status', self.source)[0], 401)
        self.assertEqual(self.request('/goal', self.source, {'goal': '프사'})[0], 401)
        self.assertEqual(self.request('/goal', self.bridge, {'goal': '송금'})[0], 400)
        self.assertEqual(self.request('/goal', self.bridge, {'goal': '프사'})[0], 200)
        self.assertTrue(self.request('/status', self.bridge)[1]['active'])
        self.assertEqual(self.request('/stop', None, {})[0], 401)
        self.assertEqual(self.request('/stop', self.source, {})[0], 200)
        self.assertFalse(self.request('/status', self.bridge)[1]['active'])
        self.assertEqual(self.request('/frame', self.source, self.payload)[0], 409)
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'clear')
        self.assertEqual(self.request('/goal', self.bridge, {'goal': '프사'})[0], 200)
        self.assertEqual(self.request('/frame', self.source, dict(self.payload, frame_id=2))[0], 202)
        settled(self.server.state)
        self.assertEqual(self.request('/command', self.bridge)[1]['action'], 'wait')

    def test_stop_discards_inflight_point(self):
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set()
            release.wait(2)
            return {'mode': 'point', 'box': [0, 0, 100, 100]}
        self.server.state.analyzer = analyze
        self.assertEqual(self.request('/frame', self.source, self.payload)[0], 202)
        self.assertTrue(started.wait(1))
        self.assertEqual(self.request('/stop', self.bridge, {})[0], 200)
        release.set()
        self.assertEqual(settled(self.server.state)['action'], 'clear')
        self.assertFalse(self.request('/status', self.bridge)[1]['active'])

    def test_malformed_parallel_requests_cannot_corrupt_state(self):
        from concurrent.futures import ThreadPoolExecutor
        bad = [dict(self.payload, frame_id=None), dict(self.payload, frame_id=True),
               dict(self.payload, frame_id=-1), dict(self.payload, goal=[]),
               dict(self.payload, image='not-jpeg'), {}]
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda data: self.request('/frame', self.source, data)[0], bad))
        self.assertEqual(results, [400] * len(bad))
        self.assertEqual(self.request('/frame', self.source, self.payload)[0], 202)
        self.assertEqual(settled(self.server.state)['action'], 'wait')


if __name__ == '__main__':
    unittest.main()
