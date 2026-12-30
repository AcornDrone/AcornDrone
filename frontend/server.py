import errno
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
BACKEND_API = os.environ.get('BACKEND_API_URL', 'http://127.0.0.1:8000').rstrip('/')
MAX_BODY_BYTES = 10 * 1024 * 1024
BLOCKED_STATIC_NAMES = frozenset({'server.py', 'README.md', 'drone_v0.1.0.html'})


def _is_blocked_static_path(request_path: str) -> bool:
    parts = [part for part in request_path.split('/') if part]
    if not parts:
        return False
    if any(part.startswith('.') or part == '__pycache__' for part in parts):
        return True
    return len(parts) == 1 and parts[0] in BLOCKED_STATIC_NAMES


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def _proxy_request(self, method: str, target_path: str, unavailable_message: bytes, body: bytes | None = None):
        headers = {
            'Authorization': self.headers.get('Authorization', ''),
            'Accept': 'application/json',
        }
        if body is not None:
            headers['Content-Type'] = self.headers.get('Content-Type', 'application/json')

        request = Request(
            f'{BACKEND_API}{target_path}',
            data=body,
            method=method,
            headers=headers,
        )
        try:
            with urlopen(request, timeout=10) as response:
                response_body = response.read()
                status = response.status
                content_type = response.headers.get('Content-Type', 'application/json')
        except HTTPError as error:
            response_body = error.read()
            status = error.code
            content_type = error.headers.get('Content-Type', 'application/json')
        except URLError:
            response_body = unavailable_message
            status = 503
            content_type = 'application/json'

        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(response_body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(response_body)

    def do_GET(self):
        """Serve the static frontend and proxy API requests to FastAPI."""
        parsed = urlsplit(self.path)
        request_path = parsed.path
        target_path = f'{parsed.path}?{parsed.query}' if parsed.query else parsed.path

        if request_path == '/':
            self.path = '/login.html'
            return super().do_GET()

        if request_path.startswith('/api/cctv'):
            self._proxy_request(
                'GET',
                target_path,
                b'{"detail":"FastAPI CCTV server is unavailable."}',
            )
            return

        if request_path.startswith('/api/dashboard/'):
            self._proxy_request(
                'GET',
                target_path,
                b'{"detail":"FastAPI dashboard server is unavailable."}',
            )
            return

        if request_path.startswith(('/api/reports', '/api/notices', '/api/faqs')):
            self._proxy_request(
                'GET',
                target_path,
                b'{"detail":"FastAPI board server is unavailable."}',
            )
            return

        if _is_blocked_static_path(request_path):
            self.send_error(404)
            return

        return super().do_GET()

    def _read_body(self):
        raw_length = self.headers.get('Content-Length', '0')
        try:
            content_length = int(raw_length)
        except ValueError:
            self.send_error(400, 'Invalid Content-Length')
            return None
        if content_length < 0 or content_length > MAX_BODY_BYTES:
            self.send_error(413, 'Request body too large')
            return None
        return self.rfile.read(content_length)

    def _proxy_with_body(self, method: str, allowed_prefixes: tuple[str, ...]):
        parsed = urlsplit(self.path)
        request_path = parsed.path
        target_path = f'{parsed.path}?{parsed.query}' if parsed.query else parsed.path
        if not request_path.startswith(allowed_prefixes):
            self.send_error(404)
            return
        body = self._read_body()
        if body is None:
            return
        self._proxy_request(
            method,
            target_path,
            '{"success":false,"message":"백엔드 서버에 연결할 수 없습니다."}'.encode('utf-8'),
            body=body,
        )

    def do_POST(self):
        """Proxy POST requests to the FastAPI backend."""
        self._proxy_with_body('POST', ('/api/auth/', '/api/reports'))

    def do_PATCH(self):
        """Proxy PATCH requests to the FastAPI backend."""
        self._proxy_with_body('PATCH', ('/api/reports/', '/api/drones/'))

    def do_DELETE(self):
        """Proxy DELETE requests to the FastAPI backend."""
        parsed = urlsplit(self.path)
        request_path = parsed.path
        target_path = f'{parsed.path}?{parsed.query}' if parsed.query else parsed.path
        if not request_path.startswith('/api/reports/'):
            self.send_error(404)
            return
        self._proxy_request(
            'DELETE',
            target_path,
            '{"success":false,"message":"백엔드 서버에 연결할 수 없습니다."}'.encode('utf-8'),
        )


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '4173'))
    try:
        with ThreadingHTTPServer(('127.0.0.1', port), DashboardHandler) as server:
            print(f'로그인_화면 http://127.0.0.1:{server.server_port}/', flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
        raise SystemExit(
            f'{port}번 포트가 이미 사용 중입니다. 실행 중인 서버를 열거나 '
            'PORT=0 python3 server.py로 빈 포트를 자동으로 선택하세요.'
        ) from None
