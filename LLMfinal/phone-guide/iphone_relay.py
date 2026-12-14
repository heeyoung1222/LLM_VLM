"""Authenticated iPhone frame/bridge prototype behind an HTTPS tunnel.

No click endpoint, image persistence, or automatic iOS pointer control is supplied.
"""
import argparse
import base64
import hashlib
import re
import hmac
import json
import os
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from iphone_relay_state import RelayState
from model_guidance import prepare_image

MAX_BODY = 3_010_000


def capture_metadata(data):
    state = data.get('capture_state')
    if state is None:
        return None  # Old clients keep capture-time expiry; no static lease.
    if (not isinstance(state, dict) or set(state) != {'session', 'sample_seq', 'image_seq'}
            or not isinstance(state['session'], str)
            or re.fullmatch(r'[0-9a-fA-F-]{36}', state['session']) is None
            or any(type(state[k]) is not int or not 0 < state[k] <= 9007199254740991
                   for k in ('sample_seq', 'image_seq'))
            or state['image_seq'] > state['sample_seq']):
        raise ValueError('invalid capture state')
    return state


def analyze_frame(goal, previous, image):
    from ios_guidance import analyze_ios
    return analyze_ios(goal, previous, image)


def warmup_ocr():
    """Load OCR in the serving process before starting the frame-expiry clock."""
    import base64
    import io
    from PIL import Image, ImageDraw, ImageFont
    from screen_text import recognize

    canvas = Image.new('RGB', (480, 240), 'white')
    draw = ImageDraw.Draw(canvas)
    font_path = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts', 'arial.ttf')
    font = ImageFont.truetype(font_path, 32) if os.path.isfile(font_path) else ImageFont.load_default()
    draw.text((30, 70), 'Phone Guide 123', fill='black', font=font)
    output = io.BytesIO()
    canvas.save(output, format='JPEG')
    recognize(base64.b64encode(output.getvalue()).decode('ascii'))


class RelayServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, source_token, bridge_token, analyzer=analyze_frame, *, allow_movement=False):
        if (not source_token or not bridge_token or source_token == bridge_token
                or min(len(source_token), len(bridge_token)) < 24):
            raise ValueError('Distinct role tokens of at least 24 characters are required')
        super().__init__(address, RelayHandler)
        self.tokens = {'source': source_token, 'bridge': bridge_token}
        self.state = RelayState(analyzer)
        self.state.movement_enabled = allow_movement
        self.slots = threading.BoundedSemaphore(8)
        self.guidance_reloader = None

    def enable_guidance_reload(self):
        from guidance_reload import GuidanceReloader
        # Cache the original module first so rejected future source edits cannot
        # break the default import-based adapter or diagnostic fallback.
        import ios_guidance
        self.guidance_reloader = GuidanceReloader(Path(__file__).with_name('ios_guidance.py'), self.state)
        self.guidance_reloader.poll(force=True)

    def service_actions(self):
        if self.guidance_reloader is not None:
            self.guidance_reloader.poll()

    def guidance_diagnostics(self):
        with self.state.lock:
            provider = self.state.adapter_diagnostics
        if provider is None:
            from ios_guidance import get_diagnostics
            provider = get_diagnostics
        return provider()

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            request.close()
            return
        try:
            super().process_request(request, address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


class RelayHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass

    def respond(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(data)
        self.close_connection = True

    def authorized(self, role):
        value = self.headers.get('Authorization', '')
        expected = 'Bearer ' + self.server.tokens[role]
        return hmac.compare_digest(value.encode(), expected.encode())

    def body(self):
        if self.headers.get('Transfer-Encoding'):
            raise ValueError('chunked requests unsupported')
        length = int(self.headers.get('Content-Length', '0'))
        if not 0 < length <= MAX_BODY:
            raise ValueError('invalid body size')
        if self.headers.get_content_type() != 'application/json':
            raise ValueError('JSON required')
        data = self.rfile.read(length)
        if len(data) != length:
            raise ValueError('incomplete body')
        value = json.loads(data)
        if not isinstance(value, dict):
            raise ValueError('object required')
        return value

    def do_GET(self):
        if self.path == '/health':
            return self.respond(200, {'ok': True, 'v': 1})
        if self.path == '/source-preview':
            if not self.authorized('source'):
                return self.respond(401, {'error': 'unauthorized'})
            preview = self.server.state.preview(record_source=True)
            return self.respond(200, {k: preview[k] for k in ('frame_id', 'fresh', 'display_valid', 'source_state', 'image', 'candidate_box', 'caption', 'capture_age_ms')})
        if self.path == '/preview':
            if not self.authorized('bridge'):
                return self.respond(401, {'error': 'unauthorized'})
            return self.respond(200, self.server.state.preview())
        if self.path == '/status':
            if not self.authorized('bridge'):
                return self.respond(401, {'error': 'unauthorized'})
            status = self.server.state.status()
            status['analysis_detail'] = self.server.guidance_diagnostics()
            if self.server.guidance_reloader is not None:
                status['guidance_reload'] = self.server.guidance_reloader.status()
            return self.respond(200, status)
        if self.path != '/command':
            self.respond(404, {'error': 'not_found'})
        elif not self.authorized('bridge'):
            self.respond(401, {'error': 'unauthorized'})
        else:
            self.respond(200, self.server.state.current())

    def do_POST(self):
        role = {'/frame': 'source', '/source-view-status': 'source', '/source-paused': 'source', '/source-session': 'source', '/heartbeat': 'source', '/bridge-status': 'bridge', '/ack': 'bridge', '/goal': 'bridge', '/observe': 'bridge', '/stop': 'either'}.get(self.path)
        if role is None:
            return self.respond(404, {'error': 'not_found'})
        allowed = (self.authorized('source') or self.authorized('bridge')) if role == 'either' else self.authorized(role)
        if not allowed:
            return self.respond(401, {'error': 'unauthorized'})
        try:
            data = self.body()
            if self.path == '/source-view-status':
                if (set(data) != {'pip_active', 'ready', 'layer_status', 'obscured', 'frames', 'guides'}
                        or any(type(data[k]) is not bool for k in ('pip_active', 'ready', 'obscured'))
                        or any(type(data[k]) is not int or not 0 <= data[k] <= 9007199254740991
                               for k in ('frames', 'guides', 'layer_status'))
                        or data['layer_status'] > 2):
                    raise ValueError('invalid display diagnostic')
                with self.server.state.lock:
                    self.server.state.source_view = dict(data)
                    self.server.state.source_view_at = self.server.state.clock()
                return self.respond(200, {'accepted': True})
            if self.path == '/source-paused':
                session = data.get('session')
                if not isinstance(session, str) or re.fullmatch(r'[0-9a-fA-F-]{36}', session) is None:
                    raise ValueError('invalid session')
                return self.respond(200, {'accepted': self.server.state.suspend_source(session)})
            if self.path == '/source-session':
                capture = data.get('presentation_capture', False)
                self.server.state.set_goal('카카오톡 프로필 사진 바꾸기', allow_movement=False,
                                           presentation_capture=capture)
                return self.respond(200, {'accepted': True, 'movement_enabled': False,
                                         'presentation_capture': capture})
            if self.path == '/bridge-status':
                ok = self.server.state.record_bridge_status(data)
                return self.respond(200 if ok else 409, {'accepted': ok})
            if self.path == '/stop':
                self.server.state.stop()
                return self.respond(200, {'accepted': True})
            if self.path == '/observe':
                self.server.state.set_goal('카카오톡 프로필 사진 바꾸기', allow_movement=False)
                return self.respond(200, {'accepted': True, 'movement_enabled': False})
            if self.path == '/goal':
                goal = self.server.state.set_goal(data.get('goal'))
                return self.respond(200, {'accepted': True, 'goal': goal})
            if self.path == '/ack':
                command_id = data.get('command_id')
                if not isinstance(command_id, str) or not 0 < len(command_id) <= 64:
                    raise ValueError('invalid command id')
                ok = self.server.state.ack(command_id)
                return self.respond(200 if ok else 409, {'accepted': ok})
            frame_id, goal = data.get('frame_id'), data.get('goal')
            if type(frame_id) is not int or not 0 <= frame_id <= 9007199254740991:
                raise ValueError('invalid frame id')
            frame_ref = data.get('frame_ref')
            captured_at = data.get('captured_at')
            client_version = data.get('client_version')
            capture_state = capture_metadata(data)
            if capture_state is not None and frame_ref is None:
                raise ValueError('image reference required')
            if frame_ref is not None or self.path == '/heartbeat':
                if not isinstance(frame_ref, str) or re.fullmatch('[0-9a-f]{64}', frame_ref) is None:
                    raise ValueError('invalid image reference')
                if type(captured_at) is not int or not 0 < captured_at <= 9007199254740991:
                    raise ValueError('invalid capture timestamp')
                if not isinstance(client_version, str) or re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}', client_version) is None:
                    raise ValueError('invalid capture version')
            if self.path == '/heartbeat':
                self.server.state.heartbeat(frame_id, frame_ref, captured_at, client_version, capture_state=capture_state)
                return self.respond(200, {'accepted': True})
            if not isinstance(goal, str) or not 0 < len(goal.strip()) <= 200:
                raise ValueError('invalid goal')
            image = prepare_image(data.get('image'))
            if frame_ref is not None and hashlib.sha256(base64.b64decode(data['image'])).hexdigest() != frame_ref:
                raise ValueError('image reference mismatch')
            started = self.server.state.submit(frame_id, goal.strip(), image,
                frame_ref=frame_ref, captured_at=captured_at, client_version=client_version, capture_state=capture_state)
            self.respond(202, {'accepted': True, 'analysis_started': started, 'frame_id': frame_id})
        except (ValueError, UnicodeError, TypeError) as error:
            if self.path == '/heartbeat':
                self.server.state.record_heartbeat_rejection(str(error))
            self.respond(409 if str(error) in ('stale frame', 'session stopped', 'image required') else 400,
                         {'error': 'invalid_or_stale_request'})
        except (TimeoutError, OSError):
            self.respond(408, {'error': 'request_timeout'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8783)
    parser.add_argument('--presentation-capture', action='store_true',
                        help='Resume an explicitly enabled presentation-capture session')
    parser.add_argument('--reload-guidance', action='store_true',
                        help='Dev only: validate and reload changed guidance rules without resetting state')
    args = parser.parse_args()
    print('Preparing local OCR before accepting phone screens...', flush=True)
    warmup_ocr()
    server = RelayServer((args.host, args.port), os.environ.get('IPHONE_SOURCE_TOKEN', ''),
                         os.environ.get('IPHONE_BRIDGE_TOKEN', ''))
    server.state.presentation_capture = args.presentation_capture
    if args.reload_guidance:
        server.enable_guidance_reload()
    print('iPhone relay ready; waiting for phone screen sharing.', flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
