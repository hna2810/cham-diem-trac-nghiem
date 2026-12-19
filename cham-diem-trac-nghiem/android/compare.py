from pathlib import Path
import sys,time
sys.path.insert(0,'app')
import omr,mobile_align
orig=omr._align
for p in Path('bai_thi').glob('*.jpg'):
 rows=[]
 for fn in [mobile_align.align,orig]:
  omr._align=fn
  start=time.monotonic();r=omr.read_image(p)
  print(fn.__name__,round(time.monotonic()-start,3),flush=True)
  rows.append([r[k] for k in ['sbd','made','p1','p2','p3','flags','cells']])
 assert rows[0]==rows[1]
print('MATCH')
