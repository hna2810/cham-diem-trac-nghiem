"""Trang chấm bài trên điện thoại — chạy trên máy tính, điện thoại vào cùng wifi.

Không cần Internet, ảnh không ra khỏi mạng nội bộ.
"""
import io
import json
import socket
import sys
import threading
import traceback
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

import numpy as np

import cham
import omr

ROOT = cham.ROOT
PORT = 8765
LOCK = threading.Lock()
STATE = {'keys': {}, 'src': {}, 'results': [], 'log': []}


def log(msg):
    print(msg)
    STATE['log'].append(msg)


def reload_keys():
    STATE['log'] = []
    STATE['keys'], STATE['src'] = cham.load_keys(ROOT, log)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))       # không gửi gì, chỉ để lấy IP card mạng
        return s.getsockname()[0]
    except OSError:
        return '127.0.0.1'
    finally:
        s.close()


def keys_summary():
    out = []
    for mk, k in STATE['keys'].items():
        out.append({'made': mk, 'src': STATE['src'].get(mk, ''),
                    'p1': sum(1 for a in k['p1'] if a),
                    'p2': sum(1 for q in k['p2'] if any(q)),
                    'p3': sum(1 for s in k['p3'] if s)})
    return out


def write_session_excel(selected=None):
    path = ROOT / 'ket_qua' / ('bang_diem_de_da_chon.xlsx' if selected else 'bang_diem_dien_thoai.xlsx')
    path.parent.mkdir(exist_ok=True)
    try:
        rows = [r for r in STATE['results'] if not selected or r['key'] == selected]
        keys = {k: v for k, v in STATE['keys'].items() if not selected or k == selected}
        cham.write_excel(rows, keys, STATE['src'], path)
    except PermissionError:
        if selected:
            raise
    return path


def qr_svg(text):
    try:
        import qrcode
        import qrcode.image.svg
        img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathImage, box_size=8)
        buf = io.BytesIO()
        img.save(buf)
        return buf.getvalue().decode('utf-8')
    except Exception:
        return ''


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype='text/html; charset=utf-8', extra=None):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False), 'application/json; charset=utf-8')

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/':
            html = (Path(__file__).parent / 'web.html').read_text(encoding='utf-8')
            url = f'http://{lan_ip()}:{PORT}'
            html = html.replace('{{URL}}', url).replace('{{QR}}', qr_svg(url))
            return self._send(200, html)
        if u.path == '/api/state':
            return self._json({'keys': keys_summary(), 'log': STATE['log'],
                               'results': [brief(it) for it in STATE['results']]})
        if u.path.startswith('/img/'):
            name = unquote(u.path[5:])
            p = (ROOT / 'ket_qua' / 'anh_da_cham' / name).resolve()
            if p.parent != (ROOT / 'ket_qua' / 'anh_da_cham').resolve() or not p.exists():
                return self._send(404, 'not found')
            return self._send(200, p.read_bytes(), 'image/jpeg')
        if u.path == '/excel':
            with LOCK:
                try:
                    p = write_session_excel(parse_qs(u.query).get('exam', [None])[0])
                    content = p.read_bytes()
                except PermissionError:
                    return self._send(409, 'Đóng tệp Excel đang mở rồi thử lại.')
            return self._send(200, content,
                              'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                              {'Content-Disposition': "attachment; filename*=UTF-8''" + quote('bảng điểm.xlsx')})
        self._send(404, 'not found')

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get('Content-Length') or 0)
        data = self.rfile.read(n) if n else b''
        try:
            if u.path == '/api/reload':
                with LOCK:
                    reload_keys()
                return self._json({'keys': keys_summary(), 'log': STATE['log']})
            if u.path == '/api/key':          # chụp phiếu đáp án
                stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                with LOCK:
                    im = omr.imread_bytes(data)
                    r = omr.read_image(im)
                    made = r['made'] if r['made'].isdigit() else 'chung'
                    p = ROOT / 'dap_an' / f'dap_an_{made}_{stamp}.jpg'
                    # thay ảnh đáp án cũ cùng mã đề
                    for old in (ROOT / 'dap_an').glob(f'dap_an_{made}_*.jpg'):
                        old.unlink()
                    p.write_bytes(data)
                    reload_keys()
                return self._json({'ok': True, 'made': made, 'keys': keys_summary(), 'log': STATE['log']})
            if u.path == '/api/cham':
                stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
                with LOCK:
                    if not STATE['keys']:
                        return self._json({'ok': False, 'error': 'Chưa có đáp án — chụp phiếu đáp án trước'})
                    src_dir = ROOT / 'bai_thi' / 'dien_thoai'
                    src_dir.mkdir(parents=True, exist_ok=True)
                    raw = src_dir / f'{stamp}.jpg'
                    raw.write_bytes(data)
                    try:
                        it = cham.process(omr.imread_bytes(data), raw.name, STATE['keys'], STATE['src'],
                                          cham.load_cfg(ROOT), cham.load_names(ROOT),
                                          ROOT / 'ket_qua' / 'anh_da_cham',
                                          parse_qs(u.query).get('exam', [None])[0])
                    except ValueError as e:
                        return self._json({'ok': False, 'error': str(e)})
                    it['file'] = f'dien_thoai/{raw.name}'
                    STATE['results'].append(it)
                    write_session_excel()
                return self._json({'ok': True, 'result': brief(it)})
            self._send(404, 'not found')
        except Exception as e:
            traceback.print_exc()
            self._json({'ok': False, 'error': f'Lỗi: {e}'}, 500)


def brief(it):
    g = it.get('g')
    return {'file': it.get('file'), 'sbd': it.get('sbd'), 'made': it.get('made'), 'name': it.get('name'),
            'diem': cham.fmt(g['diem']) if g else None,
            'parts': g and [cham.fmt(g['p1']), cham.fmt(g['p1max']), cham.fmt(g['p2']), cham.fmt(g['p2max']),
                            cham.fmt(g['p3']), cham.fmt(g['p3max'])],
            'flags': it.get('flags', []), 'errors': cham.mistakes(g), 'key': it.get('key'),
            'img': '/img/' + quote(Path(it['out']).name) if it.get('out') else None}


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    reload_keys()
    url = f'http://{lan_ip()}:{PORT}'
    srv = ThreadingHTTPServer(('0.0.0.0', PORT), H)
    print('\n' + '=' * 60)
    print(f'  Điện thoại (cùng wifi) mở:  {url}')
    print('  Hoặc quét mã QR trên trang vừa mở trên máy tính.')
    print('  Nếu Windows hỏi tường lửa: chọn "Allow" cho mạng Private.')
    print('  Đóng cửa sổ này để tắt.')
    print('=' * 60 + '\n')
    if '--no-browser' not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(f'http://127.0.0.1:{PORT}')).start()
    srv.serve_forever()


if __name__ == '__main__':
    main()
