import errno
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
MOCK_DASHBOARD = ROOT / 'dashboard-main.mock.json'
BACKEND_API = os.environ.get('BACKEND_API_URL', 'http://127.0.0.1:8000')


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        """Serve the static frontend and its dashboard mock API."""
        request_path = urlsplit(self.path).path
        if request_path == '/':
            self.path = '/login.html'
            return super().do_GET()

        if request_path.startswith('/api/cctv'):
            request = Request(
                f'{BACKEND_API}{request_path}',
                method='GET',
                headers={
                    'Authorization': self.headers.get('Authorization', ''),
                    'Accept': 'application/json',
                },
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
                response_body = b'{"detail":"FastAPI CCTV server is unavailable."}'
                status = 503
                content_type = 'application/json'

            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(response_body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(response_body)
            return

        if request_path.startswith('/api/dashboard/'):
            request = Request(
                f'{BACKEND_API}{request_path}',
                method='GET',
                headers={
                    'Authorization': self.headers.get('Authorization', ''),
                    'Accept': 'application/json',
                },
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
                response_body = b'{"detail":"FastAPI dashboard server is unavailable."}'
                status = 503
                content_type = 'application/json'

            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(response_body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(response_body)
            return

        if request_path != '/api/dashboard/main':
            return super().do_GET()

        try:
            body = MOCK_DASHBOARD.read_bytes()
        except OSError:
            self.send_error(500, 'Could not read the response file')
            return

        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        """Proxy authentication requests to the FastAPI backend."""
        request_path = urlsplit(self.path).path
        if not request_path.startswith('/api/auth/'):
            self.send_error(404)
            return

        content_length = int(self.headers.get('Content-Length', '0'))
        body = self.rfile.read(content_length)
        request = Request(
            f'{BACKEND_API}{request_path}',
            data=body,
            method='POST',
            headers={
                'Content-Type': self.headers.get('Content-Type', 'application/json'),
                'Accept': 'application/json',
                'Authorization': self.headers.get('Authorization', ''),
            },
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
            response_body = '{"success":false,"message":"백엔드 서버에 연결할 수 없습니다."}'.encode('utf-8')
            status = 503
            content_type = 'application/json'

        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(response_body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(response_body)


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
