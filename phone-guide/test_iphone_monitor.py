import json
import threading
import unittest
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from serve_iphone_monitor import make_server


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.received = []
        received = self.received
        class FakeRelay(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                received.append((self.path, self.headers.get('Authorization')))
                body = json.dumps({'test': self.path}).encode()
                self.send_response(200); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        self.backend = ThreadingHTTPServer(('127.0.0.1', 0), FakeRelay)
        self.server, self.route = make_server('private-token-' + 'x' * 32, 0, self.backend.server_port)
        self.threads = []
        for server in (self.backend, self.server):
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start(); self.threads.append(thread)
        self.base = 'http://127.0.0.1:' + str(self.server.server_port)

    def tearDown(self):
        for s in (self.server, self.backend): s.shutdown(); s.server_close()
        for t in self.threads: t.join(2)

    def get(self, path, headers=None):
        try: response = urllib.request.urlopen(urllib.request.Request(self.base + path, headers=headers or {}), timeout=3)
        except urllib.error.HTTPError as e: response = e
        with response: return response.code, response.headers, response.read()

    def test_capability_read_only_proxy_and_no_browser_token(self):
        code, headers, body = self.get(self.route)
        self.assertEqual(code, 200)
        self.assertNotIn(b'private-token-', body)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertEqual(self.get(self.route + '/api/preview')[0], 200)
        self.assertEqual(self.received, [('/preview', 'Bearer private-token-' + 'x' * 32)])
        for path in ['/', self.route + '/api/goal', self.route + '/api/stop', '/monitor/wrong/api/preview']:
            self.assertEqual(self.get(path)[0], 404)
        self.assertEqual(len(self.received), 1)

    def test_loopback_binding_and_foreign_host_rejection(self):
        self.assertEqual(self.server.server_address[0], '127.0.0.1')
        self.assertEqual(self.get(self.route, {'Host': 'foreign.example'})[0], 403)
        self.assertEqual(self.received, [])


if __name__ == '__main__': unittest.main()
