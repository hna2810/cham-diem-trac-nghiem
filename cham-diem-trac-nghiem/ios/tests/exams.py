"""Integration tests using only a generated, fictional answer sheet."""
from pathlib import Path
import sys
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from tempfile import TemporaryDirectory
from io import BytesIO
from base64 import b64decode
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook
from PIL import Image

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

root = Path(__file__).resolve().parents[1] / 'Web'
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/' % server.server_port

# A fresh WebKit profile gets version 1 storage, then the new app upgrades it.
with sync_playwright() as p, TemporaryDirectory() as tmp:
    browser = p.webkit.launch()
    page = browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    page.set_default_timeout(12000)
    page.on('pageerror', lambda e: print('JS ERROR', e))
    page.on('dialog', lambda d: d.accept())
    page.goto(url+'style.css')
    page.evaluate("""async () => new Promise((resolve,reject)=>{
      const q=indexedDB.open('champhieu-ios',1)
      q.onupgradeneeded=()=>q.result.createObjectStore('sessions')
      q.onsuccess=()=>{
        const c=document.createElement('canvas');c.width=1080;c.height=1590
        const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height)
        const key='A'.padEnd(96,'_'),photo=c.toDataURL('image/jpeg')
        const t=q.result.transaction('sessions','readwrite')
        t.objectStore('sessions').put({key,rows:[{raw:'012345001'+key,flags:[],name:c.toDataURL(),photo}]},'active')
        t.oncomplete=()=>{q.result.close();resolve(true)};t.onabort=()=>reject(t.error)
      }
    })""")
    page.goto(url)
    page.wait_for_selector('#gallery')
    page.click('#gallery')
    page.wait_for_selector('#picture img')
    assert page.evaluate('examId==="legacy" && rows.length===1')
    page.click('#close')
    page.click('#newExam')
    page.click('#manual')
    page.fill('#title','Toán & Lý')
    page.fill('#examCode','002')
    page.click('[data-n="0"][data-j="0"]')
    page.click('[data-n="1"][data-j="1"]')
    page.click('[data-n="2"][data-j="2"]')
    page.click('#t1')
    page.click('[data-n="0"][data-j="0"]')
    page.click('#t2')
    page.fill('#num0','1,5')
    page.click('#save')
    page.wait_for_selector('#exams')
    assert page.evaluate('rows.length===0 && exams.length===2')
    exam=page.evaluate('examId')
    # Simulated registered paper, including fiducials and all bubbles.
    png=page.evaluate("""()=>{
      const c=document.createElement('canvas');c.width=1080;c.height=1590
      const ctx=c.getContext('2d');ctx.fillStyle='#f4f4f4';ctx.fillRect(0,0,1080,1590)
      ctx.fillStyle='#111';ctx.strokeStyle='#777';ctx.lineWidth=1.7
      for(const [x,y,big] of layout.M){
       const d=big?20:14;ctx.fillRect(x-d/2,y-d/2,d,d)
      }
      const raw='012345002'+'DB'.padEnd(40,'_')+'S'.padEnd(32,'_')+'2'.padEnd(24,'_')
      for(const [x,y,g,v] of layout.G.flat(2)){
       ctx.beginPath();ctx.arc(x,y,8.5,0,Math.PI*2)
       if(raw[g]===String.fromCharCode(v))ctx.fill()
       else ctx.stroke()
      }
      ctx.font='bold 22px sans-serif';ctx.fillText('HOC SINH MAU',480,356)
      return c.toDataURL().split(',')[1]
    }""")
    image=Path(tmp)/'sample.png'
    image.write_bytes(b64decode(png))
    page.set_input_files('#library',image)
    page.wait_for_selector('#gallery')
    assert page.evaluate('rows[0].raw.slice(0,12)') == '012345002DB_'
    errors=page.evaluate('corrections(key,rows[0].raw.slice(9)).map(e=>e.text)')
    print(errors)
    assert errors==['I.1 · D → A','I.3 · Bỏ trống → C','II.1a · S → Đ','III.1 · 2 → 1,5']
    assert page.evaluate("""async ()=>{
      const r=rows[0]
      try{await saveSheet({...r,raw:'000099003'+key})}catch(e){return e.message.includes('khác mã')}
    }""")
    assert page.evaluate("""async ()=>{
      const r=rows[0]
      try{await saveSheet(r)}catch(e){return e.message.includes('Trùng SBD')}
    }""")
    page.evaluate("""async ()=>{
      const image=await getPhoto(0)
      await saveSheet({...image,...rows[0],raw:'000010002'+key});home()
    }""")
    page.reload()
    page.wait_for_selector('#gallery')
    assert page.evaluate('rows.length===2 && currentExam().code==="002"')
    page.click('#gallery')
    page.wait_for_selector('#picture img')
    page.click('#prev')
    page.wait_for_selector('#picture img')
    assert page.locator('.mistakes span').count()==4
    assert page.evaluate('document.body.scrollWidth<=innerWidth')
    page.click('#close')
    assert page.evaluate("""()=>{
      const x=new StableScan(),frame=(raw,sharp)=>({raw,sharp,flags:[]})
      if(x.add(frame('A',8),0)||x.add(frame('A',2),2000)||x.add(frame('B',1),3900))return false
      if(x.add(frame('B',30),5000)||x.add(frame('B',8),7000)||x.add(frame('B',9),7899))return false
      return x.add(frame('B',4),7900).sharp===30
    }""")
    page.evaluate('navigator.canShare=()=>false')
    with page.expect_download() as download:
        page.click('#export')
    book=Path(tmp)/'results.xlsx'
    download.value.save_as(book)
    if '--sample' in sys.argv:
        shutil.copyfile(book, Path(sys.argv[sys.argv.index('--sample')+1]))
    sheet=load_workbook(book).active
    assert sheet['B2'].value=='012345' and sheet['L2'].value=='Toán & Lý'
    assert sheet['E3'].value==10 and sheet['E2'].value<10
    assert all(e in sheet['K2'].value for e in errors)
    assert {(im.anchor._from.col,im.anchor._from.row) for im in sheet._images}=={(2,1),(9,1),(2,2),(9,2)}
    marked=Image.open(BytesIO(sheet._images[1]._data()))
    assert marked.size==(1080,1590)
    assert sum(1 for x in range(250,300) for y in range(580,630)
               if marked.getpixel((x,y))[0]>marked.getpixel((x,y))[1]+50)>20
    page.click('#editKey')
    page.click('[data-n="0"][data-j="3"]')
    page.click('#save')
    page.wait_for_selector('#gallery')
    assert page.evaluate("""async ()=> (await getPhoto(0)).marked!==(await getItem('images',[examId,0])).marked""")
    page.select_option('#exams','legacy')
    page.wait_for_function('examId==="legacy"')
    assert page.evaluate('key[0]==="A"&&rows.length===1')
    page.select_option('#exams',exam)
    page.wait_for_function('rows.length===2')
    page.click('details summary')
    page.click('#clear')
    page.wait_for_function('exams.length===1 && examId==="legacy"')
    assert page.evaluate('examId==="legacy"&&rows.length===1')
    assert page.evaluate('async id=>!(await getItem("images",[id,0]))',exam)
    browser.close()
    # Drive the live scan loop with a stationary video of the fictional sheet.
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':390,'height':844})
    page.on('dialog',lambda d:d.accept())
    page.goto(url)
    page.click('#manual')
    page.click('[data-n="0"][data-j="3"]')
    page.click('#save')
    page.wait_for_selector('#scan')
    page.evaluate("""async png=>{
      const img=new Image();img.src='data:image/png;base64,'+png;await img.decode()
      const canvas=document.createElement('canvas');canvas.width=1080;canvas.height=1590
      const ctx=canvas.getContext('2d')
      ctx.drawImage(img,0,0)
      navigator.mediaDevices.getUserMedia=async ()=>{
        const stream=canvas.captureStream(8)
        window.drawTimer=setInterval(()=>ctx.drawImage(img,0,0),125)
        return stream
      }
      window.t0=performance.now()
    }""",png)
    page.click('#scan')
    page.wait_for_function('rows.length===1',timeout=20000)
    elapsed=page.evaluate('performance.now()-t0')
    assert elapsed>=4000 and page.evaluate('rows[0].raw.slice(0,9)')=='012345002'
    page.click('#close')
    page.evaluate('clearInterval(window.drawTimer)')
    print('OK simulated live camera, save after',round(elapsed/1000,1),'s including startup')
    browser.close()
    print('OK migration, OMR, exams, isolation, focus, gallery, Excel, correction, deletion')
server.shutdown()
server.server_close()
