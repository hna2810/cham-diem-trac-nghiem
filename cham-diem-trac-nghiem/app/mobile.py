"""Android LAN companion. One exam per process, one workbook per run."""
import hashlib, json, secrets, threading, time, traceback
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import cv2
import cham, omr
from web import lan_ip
from mobile_align import align
omr._align = align

ROOT = Path(__file__).resolve().parents[1]
PORT = 8766

class Exam:
    def __init__(self, root, keys, sources):
        self.keys, self.sources = keys, sources
        self.names, self.cfg = cham.load_names(root), cham.load_cfg(root)
        self.folder = root / 'ket_qua' / ('Android_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        self.rows, self.seen, self.pending = [], set(), {}
        self.lock = threading.Lock()

    def submit(self, data, mode, prior=''):
        now = time.monotonic()
        self.pending = {k:v for k,v in self.pending.items() if now-v[0] < 180}
        if mode == 'save':
            if prior not in self.pending:
                return {'error':'Phiếu đã hết hạn. Quét lại.'}
            return self.save(prior)
        try:
            image = omr.imread_bytes(data)
            if image is None: raise ValueError()
            r = omr.read_image(image)
        except Exception:
            return {'error':'Chưa đọc được phiếu. Lấy đủ bốn góc và giữ yên.'}
        sbd, code = r['sbd'], r['made']
        key_id = code if code in self.keys else 'chung'
        if key_id not in self.keys:
            return {'error':f'Mã đề {code} chưa có đáp án. Kiểm tra mã đề.'}
        key = self.keys[key_id]
        grade = cham.grade(r, key, self.cfg)
        if not grade['max']: return {'error':'Đáp án trống'}
        grade['_p2full'] = self.cfg['diem_phan_II_theo_so_y_dung'][-1]
        flags = list(r['flags'])
        if not sbd.isdigit(): flags.append('Kiểm tra số báo danh')
        if not code.isdigit() and key_id != 'chung': flags.append('Kiểm tra mã đề')
        identity = (key_id, sbd if sbd.isdigit() else hashlib.sha256(data).hexdigest())
        if identity in self.seen:
            return {'duplicate':True,'error':f'SBD {sbd} đã lưu trong phiên này'}
        signature = (sbd,code,r['p1'],r['p2'],r['p3'])
        label = f"SBD {sbd}  ·  Đề {code}  ·  {grade['diem']:g} điểm"
        result = dict(label=label, flags=flags, score=grade['diem'], saved=False)
        row = dict(file=secrets.token_hex(8)+'.jpg',sbd=sbd,made=code,key=key_id,
                   key_src=self.sources.get(key_id,''),name=self.names.get(sbd,''),
                   flags=flags,note=None,g=grade)
        if mode == 'batch' and flags:
            row['flags'] = ['Cần xem lại'] + flags
        token = secrets.token_hex(12)
        previous = self.pending.pop(prior,None)
        quality = (not flags, -len(flags), cv2.Laplacian(cv2.cvtColor(r['warped'],cv2.COLOR_BGR2GRAY),cv2.CV_32F).var())
        candidate = (now, signature, quality, row, r, data, identity, result)
        same = previous and previous[1] == signature and now - previous[0] <= 2.3
        start, count = (previous[8], previous[9] + 1) if same else (now, 1)
        if same and previous[2] > quality:
            candidate = (now,) + previous[1:8]
        if len(self.pending) >= 6: self.pending.pop(next(iter(self.pending)))
        self.pending[token] = candidate + (start, count)
        ready = count >= 3 and now - start >= 4
        if mode == 'batch' or (ready and not candidate[3]['flags']):
            return self.save(token)
        return dict(candidate[7],token=token,review=bool(ready and candidate[3]['flags']),
                    remaining=max(0, 4 - (now - start)))

    def save(self, token):
        _,_,_,row,r,data,identity,result,_,_ = self.pending[token]
        if identity in self.seen: return {'duplicate':True,'error':'Phiếu đã được lưu'}
        raw, marked = self.folder/'anh_goc', self.folder/'anh_da_cham'
        for d in (raw,marked): d.mkdir(parents=True,exist_ok=True)
        (raw/row['file']).write_bytes(data)
        row['out'] = marked/row['file']
        omr.imwrite(row['out'],cham.annotate(r,self.keys[row['key']],row['g'],row))
        tmp = self.folder/'dang_ghi.xlsx'
        cham.write_excel(self.rows+[row],self.keys,self.sources,tmp)
        tmp.replace(self.folder/'bang_diem.xlsx')
        self.rows.append(row)
        self.seen.add(identity)
        del self.pending[token]
        return dict(result,saved=True,count=len(self.rows))

class Handler(BaseHTTPRequestHandler):
    def reply(self,obj):
        b=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        if not secrets.compare_digest(self.headers.get('X-Code',''),self.server.pin):
            return self.reply({'error':'Sai mã kết nối'})
        mode=self.path.strip('/')
        if mode not in ('check','batch','scan','save'): return self.send_error(404)
        exam=self.server.exam
        if mode=='check':
            return self.reply({'ready':True,'keys':list(exam.keys),'count':len(exam.rows)})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<=n<=8000000: return self.reply({'error':'Ảnh quá lớn'})
            self.connection.settimeout(15)
            data=self.rfile.read(n)
            with exam.lock:
                result=exam.submit(data,mode,self.headers.get('X-Prior',''))
        except PermissionError:
            result={'error':'Đóng bảng điểm Excel trên máy tính rồi thử lại'}
        except Exception:
            traceback.print_exc()
            result={'error':'Lỗi xử lý. Kiểm tra cửa sổ trên PC.'}
        self.reply(result)

if __name__=='__main__':
    keys,sources=cham.load_keys(ROOT)
    if not keys: raise SystemExit('Chưa có đáp án trong dap_an. Thêm đáp án và mở lại.')
    server=ThreadingHTTPServer(('0.0.0.0',PORT),Handler)
    server.exam=Exam(ROOT,keys,sources)
    server.pin=str(secrets.randbelow(90000000)+10000000)
    print(f'\nIP máy tính: {lan_ip()}   Mã kết nối: {server.pin}\nĐáp án: {list(keys)}\nKết quả: {server.exam.folder}\nGiữ cửa sổ mở. Ctrl+C để dừng.',flush=True)
    server.serve_forever()
