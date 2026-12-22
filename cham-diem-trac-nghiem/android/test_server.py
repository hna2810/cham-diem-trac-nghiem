import sys, tempfile, shutil, threading,json,http.client
from pathlib import Path
sys.path.insert(0,'app')
import mobile as m
with tempfile.TemporaryDirectory() as td:
 root=Path(td)
 shutil.copytree('dap_an',root/'dap_an')
 shutil.copy('cau_hinh.json',root)
 keys,sources=m.cham.load_keys(root,lambda *_:None)
 assert keys
 ex=m.Exam(root,keys,sources)
 srv=m.ThreadingHTTPServer(('127.0.0.1',0),m.Handler)
 srv.exam=ex;srv.pin='12345678'
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 def post(mode,data=b'',prior='',pin=srv.pin):
  h=http.client.HTTPConnection('127.0.0.1',srv.server_port)
  h.request('POST','/'+mode,data,{'X-Code':pin,'X-Prior':prior})
  o=json.load(h.getresponse());h.close();return o
 assert 'error' in post('check',pin='0')
 assert post('check')['ready']
 assert 'error' in post('batch',b'bad')
 files=list(Path('bai_thi').glob('*.jpg'))
 for i,f in enumerate(files):
  data=f.read_bytes()
  if i==0:
   a=post('scan',data)
   print('preview',list(a),a.get('error'))
   assert not ex.rows
   b=post('scan',data,a['token'])
   for _ in range(12):
    if b.get('saved') or b.get('review'): break
    m.time.sleep(.45)
    b=post('scan',data,b['token'])
   if b.get('review'):b=post('save',prior=b['token'])
   assert post('batch',data).get('duplicate')
  else:b=post('batch',data)
  print(i,b.get('saved'),len(b.get('flags',[])),b.get('error'))
  assert b.get('saved')
  r=m.omr.read_image(f)
  assert m.cham.grade(r,keys[ex.rows[-1]['key']],ex.cfg)['diem']==b['score']
 assert (ex.folder/'bang_diem.xlsx').exists()
 # Exercise auto-save and disagreement without altering actual test scores.
 real=m.omr.read_image
 import cv2,numpy as np
 raw=files[0].read_bytes()
 sheet=real(m.omr.imread_bytes(raw))
 rot=cv2.rotate(m.omr.imread_bytes(raw),cv2.ROTATE_90_CLOCKWISE)
 rotated=real(rot)
 print('rotation check', [rotated[k]==sheet[k] for k in ('sbd','made','p1','p2','p3')])
 print('warnings', [s.split(':')[0] for s in sheet['flags']])
 stub=dict(sheet,flags=[],sbd='990099')
 m.omr.read_image=lambda _:stub
 a=post('scan',raw)
 assert not a['review'] and not a['saved']
 stub=dict(stub,sbd='990098')
 b=post('scan',raw,a['token'])
 assert not b['saved']
 c=post('scan',raw,b['token'])
 assert not c['saved']
 for _ in range(12):
  if c.get('saved'): break
  m.time.sleep(.45)
  c=post('scan',raw,c['token'])
 assert c['saved'] and c['count']==len(files)+1
 m.omr.read_image=real
 srv.shutdown()
 print('PASS',len(ex.rows))
