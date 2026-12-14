"""Bounded, memory-only reader for the fixed-card PiP diagnostic OSLog.

Only allowlisted structured fields are summarized. Device identifiers, raw log
messages, images, paths, URLs and credentials are never printed or saved.
Run --self-test for synthetic parser checks without contacting a phone.
"""
import argparse
from collections import Counter
import json
import math
import re
import subprocess
import sys
import threading
import unittest
from unittest.mock import patch

NOTICE = ('출력 요청·레이어 준비 로그는 실제 화면 표시의 증거가 아닙니다. '
          '글씨·색상·프레임 번호의 실제 표시는 별도로 확인해야 합니다.')
MAX_LINE = 65536
MAX_TRIALS = 32
MAX_TRANSITIONS = 80
SESSION = re.compile(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\Z')
EVENTS = frozenset(('audio_failed', 'pip_requested', 'stopped', 'test_inline', 'live_started',
    'profile_changed', 'protection_changed', 'background_return', 'scene',
    'layer_failed', 'frame_enqueued', 'frame_failed', 'pip_started', 'pip_stopped', 'pip_failed'))
STAGES = frozenset(('', 'cgImage', 'unexpected', 'unknown', 'active', 'inactive', 'background',
    'pixel_buffer_create', 'pixel_buffer_nil', 'pixel_format_mismatch',
    'requested_iosurface_missing', 'pixel_buffer_lock', 'bitmap_context_nil',
    'pixel_base_address_nil', 'pixel_buffer_unlock', 'video_format_create',
    'video_format_nil', 'sample_buffer_create', 'sample_buffer_not_ready',
    'AVFoundationErrorDomain', 'AVKitErrorDomain', 'NSOSStatusErrorDomain',
    'AVAudioSessionErrorDomain', 'CoreMediaErrorDomain', 'NSCocoaErrorDomain'))
PROFILES = frozenset(('originalARGB', 'sharedARGB'))
BOOLS = {'true': True, 'false': False, '1': True, '0': False}


def integer(value, minimum=0, maximum=9007199254740991):
    if not isinstance(value, str) or not re.fullmatch(r'-?\d{1,16}', value):
        return None
    parsed = int(value)
    return parsed if minimum <= parsed <= maximum else None


def decimal(value):
    try:
        parsed = float(value)
        return parsed if math.isfinite(parsed) and 0 <= parsed <= 1e12 else None
    except (ValueError, TypeError):
        return None


class DiagnosticSummary:
    def __init__(self):
        self.rows = 0
        self.invalid_rows = 0
        self.ignored_rows = 0
        self.dropped_trials = 0
        self.trials = {}
        self.sharing_errors = Counter()

    def accept_line(self, line):
        self.rows += 1
        try:
            row = json.loads(line)
        except (ValueError, TypeError):
            self.invalid_rows += 1
            return
        if not isinstance(row, dict):
            self.invalid_rows += 1
            return
        label = row.get('label')
        message = row.get('message')
        if not isinstance(label, dict) or not isinstance(message, str) or len(message) > MAX_LINE:
            self.ignored_rows += 1
            return
        subsystem = label.get('subsystem')
        if subsystem == 'com.apple.coremedia' and 'PixelBufferSharing' in message:
            # This is an observed numeric system code, never a decoded cause.
            match = re.search(r'\berr=(-?\d{1,11})(?:\D|$)', message)
            code = integer(match[1], -2147483648, 2147483647) if match else None
            if code is not None and (str(code) in self.sharing_errors or len(self.sharing_errors) < 32):
                self.sharing_errors[str(code)] += 1
            return
        if subsystem != 'org.phoneguide.capture' or label.get('category') != 'display':
            self.ignored_rows += 1
            return
        if not message.startswith(('event=', 'readiness ', 'card=display-v1 ', 'card=live ')):
            self.ignored_rows += 1
            return
        # Tokens are never copied to output wholesale; every emitted field below
        # has its own enum, numeric or Boolean validation.
        fields = dict(re.findall(r'([a-z_]+)=([^\s]*)', message))
        session = fields.get('session', '')
        if not SESSION.fullmatch(session):
            self.invalid_rows += 1
            return
        is_card = message.startswith(('card=display-v1 ', 'card=live '))
        is_ready = message.startswith('readiness ')
        event = fields.get('event')
        sequence = integer(fields.get('seq'))
        if not is_card and (sequence is None or sequence < 1 or (not is_ready and event not in EVENTS)):
            self.invalid_rows += 1
            return
        if session not in self.trials:
            if len(self.trials) >= MAX_TRIALS:
                self.dropped_trials += 1
                return
            self.trials[session] = {
                'trial': 'trial_' + str(len(self.trials) + 1),
                'profiles': set(), 'protection_states': set(),
                'event_counts': Counter(), 'surface_on_frame_enqueued': Counter(),
                'readiness_counts': Counter(), 'layer_status_counts': Counter(),
                'failure_counts': Counter(), 'transitions': [],
                'max_gap_ms': None, 'card_frame_first': None, 'card_frame_last': None,
                'enqueues_counter_first': None, 'enqueues_counter_last': None,
                'source_frame_first': None, 'source_frame_last': None,
                'geometry_last': None,
            }
        trial = self.trials[session]
        if is_card:
            for source, target in (('frame', 'card_frame'), ('enqueues', 'enqueues_counter'), ('source_frame_id', 'source_frame')):
                value = integer(fields.get(source))
                if value is not None:
                    if trial[target + '_first'] is None:
                        trial[target + '_first'] = value
                    trial[target + '_last'] = value
            gap = integer(fields.get('max_gap_ms'), maximum=86400000)
            if gap is not None:
                trial['max_gap_ms'] = max(trial['max_gap_ms'] or 0, gap)
            return
        if is_ready:
            value = BOOLS.get(fields.get('ready'))
            if value is not None:
                trial['readiness_counts'][str(value).lower()] += 1
            return
        trial['event_counts'][event] += 1
        if fields.get('profile') in PROFILES:
            trial['profiles'].add(fields['profile'])
        protected = BOOLS.get(fields.get('protected'))
        if protected is not None:
            trial['protection_states'].add(protected)
        layer = integer(fields.get('layer'), maximum=2)
        if layer is not None:
            trial['layer_status_counts'][str(layer)] += 1
        if event == 'frame_enqueued':
            surface = BOOLS.get(fields.get('surface'))
            if surface is not None:
                trial['surface_on_frame_enqueued'][str(surface).lower()] += 1
        stage = fields.get('stage', '')
        if stage not in STAGES and not re.fullmatch(r'enqueues_\d{1,12}', stage):
            stage = 'unrecognized'
        code = integer(fields.get('code'), -2147483648, 2147483647)
        if event in ('audio_failed', 'layer_failed', 'frame_failed', 'pip_failed'):
            if len(trial['failure_counts']) < 64:
                trial['failure_counts'][(event, stage, code)] += 1
        if event in ('scene', 'pip_requested', 'pip_started', 'pip_stopped', 'pip_failed',
                     'stopped', 'test_inline', 'profile_changed', 'protection_changed', 'background_return'):
            if len(trial['transitions']) < MAX_TRANSITIONS:
                transition = {'event': event, 'stage': stage, 'seq': sequence}
                for key in ('pip', 'possible', 'obscured'):
                    value = BOOLS.get(fields.get(key))
                    if value is not None:
                        transition[key] = value
                if event == 'background_return' and code is not None:
                    transition['elapsed_seconds'] = code
                trial['transitions'].append(transition)
        width, height = decimal(fields.get('width')), decimal(fields.get('height'))
        window = BOOLS.get(fields.get('window'))
        if width is not None and height is not None and max(width, height) <= 16384 and window is not None:
            trial['geometry_last'] = {'width': width, 'height': height, 'window': window}

    def report(self):
        trials = []
        for original in self.trials.values():
            trial = dict(original)
            for key in ('profiles', 'protection_states'):
                trial[key] = sorted(trial[key])
            for key in ('event_counts', 'surface_on_frame_enqueued', 'readiness_counts', 'layer_status_counts'):
                trial[key] = dict(trial[key])
            trial['failures'] = [{'event': event, 'stage': stage, 'code': code, 'count': count}
                                for (event, stage, code), count in trial.pop('failure_counts').items()]
            trials.append(trial)
        return {'notice': NOTICE, 'rows_seen': self.rows, 'invalid_rows': self.invalid_rows,
                'ignored_rows': self.ignored_rows, 'dropped_trials': self.dropped_trials,
                'pixel_buffer_sharing_codes_observed_not_cause': dict(self.sharing_errors),
                'trials': trials}


def stop_child(child):
    """Reap our child on every exit path, without touching other device services."""
    if child.poll() is None:
        try:
            child.terminate()
        except OSError:
            pass
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=3)


