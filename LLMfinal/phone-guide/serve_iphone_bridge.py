"""Time-limited capability-link transfer of one explicitly selected IPA."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ipa', type=Path, default=Path(__file__).parent / 'build/ios-run-44915793539/PhoneGuideBridge-unsigned.ipa')
    parser.add_argument('--port', type=int, default=8784)
    parser.add_argument('--download-name', choices=['PhoneGuideBridge.ipa', 'PhoneGuideCapture.ipa', 'PhoneGuideCapture-Fixed.ipa', 'PhoneGuideCapture-Update.ipa', 'PhoneGuideCapture-Diagnostic07.ipa', 'PhoneGuideCapture-Live08.ipa', 'PhoneGuideCapture-Live08-Reconnect.ipa'], default='PhoneGuideBridge.ipa')
    parser.add_argument('--minutes', type=int, choices=range(1, 61), default=60)
    args = parser.parse_args()
    payload = args.ipa.read_bytes()
    route = '/' + secrets.token_urlsafe(32) + '/' + args.download_name
    deadline = time.monotonic() + args.minutes * 60

    class Download(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def deliver(self, body):
            if self.path != route or time.monotonic() >= deadline:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Disposition', 'attachment; filename="' + args.download_name + '"')
            self.send_header('Content-Length', str(len(payload)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.end_headers()
            if body:
                try:
                    self.wfile.write(payload)
                except OSError:
                    pass

        def do_GET(self):
            self.deliver(True)

        def do_HEAD(self):
            self.deliver(False)

    server = ThreadingHTTPServer(('127.0.0.1', args.port), Download)
    print('IPA download route (expires in ' + str(args.minutes) + ' minutes): ' + route, flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
