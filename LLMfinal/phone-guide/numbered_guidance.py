"""PC-only geometry checks for already detected iOS number tags.

This module does NOT detect Voice Control overlays, turn Voice Control on,
control iOS, or click anything. Tests use synthetic boxes only. A candidate
means one supplied tag is geometrically contained in the supplied target;
it does not prove that the tag/target was correctly detected on a real phone.
The caller must independently validate capture freshness and detection quality.
"""
from copy import deepcopy
import re
import threading

MAX_TAGS = 200
MAX_FRAME_ID = 9007199254740991


def _box(value):
    if (not isinstance(value, (list, tuple)) or len(value) != 4
            or any(type(v) is not int or not 0 <= v <= 1000 for v in value)
            or value[0] >= value[2] or value[1] >= value[3]):
        return None
    return list(value)


def _number(value):
    if type(value) is int:
        return value if 1 <= value <= 999 else None
    if isinstance(value, str) and re.fullmatch(r'[1-9][0-9]{0,2}', value):
        return int(value)
    return None


def _wait(reason):
    return {'mode': 'wait', 'reason': reason, 'automatic_action': False}


def select_number_candidate(tags, target_box):
    """Return a candidate only for one fully contained tag, never a nearest tag.

    Input tags are exactly {'number': int|canonical digit string, 'box': [x1,y1,x2,y2]}.
    All coordinates are integer normalized screen coordinates in 0..1000.
    Duplicate numbers anywhere in the supplied frame are rejected. If multiple
    tags have positive-area overlap with the target, reject even if only one is
    fully contained. Partial overlap alone is insufficient evidence.
    """
    target = _box(target_box)
    if target is None:
        return _wait('invalid_target')
    if not isinstance(tags, (list, tuple)) or not 0 < len(tags) <= MAX_TAGS:
        return _wait('invalid_tags')
    parsed, numbers = [], set()
    for tag in tags:
        if not isinstance(tag, dict) or set(tag) != {'number', 'box'}:
            return _wait('invalid_tag')
        number, box = _number(tag['number']), _box(tag['box'])
        if number is None or box is None:
            return _wait('invalid_tag')
        if number in numbers:
            return _wait('duplicate_number')
        numbers.add(number)
        parsed.append((number, box))
    overlaps = [(n, b) for n, b in parsed
                if min(b[2], target[2]) > max(b[0], target[0])
                and min(b[3], target[3]) > max(b[1], target[1])]
    if not overlaps:
        return _wait('no_overlapping_tag')
    if len(overlaps) != 1:
        return _wait('ambiguous_overlap')
    number, box = overlaps[0]
    if not (target[0] <= box[0] and target[1] <= box[1]
            and box[2] <= target[2] and box[3] <= target[3]):
        return _wait('tag_not_contained')
    return {'mode': 'candidate', 'number': number, 'tag_box': box,
            'target_box': target, 'automatic_action': False,
            'verification': 'supplied_geometry_only'}


def _session(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 128:
        raise ValueError('A nonempty, bounded session ID is required')
    return value


class NumberedGuideSession:
    """Conservative guards for asynchronous answers; no real-screen claims.

    Each accepted newer frame invalidates every prior answer, even when the
    supplied geometry is unchanged. This is deliberately stricter than a
    geometry-reuse optimization. Wrong-session and older-frame messages cannot
    replace a current frame. New malformed geometry invalidates the old answer.
    An invalid frame ID also invalidates the answer because its order is unknown.
    """
    def __init__(self, session_id):
        self._session_id = _session(session_id)
        self._frame_id = -1
        self._revision = 0
        self._answer = _wait('no_frame')
        self._lock = threading.Lock()

    def submit(self, session_id, frame_id, tags, target_box):
        with self._lock:
            if session_id != self._session_id:
                return {'mode': 'discarded', 'reason': 'session_mismatch', 'automatic_action': False}
            if type(frame_id) is not int or not 0 <= frame_id <= MAX_FRAME_ID:
                self._revision += 1
                self._answer = _wait('invalid_frame_id')
                return deepcopy(self._answer)
            if frame_id <= self._frame_id:
                return {'mode': 'discarded', 'reason': 'stale_frame', 'automatic_action': False}
            self._frame_id = frame_id
            self._revision += 1
            self._answer = select_number_candidate(tags, target_box)
            self._answer.update(session_id=self._session_id, frame_id=frame_id,
                                revision=self._revision)
            return deepcopy(self._answer)

    def current(self):
        with self._lock:
            return deepcopy(self._answer)

    def is_current(self, answer):
        with self._lock:
            return (isinstance(answer, dict) and answer.get('mode') == 'candidate'
                    and type(answer.get('number')) is int
                    and type(answer.get('frame_id')) is int
                    and type(answer.get('revision')) is int
                    and type(answer.get('automatic_action')) is bool
                    and _box(answer.get('tag_box')) is not None
                    and _box(answer.get('target_box')) is not None
                    and self._answer.get('mode') == 'candidate' and answer == self._answer)

    def reset(self, new_session_id):
        new_session_id = _session(new_session_id)
        with self._lock:
            if new_session_id == self._session_id:
                raise ValueError('Restart with a new session ID to reject old in-flight frames')
            self._session_id = new_session_id
            self._frame_id = -1
            self._revision += 1
            self._answer = _wait('no_frame')