def collect(seconds):
    summary = DiagnosticSummary()
    reader_error = threading.Event()
    command = [sys.executable, '-m', 'pymobiledevice3', 'syslog', 'live',
               '--process-name', 'PhoneGuideCapture', '--format', 'json']
    child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    def consume():
        try:
            while True:
                line = child.stdout.readline(MAX_LINE + 1)
                if not line:
                    return
                if len(line) > MAX_LINE:
                    summary.invalid_rows += 1
                    while line and not line.endswith('\n'):
                        line = child.stdout.readline(MAX_LINE + 1)
                    continue
                summary.accept_line(line)
        except Exception:
            # A reader/parser exception must not emit a thread traceback, which
            # could disclose local paths or the offending raw device message.
            reader_error.set()
    reader = None
    reader_started = False
    outcome = 'exited'
    try:
        reader = threading.Thread(target=consume, daemon=True)
        reader.start()
        reader_started = True
        child.wait(timeout=seconds)
        if child.returncode != 0:
            outcome = 'tool_failed'
    except subprocess.TimeoutExpired:
        outcome = 'time_bound_reached'
    except KeyboardInterrupt:
        outcome = 'interrupted'
    except Exception:
        outcome = 'reader_start_failed' if not reader_started else 'collection_failed'
    finally:
        stop_child(child)
        if reader is not None and (reader_started or reader.ident is not None):
            reader.join(timeout=5)
        if reader is None or not reader.is_alive():
            child.stdout.close()
    if reader_error.is_set() and outcome != 'interrupted':
        outcome = 'reader_failed'
    report = summary.report()
    report['collection'] = {'seconds_requested': seconds, 'outcome': outcome,
                            'child_ended': child.poll() is not None,
                            'exit_code': child.returncode, 'reader_started': reader_started,
                            'reader_ended': reader is None or not reader.is_alive(),
                            'reader_error': reader_error.is_set()}
    return report


