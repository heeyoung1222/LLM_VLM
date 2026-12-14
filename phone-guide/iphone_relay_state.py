"""In-memory exact-image generations; screenshots are never persisted."""
import hashlib
import threading
import time
import uuid
from collections import deque
from visual_anchors import anchors_match
from bridge_diagnostics import validate_snapshot


class RelayState:
    def __init__(self, analyzer, *, ttl=8, clock=time.time):
        self.analyzer = analyzer
        self.adapter_diagnostics = None
        self.ttl = ttl
        self.clock = clock
        self.lock = threading.Lock()
        self.bridge_diagnostic = None
        self.bridge_diagnostic_at = None
        self.bridge_sequences = {}
        self.frame_id = -1
        self.previous = ''
        self.running = False
        self.acked = None
        self.digest = None
        self.generation = 0
        self.last_seen = 0
        self.pending = None
        self.active = True
        self.movement_enabled = True
        self.presentation_capture = False
        self.presentation_clean_image = None
        self.candidate_box = None
        self.visual_instruction = None
        self.goal = None
        self.analysis_ms = None
        self.session_generation = 0
        self.latest_image = None
        self.latest_goal = None
        self.guide_image = None
        self.guide_anchors = None
        self.guide_goal = None
        self.discarded_analyses = 0
        self.anchor_reuses = 0
        self.frame_ref = None
        self.capture_stamp = None
        self.transport_seen = None
        self.capture_version = None
        self.image_uploads = 0
        self.heartbeats = 0
        self.cached_heartbeat_analyses = 0  # Queue reservations, not visible success.
        self.capture_state = None
        self.source_suspended = False
        self.source_view = None
        self.source_view_at = None
        self._reset_source_preview_observations()
        self.command = self._command('clear', None, '화면 연결을 기다리고 있어요.')

    def replace_analyzer(self, analyzer, diagnostics):
        """Dev-only rule swap: preserve source/session data and navigation history."""
        if not callable(analyzer) or not callable(diagnostics):
            raise ValueError('invalid adapter')
        start_worker = False
        with self.lock:
            self.analyzer = analyzer
            self.adapter_diagnostics = diagnostics
            # Invalidate old in-flight results strictly, even if their visual
            # anchors still match. Never reset previous, pixels or capture UUID.
            self.session_generation += 1
            self.generation += 1
            self.pending = None
            self.candidate_box = self.visual_instruction = None
            self.guide_image = self.guide_anchors = self.guide_goal = None
            self.command = self._command('clear', None, '새 안내를 확인하고 있어요.')
            now = self.clock()
            source_live = (self.capture_state is None or
                           (self.transport_seen is not None and now - self.transport_seen < 3))
            fresh = (self.active and not self.source_suspended and source_live and self.latest_image is not None
                     and self.latest_goal is not None
                     and (now - self.last_seen < self.ttl or self._static_valid()))
            if fresh:
                self.pending = (self.generation, self.session_generation, self.latest_goal,
                                self.latest_image, self.previous)
                if not self.running:
                    self.running = True
                    start_worker = True
        if start_worker:
            threading.Thread(target=self._analyze, daemon=True).start()
        return fresh

    def _reset_source_preview_observations(self):
        self.source_preview_requests = 0
        self.source_preview_last_reason = None
        self.source_preview_counts = dict.fromkeys((
            'stopped', 'paused', 'awaiting_image', 'transport_timeout',
            'capture_timeout', 'pending', 'ready_no_target', 'ready_target', 'capture_mask_missing'), 0)
        self.source_preview_transitions = deque(maxlen=32)
        self.source_heartbeat_rejections = dict.fromkeys((
            'image_required', 'stale_frame', 'session_stopped'), 0)

    def record_heartbeat_rejection(self, error):
        reason = {'image required': 'image_required', 'stale frame': 'stale_frame',
                  'session stopped': 'session_stopped'}.get(error)
        if reason is not None:
            with self.lock:
                self.source_heartbeat_rejections[reason] += 1

    def _record_source_preview(self, reason, *, now, age, transport_age):
        # Called only under preview's lock for an authenticated source endpoint.
        # No pixels, captions, goal text, source session IDs or credentials.
        self.source_preview_requests += 1
        self.source_preview_counts[reason] += 1
        if reason != self.source_preview_last_reason:
            self.source_preview_transitions.append({
                'request_seq': self.source_preview_requests, 'reason': reason,
                'frame_id': self.frame_id, 'capture_age_ms': age,
                'transport_age_ms': transport_age, 'observed_at': now})
            self.source_preview_last_reason = reason

    def _command(self, action, target, text):
        return {'v': 1, 'command_id': uuid.uuid4().hex, 'frame_id': self.frame_id,
                'expires_at': self.clock() + self.ttl, 'action': action,
                'target': target, 'text': text}

    def _static_valid(self):
        state = self.capture_state
        return (self.active and not self.source_suspended and state is not None
                and state['sample_seq'] == state['image_seq']
                and self.transport_seen is not None and self.clock() - self.transport_seen < 3)

    def _update_capture(self, state):
        self.capture_state = dict(state) if state is not None else None
        self.source_suspended = False
        if state is not None and state['sample_seq'] != state['image_seq']:
            self.candidate_box = None
            self.visual_instruction = None
            self.guide_image = self.guide_anchors = None
            self.command = self._command('clear', None, '새 화면을 수신하고 있어요.')

    def suspend_source(self, session):
        with self.lock:
            if self.capture_state is None or self.capture_state['session'] != session:
                return False
            self.source_suspended = True
            self.generation += 1
            self.pending = None
            self.candidate_box = self.visual_instruction = None
            self.latest_image = self.guide_image = self.guide_anchors = None
            self.presentation_clean_image = None
            self.frame_ref = self.digest = None
            self.command = self._command('clear', None, '화면 공유가 중단됐어요.')
            return True

    def submit(self, frame_id, goal, image, *, frame_ref=None, captured_at=None, client_version=None, capture_state=None):
        # Goal and pixels are checked under one lock so /goal cannot race a frame.
        with self.lock:
            if not self.active:
                raise ValueError('session stopped')
            if (capture_state is not None and self.capture_state is not None
                    and capture_state['session'] == self.capture_state['session']):
                if (self.source_suspended or capture_state['sample_seq'] < self.capture_state['sample_seq']
                        or capture_state['image_seq'] < self.capture_state['image_seq']):
                    raise ValueError('stale frame')
            goal = self.goal or goal
            payload = image.encode() if isinstance(image, str) else bytes(image)
            digest = hashlib.sha256(goal.encode() + b'\0' + payload).digest()
            if frame_id <= self.frame_id:
                raise ValueError('stale frame')
            self.frame_id = frame_id
            # Capture 0.3 frame_id is its wall-clock send timestamp. Subtract
            # same-device times so PC/phone clock skew cannot consume the TTL.
            # This measures capture age at send plus time since receipt; network
            # transit before receipt is not measured by this estimate.
            received = self.clock()
            self.last_seen = received if captured_at is None else received - max(0, (frame_id - captured_at) / 1000)
            self.transport_seen = received
            self.frame_ref = frame_ref
            self.capture_stamp = captured_at
            self.capture_version = client_version
            self._update_capture(capture_state)
            self.image_uploads += 1
            self.latest_image = image
            self.latest_goal = goal
            if self.presentation_capture:
                from pip_visual_mask import mask_guidance_window
                try:
                    clean, boxes = mask_guidance_window(image)
                except Exception:
                    clean, boxes = None, []
                self.presentation_clean_image = clean if boxes else None
                if not boxes:
                    # Do this before either digest or anchor reuse. Invalidate
                    # in-flight targets while preserving only observed history.
                    self.generation += 1
                    self.pending = None
                    self.digest = digest
                    self.candidate_box = self.visual_instruction = None
                    self.guide_image = self.guide_anchors = self.guide_goal = None
                    self.command = self._command('clear', None, '작은 창의 초록 테두리가 화면 안에 모두 보이도록 두세요.')
                    return False
                # A visible PiP changes its own pixels. Its masked contents
                # must not create a new analysis generation on every frame.
                # Raw frame_ref/sequence and capture freshness remain intact.
                digest = hashlib.sha256(goal.encode() + b'\0' + clean.encode()).digest()
            if (goal == self.guide_goal and self.command['action'] in ('move', 'wait')
                    and anchors_match(self.guide_image, image, self.guide_anchors)):
                self.digest = digest
                self.command['frame_id'] = frame_id
                self.command['expires_at'] = self.last_seen + self.ttl
                self.anchor_reuses += 1
                return False
            if digest == self.digest:
                self.command['frame_id'] = frame_id
                self.command['expires_at'] = self.last_seen + self.ttl
                if self.running or self.command['action'] in ('move', 'wait'):
                    return False
            else:
                self.digest = digest
                self.generation += 1
                self.candidate_box = None
                self.visual_instruction = None
                self.command = self._command('clear', None, '새 화면을 확인하고 있어요.')
                self.guide_image = None
                self.guide_anchors = None
            self.pending = (self.generation, self.session_generation, goal, image, self.previous)
            if self.running:
                return False
            self.running = True
        threading.Thread(target=self._analyze, daemon=True).start()
        return True

    def heartbeat(self, frame_id, frame_ref, captured_at, client_version, capture_state=None):
        # A matching digest confirms which in-memory image the source still has.
        # Repeating the same capture timestamp proves transport only, not freshness.
        start_worker = False
        with self.lock:
            if not self.active:
                raise ValueError('session stopped')
            if frame_id <= self.frame_id:
                raise ValueError('stale frame')
            if not self.frame_ref or frame_ref != self.frame_ref or self.latest_image is None:
                raise ValueError('image required')
            if capture_state is not None and self.capture_state is not None:
                if (capture_state['session'] != self.capture_state['session']
                        or capture_state['sample_seq'] < self.capture_state['sample_seq']
                        or capture_state['image_seq'] < self.capture_state['image_seq']):
                    raise ValueError('image required')
            fresh_capture = self.capture_stamp is not None and captured_at > self.capture_stamp
            was_pending = (self.capture_state is not None
                           and self.capture_state['sample_seq'] != self.capture_state['image_seq'])
            self.frame_id = frame_id
            self.transport_seen = self.clock()
            self.capture_version = client_version
            self._update_capture(capture_state)
            self.heartbeats += 1
            if fresh_capture:
                self.capture_stamp = captured_at
                self.last_seen = self.transport_seen - max(0, (frame_id - captured_at) / 1000)
                self.command['frame_id'] = frame_id
                self.command['expires_at'] = self.last_seen + self.ttl
            complete = self.capture_state is None or self.capture_state['sample_seq'] == self.capture_state['image_seq']
            if complete and self.command['action'] == 'clear' and (fresh_capture or was_pending):
                # The authenticated reference already proves which JPEG is in
                # memory. Reuse it instead of forcing a 409/full-image/backoff.
                # Keep no old instruction while one bounded analysis is queued.
                self.candidate_box = None
                self.visual_instruction = None
                if self.pending is None and self.latest_goal is not None:
                    self.pending = (self.generation, self.session_generation,
                                    self.latest_goal, self.latest_image, self.previous)
                    self.cached_heartbeat_analyses += 1
                    if not self.running:
                        self.running = True
                        start_worker = True
        if start_worker:
            threading.Thread(target=self._analyze, daemon=True).start()

    def _analyze(self):
        while True:
            with self.lock:
                item = self.pending
                self.pending = None
                if item is None:
                    self.running = False
                    return
                generation, session_generation, goal, image, _submitted_previous = item
                item = None
                if session_generation != self.session_generation or not self.active or goal != self.latest_goal:
                    image = None
                    self.discarded_analyses += 1
                    continue
                # A queued frame may predate the preceding analysis result.
                # Use the latest accepted history from this same session/goal,
                # not the snapshot taken while that analysis was still running.
                previous = self.previous
                input_seen = self.last_seen if generation == self.generation else None
                capture_session = (self.capture_state or {}).get('session')
                presentation_capture = self.presentation_capture
            started = self.clock()
            try:
                if presentation_capture:
                    from pip_visual_mask import mask_guidance_window
                    clean_image, excluded = mask_guidance_window(image)
                    if excluded:
                        result = self.analyzer(goal, previous, clean_image)
                    else:
                        result = {'mode': 'unclear', 'step': previous,
                                  'text': '캡처 준비 중이에요. 작은 창의 초록 테두리가 화면 안에 모두 보이도록 두세요.'}
                else:
                    result = self.analyzer(goal, previous, image)
            except Exception:
                result = {'mode': 'unclear', 'text': '화면 분석에 연결하지 못했어요.'}
            with self.lock:
                if self.presentation_capture and self.presentation_clean_image is None:
                    image = None
                    self.discarded_analyses += 1
                    continue
                if session_generation != self.session_generation or not self.active or goal != self.latest_goal:
                    image = None
                    self.discarded_analyses += 1
                    continue
                now = self.clock()
                if generation != self.generation:
                    anchors = (result.get('visual_anchors') or result.get('frame_anchors')) if isinstance(result, dict) else None
                    if not anchors_match(image, self.latest_image, anchors):
                        self._remember_observed_step(result, now=now, started=started,
                                                     input_seen=input_seen, capture_session=capture_session)
                        image = None
                        self.discarded_analyses += 1
                        continue
                self.analysis_ms = min(120000, max(0, round((now - started) * 1000)))
                # Continuous identical frames refresh source freshness, but never
                # extend the eight-second budget of an individual model call.
                pending_pixels = self.capture_state is not None and self.capture_state['sample_seq'] != self.capture_state['image_seq']
                if (now - started >= self.ttl or self.source_suspended or pending_pixels
                        or (now - self.last_seen >= self.ttl and not self._static_valid())):
                    self.candidate_box = None
                    self.visual_instruction = None
                    self.command = self._command('clear', None, '분석 안내가 만료됐어요. 새 화면을 보내 주세요.')
                    image = None
                    continue
                result = result if isinstance(result, dict) else {}
                mode, text = result.get('mode'), result.get('text')
                if not isinstance(text, str) or not text.strip() or len(text) > 500:
                    text = '누를 위치가 확실하지 않아요.'
                action, target = ('wait' if mode == 'wait' else 'clear'), None
                box = result.get('box')
                if (mode == 'point' and isinstance(box, list) and len(box) == 4
                        and all(type(v) is int and 0 <= v <= 1000 for v in box)
                        and box[0] < box[2] and box[1] < box[3]):
                    action = 'move'
                    target = [(box[0] + box[2]) // 2, (box[1] + box[3]) // 2]
                self.candidate_box = list(box) if action == 'move' else None
                self.visual_instruction = text if mode in ('point', 'wait') else None
                if action == 'move' and not self.movement_enabled:
                    action, target, text = 'wait', None, '검증 모드입니다. 포인터를 이동하지 않아요.'
                self.previous = str(result.get('step', ''))[:100]
                self.command = self._command(action, target, text)
                self.command['expires_at'] = min(now + self.ttl, self.last_seen + self.ttl)
                if action in ('move', 'wait') and anchors_match(image, self.latest_image, result.get('visual_anchors')):
                    self.guide_image = image
                    self.guide_anchors = result['visual_anchors']
                    self.guide_goal = goal
                    self.pending = None
                image = None

    def _remember_observed_step(self, result, *, now, started, input_seen, capture_session):
        # Called under the analysis lock after server-session/goal checks. Only
        # explicit OCR fast paths may preserve navigation history from stale
        # pixels; their targets, captions and visual anchors remain discarded.
        if (self.source_suspended or capture_session is None
                or capture_session != (self.capture_state or {}).get('session')
                or input_seen is None or not 0 <= now - input_seen < self.ttl
                or not 0 <= now - started < self.ttl or not isinstance(result, dict)):
            return
        step = result.get('observed_step')
        expected_modes = {'point:profile_album': 'point', 'wait:photo': 'wait'}
        if (not isinstance(step, str) or step not in expected_modes
                or result.get('step') != step or result.get('mode') != expected_modes[step]):
            return
        if self.previous in ('confirm:profile_photo_preview', 'confirm:profile_save', 'wait:profile_returned'):
            return
        if step == 'point:profile_album' and self.previous == 'wait:photo':
            return
        self.previous = step

    def current(self):
        with self.lock:
            if self.clock() >= self.command['expires_at']:
                if not self._static_valid():
                    self.candidate_box = None
                    self.visual_instruction = None
                self.command = self._command('clear', None, '안내가 만료됐어요. 새 화면을 기다려 주세요.')
            return dict(self.command)

    def ack(self, command_id):
        with self.lock:
            if command_id != self.command['command_id'] or self.clock() >= self.command['expires_at']:
                return False
            self.acked = command_id
            return True

    def record_bridge_status(self, snapshot):
        snapshot = validate_snapshot(snapshot)
        with self.lock:
            session = snapshot['session_id']
            if snapshot['sequence'] <= self.bridge_sequences.get(session, 0):
                return False
            if session not in self.bridge_sequences and len(self.bridge_sequences) >= 8:
                # Fail closed rather than accepting reordered messages from evicted sessions.
                raise ValueError('diagnostics session limit')
            self.bridge_sequences[session] = snapshot['sequence']
            self.bridge_diagnostic = snapshot
            self.bridge_diagnostic_at = self.clock()
            return True

    def set_goal(self, goal, *, allow_movement=True, presentation_capture=False):
        if type(presentation_capture) is not bool:
            raise ValueError('invalid capture mode')
        if not isinstance(goal, str) or not 0 < len(goal.strip()) <= 200:
            raise ValueError('invalid goal')
        if not any(word in goal for word in ('프로필', '프사')):
            raise ValueError('unsupported goal')
        with self.lock:
            self.movement_enabled = allow_movement
            self.presentation_capture = presentation_capture
            self.presentation_clean_image = None
            self.candidate_box = None
            self.visual_instruction = None
            self.goal = '카카오톡 프로필 사진 바꾸기'
            self.active = True
            self.generation += 1
            self.session_generation += 1
            self._reset_source_preview_observations()
            self.latest_image = self.guide_image = self.guide_anchors = self.guide_goal = None
            self.digest = None
            self.frame_ref = self.capture_stamp = None
            self.capture_state = None
            self.source_suspended = False
            self.pending = None
            self.previous = ''
            self.command = self._command('clear', None, '카카오톡에서 내 프로필을 열어 주세요.')
            return self.goal

    def stop(self):
        with self.lock:
            self.presentation_capture = False
            self.presentation_clean_image = None
            self.active = False
            self.candidate_box = None
            self.visual_instruction = None
            self.generation += 1
            self.session_generation += 1
            self._reset_source_preview_observations()
            self.latest_image = self.guide_image = self.guide_anchors = self.guide_goal = None
            self.digest = None
            self.frame_ref = self.capture_stamp = None
            self.capture_state = None
            self.source_suspended = True
            self.pending = None
            self.previous = ''
            self.command = self._command('clear', None, '안내를 끝냈어요.')

    def preview(self, *, record_source=False):
        with self.lock:
            now = self.clock()
            age = None if self.latest_image is None else max(0, round((now - self.last_seen) * 1000))
            pending_pixels = self.capture_state is not None and self.capture_state['sample_seq'] != self.capture_state['image_seq']
            # A recent JPEG can be shown while newer pixels await encoding, but
            # it is not grounds for retaining the preceding target/instruction.
            # Capture age and source lease are unchanged; old clients keep TTL.
            source_live = (self.capture_state is None or
                           (self.transport_seen is not None and now - self.transport_seen < 3))
            fresh = (self.active and not self.source_suspended and source_live
                     and age is not None and age < self.ttl * 1000)
            static_valid = self.latest_image is not None and self._static_valid()
            guidance_valid = (fresh and not pending_pixels) or static_valid
            display_valid = fresh or static_valid
            capture_mask_missing = (self.presentation_capture and self.latest_image is not None
                                    and self.presentation_clean_image is None)
            if capture_mask_missing:
                fresh = guidance_valid = display_valid = False
            caption = self.visual_instruction if guidance_valid else None
            if fresh and pending_pixels:
                caption = '새 화면을 받고 있어요. 안내 위치는 확인 중입니다.'
            transport_age = None if self.transport_seen is None else max(0, round((now - self.transport_seen) * 1000))
            if not self.active:
                reason = 'stopped'
            elif self.source_suspended:
                reason = 'paused'
            elif self.latest_image is None:
                reason = 'awaiting_image'
            elif not source_live:
                reason = 'transport_timeout'
            elif capture_mask_missing:
                reason = 'capture_mask_missing'
            elif not display_valid:
                reason = 'capture_timeout'
            elif pending_pixels:
                reason = 'pending'
            elif not (guidance_valid and self.candidate_box):
                reason = 'ready_no_target'
            else:
                reason = 'ready_target'
            if record_source:
                self._record_source_preview(reason, now=now, age=age, transport_age=transport_age)
            return {'active': self.active, 'movement_enabled': self.movement_enabled,
                    'frame_id': self.frame_id, 'capture_age_ms': age,
                    'transport_age_ms': transport_age, 'reason': reason,
                    'fresh': fresh, 'image': (self.presentation_clean_image if self.presentation_capture
                                            else self.latest_image) if self.active else None,
                    'display_valid': display_valid,
                    'pending_pixels': pending_pixels, 'guidance_valid': guidance_valid,
                    'source_state': 'fresh' if fresh else 'unchanged' if display_valid else 'stale',
                    'candidate_box': list(self.candidate_box) if guidance_valid and self.candidate_box else None,
                    'caption': caption,
                    'physical_pointer_visible': None}

    def status(self):
        with self.lock:
            age = None if self.frame_id < 0 else min(86400000, max(0, round((self.clock() - self.last_seen) * 1000)))
            return {'active': self.active, 'movement_enabled': self.movement_enabled, 'goal': self.goal,
                    'presentation_capture': self.presentation_capture,
                    'presentation_mask_verified': self.presentation_clean_image is not None,
                    'frame_id': self.frame_id, 'analyzing': self.running,
                    'server_time': self.clock(), 'source_age_ms': age,
                    'transport_age_ms': None if self.transport_seen is None else max(0, round((self.clock() - self.transport_seen) * 1000)),
                    'capture_version': self.capture_version,
                    'source_preview_observations': {
                        'session_generation': self.session_generation,
                        'request_count': self.source_preview_requests,
                        'last_reason': self.source_preview_last_reason,
                        'counts': dict(self.source_preview_counts),
                        'transitions': [dict(item) for item in self.source_preview_transitions]},
                    'source_heartbeat_rejections': dict(self.source_heartbeat_rejections),
                    'source_view': self.source_view,
                    'source_view_age_ms': None if self.source_view_at is None else max(0, round((self.clock()-self.source_view_at)*1000)),
                    'bridge_diagnostic': None if self.bridge_diagnostic is None else dict(self.bridge_diagnostic),
                    'bridge_diagnostic_age_ms': None if self.bridge_diagnostic_at is None else max(0, round((self.clock() - self.bridge_diagnostic_at) * 1000)),
                    'image_uploads': self.image_uploads, 'heartbeats': self.heartbeats,
                    'cached_heartbeat_analyses': self.cached_heartbeat_analyses,
                    'analysis_ms': self.analysis_ms,
                    'discarded_analyses': self.discarded_analyses, 'anchor_reuses': self.anchor_reuses,
                    'ack_received': self.acked == self.command['command_id']}
