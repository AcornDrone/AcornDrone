import errno
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
MOCK_DASHBOARD = ROOT / 'dashboard-main.mock.json'


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        """Serve the static frontend and its dashboard mock API."""
        request_path = urlsplit(self.path).path
        if request_path == '/':
            self.path = '/login.html'
            return super().do_GET()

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
