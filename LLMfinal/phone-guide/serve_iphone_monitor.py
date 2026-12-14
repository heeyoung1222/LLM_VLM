"""Loopback-only, read-only diagnostic viewer. No images or tokens are logged."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import secrets
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def make_server(token, port=8787, relay_port=8783):
    if not token or len(token) < 24:
        raise ValueError('Bridge token required')
    route = '/monitor/' + secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(24)
    page = Path(__file__).with_name('iphone_monitor.html').read_text(encoding='utf-8').replace('NONCE', nonce).encode()
    class Monitor(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.headers.get('Host') not in ('127.0.0.1:' + str(self.server.server_port), 'localhost:' + str(self.server.server_port)):
                self.send_error(403); return
            if self.path == route:
                data, mime = page, 'text/html; charset=utf-8'
            elif self.path in (route + '/api/preview', route + '/api/status'):
                endpoint = self.path.rsplit('/', 1)[1]
                request = Request('http://127.0.0.1:' + str(relay_port) + '/' + endpoint,
                                  headers={'Authorization': 'Bearer ' + token})
                try:
                    with urlopen(request, timeout=3) as response:
                        data = response.read(4_000_001)
                    if len(data) > 4_000_000:
                        raise ValueError('response too large')
                except (OSError, HTTPError, ValueError):
                    self.send_error(502); return
                mime = 'application/json; charset=utf-8'
            else:
                self.send_error(404); return
            self.send_response(200)
            for key, value in {
                'Content-Type': mime, 'Content-Length': str(len(data)), 'Cache-Control': 'no-store',
                'Referrer-Policy': 'no-referrer', 'X-Content-Type-Options': 'nosniff',
                'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; script-src 'nonce-" + nonce + "'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            }.items():
                self.send_header(key, value)
            self.end_headers()
            try:
                self.wfile.write(data)
            except OSError:
                pass
    server = ThreadingHTTPServer(('127.0.0.1', port), Monitor)
    return server, route


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8787)
    args = parser.parse_args()
    server, route = make_server(os.environ.get('IPHONE_BRIDGE_TOKEN'), port=args.port)
    print('Local diagnostic viewer: http://127.0.0.1:' + str(args.port) + route, flush=True)
    server.serve_forever()
