"""Short-lived capability page for copying child setup into their own iPhone."""
import argparse
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import time
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', type=Path, required=True)
    parser.add_argument('--port', type=int, default=8785)
    args = parser.parse_args()
    record = json.loads(args.record.read_text(encoding='utf-8-sig'))
    address, token = record['command_url'], record['bridge_token']
    parsed = urlsplit(address)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.path != '/command' or parsed.query or parsed.fragment:
        raise ValueError('Invalid HTTPS command URL')
    if not isinstance(token, str) or not 24 <= len(token) <= 256:
        raise ValueError('Invalid bridge token')
    route = '/setup/' + secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(24)
    deadline = time.monotonic() + 900
    page = '''<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>보조폰 최초 연결</title><style>
body{font:20px system-ui;background:#fff8ee;color:#292224;padding:24px;max-width:520px;margin:auto}
button,input{font:inherit;box-sizing:border-box;width:100%;padding:16px;margin:8px 0;border-radius:14px}
button{background:#357566;color:white;border:0}input{background:white;border:1px solid #bfb4a7}
small{display:block;line-height:1.6}#status{min-height:60px}</style>
<h1>아이폰 13 연결 설정</h1><p>Apple 계정 비밀번호를 입력하는 페이지가 아닙니다.</p>
<label>① 서버 주소</label><input id="address" readonly value="ADDRESS">
<button data-copy="address">서버 주소 복사</button>
<label>② 보조폰 연결 토큰</label><input id="token" type="password" readonly value="TOKEN">
<button data-copy="token">연결 토큰 복사</button><p id="status" role="status"></p>
<small>각 항목을 복사한 뒤 Phone Guide Bridge의 해당 입력란에 붙여 넣으세요.
두 항목 입력 후 ‘설정 저장’ → ‘서버 연결’을 누르세요.
토큰이나 이 페이지 링크는 다른 사람에게 보내지 마세요. 이 페이지는 15분 후 만료됩니다.</small>
<script nonce="NONCE">document.querySelectorAll('[data-copy]').forEach(button=>button.onclick=async()=>{
const field=document.getElementById(button.dataset.copy),status=document.getElementById('status');
try{await navigator.clipboard.writeText(field.value);status.textContent='복사됐습니다. 앱으로 돌아가 해당 입력란에 붙여 넣으세요.';}
catch(e){field.type='text';field.focus();field.select();status.textContent='입력란을 길게 눌러 복사한 뒤 앱에 붙여 넣으세요.';}
});</script></html>'''
    body = page.replace('ADDRESS', html.escape(address, quote=True)).replace('TOKEN', html.escape(token, quote=True)).replace('NONCE', nonce).encode()

    class Setup(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path != route or time.monotonic() >= deadline:
                self.send_error(404)
                return
            self.send_response(200)
            for key, value in {
                'Content-Type': 'text/html; charset=utf-8', 'Content-Length': str(len(body)),
                'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer',
                'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
                'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-" + nonce + "'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
            }.items():
                self.send_header(key, value)
            self.end_headers()
            try:
                self.wfile.write(body)
            except OSError:
                pass

    server = ThreadingHTTPServer(('127.0.0.1', args.port), Setup)
    print('Private setup route (15 minutes): ' + route, flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
