"""부지진단 앱 폴더를 열고, 앱이 그린 서울 개요 그림(PNG)을 받아 저장하는 작은 서버 (2026-12-11)

앱을 ?export=1 로 열면(예: http://127.0.0.1:8768/부지진단_앱_v10.html?export=1#gu=11680) 그 구의 메뉴별 지도 색을
8 m/px 그림으로 그려 POST /save?p=데이터/서울/<메뉴>/<구코드>.png 로 보냄 → 이 서버가 앱 폴더 안에 씀.
다른 구를 볼 때 앱은 이 그림들을 이어 붙여 서울 전체를 보여 줌.

실행(과목 폴더에서): python 02_작업/2026-11-22/기말프로젝트_개발여건진단/_스크립트/serve_app_save.py [포트]
"""
import http.server, pathlib, sys, urllib.parse

ROOT = (pathlib.Path(__file__).resolve().parent / "../../../2026-12-09/부지진단_앱").resolve()
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8768


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        p = urllib.parse.parse_qs(u.query).get("p", [""])[0]
        dest = (ROOT / p).resolve()
        ok = u.path == "/save" and p.startswith("데이터/서울/") and p.endswith(".png") and ROOT in dest.parents
        if not ok:
            self.send_response(403); self.end_headers(); return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"앱 폴더 {ROOT} · http://127.0.0.1:{PORT}")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