class ParserSelfTests(unittest.TestCase):
    session = '11111111-1111-1111-1111-111111111111'

    def line(self, message, subsystem='org.phoneguide.capture', category='display'):
        return json.dumps({'label': {'subsystem': subsystem, 'category': category},
                           'message': message, 'filename': 'PRIVATE_PATH', 'pid': 123})

    def event(self, event, **extra):
        fields = dict(event=event, stage='', code=0, session=self.session, seq=1,
                      profile='sharedARGB', surface='true', protected='true',
                      pip='true', possible='true', layer=1, obscured='false',
                      width=640, height=480, window='true')
        fields.update(extra)
        return self.line(' '.join(f'{key}={value}' for key, value in fields.items()))

    def test_allowlist_and_non_frame_surface_default_is_ignored(self):
        summary = DiagnosticSummary()
        summary.accept_line(self.event('frame_enqueued', token='SECRET', udid='DEVICE_SECRET'))
        summary.accept_line(self.event('pip_started', surface='false'))
        trial = summary.report()['trials'][0]
        self.assertEqual(trial['surface_on_frame_enqueued'], {'true': 1})
        encoded = json.dumps(summary.report())
        for private in ('SECRET', self.session, 'PRIVATE_PATH', 'pid', 'DEVICE_SECRET'):
            self.assertNotIn(private, encoded)

    def test_live_frame_correlation_is_numeric_only(self):
        summary = DiagnosticSummary()
        summary.accept_line(self.line(f'card=live session={self.session} frame=0 source_frame_id=123456 enqueues=12 max_gap_ms=1001 token=PRIVATE'))
        result = summary.report()
        self.assertNotIn('PRIVATE', json.dumps(result))
        trial = result['trials'][0]
        self.assertEqual(trial['source_frame_last'], 123456)

    def test_readiness_card_and_failure_fields(self):
        summary = DiagnosticSummary()
        summary.accept_line(self.line(f'readiness session={self.session} seq=1 ready=true'))
        summary.accept_line(self.line(f'card=display-v1 session={self.session} frame=8 enqueues=20 max_gap_ms=1234'))
        summary.accept_line(self.event('frame_failed', stage='pixel_buffer_create', code=-6660))
        trial = summary.report()['trials'][0]
        self.assertEqual(trial['readiness_counts'], {'true': 1})
        self.assertEqual(trial['max_gap_ms'], 1234)
        self.assertEqual(trial['card_frame_last'], 8)
        self.assertEqual(trial['failures'][0]['code'], -6660)

    def test_unknown_stage_cannot_expose_url_or_private_text(self):
        summary = DiagnosticSummary()
        summary.accept_line(self.event('layer_failed', stage='https://private.example/TOKEN'))
        result = json.dumps(summary.report())
        self.assertNotIn('private.example', result)
        self.assertNotIn('TOKEN', result)
        self.assertIn('unrecognized', result)

    def test_system_error_code_only(self):
        summary = DiagnosticSummary()
        summary.accept_line(self.line('PixelBufferSharing signalled err=-15596 at PRIVATE_ADDRESS',
                                      subsystem='com.apple.coremedia', category=''))
        report = summary.report()
        self.assertEqual(report['pixel_buffer_sharing_codes_observed_not_cause'], {'-15596': 1})
        self.assertNotIn('PRIVATE_ADDRESS', json.dumps(report))

    def test_invalid_unrelated_and_wrong_subsystem_are_ignored(self):
        summary = DiagnosticSummary()
        for line in ('invalid', '[]', self.line('PERSONAL_TEXT'),
                     self.event('invented_event'), self.event('scene', session='DEVICE_SECRET'),
                     self.line(f'event=frame_enqueued session={self.session} seq=1', subsystem='other')):
            summary.accept_line(line)
        self.assertFalse(summary.report()['trials'])

    def test_trials_are_pseudonymous_and_bounded(self):
        summary = DiagnosticSummary()
        for index in range(MAX_TRIALS + 1):
            session = f'{index:08x}-1111-1111-1111-111111111111'
            summary.accept_line(self.event('scene', session=session, stage='background'))
        report = summary.report()
        self.assertEqual(len(report['trials']), MAX_TRIALS)
        self.assertEqual(report['dropped_trials'], 1)
        self.assertEqual(report['trials'][0]['trial'], 'trial_1')

    def test_numeric_and_boolean_bounds(self):
        self.assertIsNone(integer('true'))
        self.assertIsNone(integer('-1'))
        self.assertIsNone(decimal('nan'))
        summary = DiagnosticSummary()
        summary.accept_line(self.event('frame_enqueued', surface='SECRET', width='nan', layer=9))
        trial = summary.report()['trials'][0]
        self.assertFalse(trial['surface_on_frame_enqueued'])
        self.assertFalse(trial['layer_status_counts'])
        self.assertIsNone(trial['geometry_last'])

    def test_duration_cannot_exceed_the_bound(self):
        self.assertEqual(duration('45'), 45)
        for value in ('0', '-1', '121', '1.5'):
            with self.assertRaises(argparse.ArgumentTypeError):
                duration(value)

    def test_collect_timeout_reaps_a_fake_child_without_device_access(self):
        import io
        row = self.event('frame_enqueued') + '\n'
        class FakeChild:
            def __init__(self):
                self.stdout = io.StringIO(row)
                self.returncode = None
                self.terminated = False
            def poll(self): return self.returncode
            def wait(self, timeout):
                if self.returncode is None:
                    raise subprocess.TimeoutExpired('synthetic', timeout)
                return self.returncode
            def terminate(self):
                self.terminated = True
                self.returncode = -15
        child = FakeChild()
        with patch.object(subprocess, 'Popen', return_value=child) as start:
            result = collect(45)
        self.assertTrue(child.terminated)
        self.assertTrue(child.stdout.closed)
        self.assertTrue(result['collection']['child_ended'])
        self.assertEqual(result['collection']['outcome'], 'time_bound_reached')
        command = start.call_args.args[0]
        self.assertIn('--format', command)
        self.assertEqual(command[-1], 'json')

    def test_stop_kills_a_fake_child_that_ignores_terminate(self):
        class FakeChild:
            returncode = None
            killed = False
            def poll(self): return self.returncode
            def terminate(self): pass
            def wait(self, timeout):
                if not self.killed:
                    raise subprocess.TimeoutExpired('synthetic', timeout)
                return self.returncode
            def kill(self):
                self.killed = True
                self.returncode = -9
        child = FakeChild()
        stop_child(child)
        self.assertTrue(child.killed)
        self.assertIsNotNone(child.returncode)

    def fake_child(self, line=''):
        import io
        class FakeChild:
            def __init__(self):
                self.stdout = io.StringIO(line)
                self.returncode = None
                self.terminated = False
            def poll(self): return self.returncode
            def wait(self, timeout):
                if self.returncode is None:
                    raise subprocess.TimeoutExpired('synthetic', timeout)
                return self.returncode
            def terminate(self):
                self.terminated = True
                self.returncode = -15
        return FakeChild()

    def test_reader_start_failure_still_reaps_child_and_closes_pipe(self):
        child = self.fake_child()
        with patch.object(subprocess, 'Popen', return_value=child), \
                patch.object(threading.Thread, 'start', side_effect=RuntimeError('PRIVATE_START')):
            result = collect(45)
        self.assertTrue(child.terminated)
        self.assertTrue(child.stdout.closed)
        self.assertEqual(result['collection']['outcome'], 'reader_start_failed')
        self.assertFalse(result['collection']['reader_started'])
        self.assertTrue(result['collection']['child_ended'])
        self.assertNotIn('PRIVATE_START', json.dumps(result))

    def test_reader_exception_has_no_traceback_or_private_exception_text(self):
        import io
        from contextlib import redirect_stderr
        child = self.fake_child(self.event('frame_enqueued') + '\n')
        errors = io.StringIO()
        with patch.object(subprocess, 'Popen', return_value=child), \
                patch.object(DiagnosticSummary, 'accept_line', side_effect=RecursionError('PRIVATE_READER')), \
                redirect_stderr(errors):
            result = collect(45)
        self.assertTrue(child.terminated)
        self.assertTrue(child.stdout.closed)
        self.assertTrue(result['collection']['reader_error'])
        self.assertEqual(result['collection']['outcome'], 'reader_failed')
        self.assertEqual(errors.getvalue(), '')
        self.assertNotIn('PRIVATE_READER', json.dumps(result))


def duration(value):
    try:
        seconds = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError('seconds must be an integer from 1 to 120') from None
    if not 1 <= seconds <= 120:
        raise argparse.ArgumentTypeError('seconds must be from 1 to 120')
    return seconds


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=duration, default=45)
    parser.add_argument('--self-test', action='store_true', help='Synthetic checks only; no device access')
    args = parser.parse_args(argv)
    if args.self_test:
        tests = unittest.defaultTestLoader.loadTestsFromTestCase(ParserSelfTests)
        return 0 if unittest.TextTestRunner().run(tests).wasSuccessful() else 1
    try:
        report = collect(args.seconds)
    except Exception:
        # Never print an exception that may contain a device ID, URL or raw log.
        print(json.dumps({'notice': NOTICE, 'collection': {'outcome': 'collection_failed'}}))
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    ended = report['collection']['child_ended'] and report['collection']['reader_ended']
    if report['collection']['outcome'] == 'interrupted':
        return 130
    return 0 if ended and report['collection']['outcome'] in ('exited', 'time_bound_reached') else 2


if __name__ == '__main__':
    raise SystemExit(main())
