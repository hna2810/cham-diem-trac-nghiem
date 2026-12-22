'use strict'
const $=id=>document.getElementById(id),main=$('main'),progress=$('progress')
let db,key='',rows=[],mode='',sheetKey=false,stream,watch=0
const icons={
 camera:'M3 7h4l2-3h6l2 3h4v13H3z M16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 grid:'M3 3h18v18H3z M3 9h18M3 15h18M9 3v18M15 3v18',
 photo:'M3 3h18v18H3z M3 17l6-6 4 4 3-3 5 5 M17 7a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
 export:'M12 3v12M7 10l5 5 5-5M4 15v6h16v-6'
}
const icon=id=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="'+icons[id]+'"/></svg>'
function btn(id,title,css='',symbol=''){
 return '<button id="'+id+'" class="'+css+'">'+(symbol?icon(symbol):'')+title+'</button>'
}
function action(id,fn){$(id).onclick=fn}
function menuButton(id,title,subtitle,symbol){
 return btn(id,'<span>'+title+'<small>'+subtitle+'</small></span>','menu',symbol)
}
function busy(msg){
 $('message').textContent=msg
 if(!progress.open)progress.showModal()
}
progress.oncancel=e=>e.preventDefault()
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms))
function examPicker(){
 const bar=document.createElement('div');bar.className='picker line'
 const select=document.createElement('select');select.setAttribute('aria-label','Đề đang chọn');select.id='exams'
 for(const item of exams)select.add(new Option(item.title+(item.code?' · '+item.code:'')+' ('+item.count+')',item.id))
 select.value=examId
 select.onchange=()=>openExam(select.value)
 const create=document.createElement('button');create.id='newExam';create.className='secondary';create.textContent='+ Tạo đề'
 create.onclick=()=>openExam('')
 bar.append(select,create);main.prepend(bar)
}
function showErrors(i){
 const list=corrections(key,rows[i].raw.slice(9))
 return list.length?'<details class="mistakes" open><summary>'+list.length+' lỗi · Bài làm → đáp án</summary><div>'+list.map(e=>'<span>'+e.text+'</span>').join('')+'</div></details>':'<p class="count">Đúng tất cả câu đã chấm</p>'
}
async function gallery(start=rows.length-1){
 mode='gallery';let page=start
 main.innerHTML='<div class="line between"><h2>Ảnh đã chấm</h2>'+btn('close','Đóng','link')+'</div><div id="viewer"></div>'
 action('close',home)
 async function display(i){
  page=i;window.scrollTo(0,0)
  const r=rows[i],viewer=$('viewer')
  viewer.innerHTML='<div class="line between">'+btn('prev','‹ Trước','secondary')+'<b>'+(i+1)+' / '+rows.length+'</b>'+btn('next','Sau ›','secondary')+'</div><p>SBD '+r.raw.slice(0,6)+' · Đề '+r.raw.slice(6,9)+' · <b>'+grade(key,r.raw.slice(9))+' điểm</b></p><div id="picture">Đang mở ảnh…</div><p class="note">Chạm ảnh để phóng to. Xanh là đáp án đúng, đỏ là sai hoặc thiếu.</p>'+showErrors(i)+btn('correct','Kiểm tra và sửa bài','secondary')
  $('prev').disabled=i===0;$('next').disabled=i===rows.length-1
  action('prev',()=>display(i-1));action('next',()=>display(i+1));action('correct',()=>editor(i))
  const data=await getPhoto(i)
  if(mode!=='gallery'||i!==page||viewer!==$('viewer'))return
  if(!data){$('picture').textContent='Không có ảnh phiếu';return}
  const img=new Image();img.src=data.marked;img.alt='Phiếu đã chấm';img.className='paper'
  img.onclick=()=>img.classList.toggle('zoom')
  $('picture').replaceChildren(img)
 }
 await display(start)
}
function warnings(r,k){
 const set=new Set(r.flags)
 if(!/^\d{6}/.test(r.raw))set.add('SBD')
 if(!/^\d{3}$/.test(r.raw.slice(6,9)))set.add('Mã đề')
 if(r.raw.includes('*'))set.add('Tô nhiều')
 const s=r.raw.slice(9)
 for(let i=0;i<72;i++)if(k[i]!=='_'&&s[i]==='_')set.add(i<40?'I.'+(i+1):'II.'+(1+Math.floor((i-40)/4)))
 for(let i=72;i<96;i+=4)if(k.slice(i,i+4)!=='____'&&s.slice(i,i+4)==='____')set.add('III.'+(1+(i-72)/4))
 return [...set]
}
function home(){
 stopCamera();mode='home';window.scrollTo(0,0)
 if(!key){
  main.innerHTML='<section class="hero"><span class="kicker">TẠO ĐỀ MỚI</span><h1>Tạo đáp án</h1><p>Chụp phiếu đáp án đã tô. Kiểm tra từng câu trước khi bắt đầu.</p>'+btn('scanKey','Chụp phiếu đáp án','','camera')+'</section><h2>Cách nhập khác</h2>'+
  menuButton('manual','Nhập theo bảng','A–D, Đúng/Sai và trả lời ngắn','grid')+
  menuButton('photoKey','Chọn ảnh đáp án','Dùng ảnh gốc từ thư viện','photo')+
  '<details><summary>Cài lên màn hình chính</summary><p>Trong Safari, chọn Chia sẻ → Thêm vào MH chính. Mở biểu tượng mới khi còn mạng trước khi chấm. Dữ liệu có thể tách biệt với tab Safari.</p></details><p class="note">Ảnh và điểm lưu trên thiết bị. Xuất Excel trước khi xóa dữ liệu trình duyệt hoặc gỡ ứng dụng.</p>'
  if(exams.length){
   main.insertAdjacentHTML('afterbegin',btn('backExam','‹ Quay lại đề đã lưu','link'))
   action('backExam',()=>openExam(lastExam))
  }
  action('scanKey',()=>scan(true));action('manual',()=>editor());action('photoKey',()=>pick(true))
  return
 }
 const flags=rows.map(r=>warnings(r,key))
 main.innerHTML='<div class="line between"><h1>Bảng điểm</h1>'+btn('editKey','Đáp án','link')+'</div>'+
 '<div class="stats"><div><small>Đã chấm</small><b>'+rows.length+'</b></div><div><small>Cần xem</small><b>'+flags.filter(a=>a.length).length+'</b></div><div><small>Trung bình</small><b>'+(rows.length?(rows.reduce((t,r)=>t+Number(grade(key,r.raw.slice(9))),0)/rows.length).toFixed(2):'—')+'</b></div></div>'+
 '<div class="actions">'+btn('scan','Quét phiếu','primary','camera')+btn('photos','Chọn ảnh','secondary','photo')+'</div>'+
 (rows.length?'<div class="line between">'+btn('gallery','Ảnh đã chấm','link','photo')+btn('export','Xuất Excel','link','export')+'</div>':'<p class="empty">Chụp phiếu hoặc chọn nhiều ảnh.<br>Ảnh họ tên sẽ hiện cạnh điểm.</p>')+
 rows.map((r,i)=>'<button class="card" data-index="'+i+'"><span class="line between"><img class="name" alt="Tên trên phiếu" src="'+r.name+'"><span class="points">'+grade(key,r.raw.slice(9))+'</span></span><small>#'+(i+1)+'　 SBD '+r.raw.slice(0,6)+'　 Đề '+r.raw.slice(6,9)+'</small>'+'<small class="errors">'+corrections(key,r.raw.slice(9)).length+' lỗi</small>'+(flags[i].length?'<div class="warn">Kiểm tra · '+flags[i].join(', ')+'</div>':'')+'</button>').reverse().join('')+
 '<details><summary>Quản lý đề đang chọn</summary><p>Thay đáp án chỉ tính lại điểm của đề này.</p><div class="actions">'+btn('again','Chụp đáp án','secondary')+btn('change','Ảnh đáp án','secondary')+'</div>'+btn('clear','Xóa đề đang chọn','danger')+'</details>'
 action('scan',()=>scan(false));action('photos',()=>pick(false))
 action('editKey',()=>editor());action('again',()=>scan(true));action('change',()=>pick(true))
 examPicker()
 action('clear',deleteExam)
 if(rows.length){action('export',saveBook);action('gallery',()=>gallery())}
 main.querySelectorAll('[data-index]').forEach(el=>el.onclick=()=>editor(+el.dataset.index))
}
function editor(i=-1,source=null){
 mode='edit'
 const isKey=i<0,r=isKey?source:rows[i],s=r?r.raw.slice(9):key||'_'.repeat(96),a=[...s]
 const numbers=Array.from({length:6},(_,n)=>s.slice(72+n*4,76+n*4).replace(/^_+|_+$/g,''))
 main.innerHTML='<div class="line between"><h1>'+(isKey?'Bảng đáp án':'Bài '+(i+1))+'</h1>'+btn('cancel','Hủy','link')+'</div>'+
 (isKey?'<label>Tên đề<input id="title" maxlength="60" placeholder="Ví dụ Toán 12 · Giữa kỳ"></label><label>Mã đề (tùy chọn)<input id="examCode" placeholder="3 chữ số hoặc để trống" inputmode="numeric" maxlength="3"></label><p class="note">Có mã thì chỉ chấm phiếu trùng mã. Bỏ trống câu không dùng.</p>':'<img class="name" alt="Ảnh tên" src="'+r.name+'"><div class="actions"><label>Số báo danh<input id="id" maxlength="6" inputmode="numeric"></label><label>Mã đề<input id="code" maxlength="3" inputmode="numeric"></label></div>')+
 (isKey?(r?'<details><summary>Xem phiếu đã căn thẳng</summary><img class="paper" src="'+r.photo+'" alt="Phiếu"></details>':''):btn('viewMarked','Xem ảnh đã chấm','link')+'<details id="original"><summary>Xem phiếu gốc</summary></details>'+showErrors(i))+
 (r&&r.flags.length?'<div class="warn">Kiểm tra · '+r.flags.join(', ')+'</div>':'')+
 '<div class="sticky"><div class="tabs">'+['I · A–D','II · Đ/S','III · Số'].map((v,j)=>btn('t'+j,v)).join('')+'</div><p class="note" id="hint"></p></div><div id="grid"></div><div class="actions bottom">'+btn('save',isKey?'Lưu đáp án':'Lưu bài','primary')+'</div>'
 if(isKey){
  $('title').value=currentExam()?.title||'Đề '+(exams.length+1)
  const detected=source?.raw.slice(6,9)
  $('examCode').value=currentExam()?.code??(/^\d{3}$/.test(detected)?detected:'')
 }else{
  $('id').value=r.raw.slice(0,6);$('code').value=r.raw.slice(6,9)
  action('viewMarked',()=>gallery(i))
  const original=$('original')
  original.ontoggle=async()=>{
   if(!original.open||original.querySelector('img'))return
   const data=await getItem('images',[examId,i])
   if(data?.photo){const img=new Image();img.className='paper';img.src=data.photo;original.append(img)}
  }
 }
 action('cancel',home)
 function tab(t){
  for(let z=0;z<3;z++)$('t'+z).className=z===t?'selected':''
  $('hint').textContent=['Chọn A–D. Chạm lại để bỏ chọn.','Chạm mỗi ý để chuyển Đúng, Sai hoặc trống.','Mỗi câu tối đa 4 ký tự, kể cả dấu âm và dấu phẩy.'][t]
  let html=''
  if(t!==2)html='<div class="row"><b>Câu</b>'+[...(t?'abcd':'ABCD')].map(l=>'<span>'+l+'</span>').join('')+'</div>'
  for(let n=0;n<[40,8,6][t];n++){
   html+='<div class="row"><b>'+(n+1)+(t===0&&a[n]==='*'?' !':'')+'</b>'
   if(t===2)html+='<input id="num'+n+'" aria-label="Câu '+(n+1)+'" maxlength="4" placeholder="Bỏ trống">'
   else for(let j=0;j<4;j++){
    const v=t?a[40+4*n+j]:a[n],l='ABCD'[j]
    html+='<button data-n="'+n+'" data-j="'+j+'" class="'+(t?v==='D'?'on':v==='_'?'':'no':v===l?'on':'')+'">'+(t?({D:'Đ',S:'S',_:'—','*':'?'})[v]:l)+'</button>'
   }
   html+='</div>'
  }
  $('grid').innerHTML=html
  if(t===2)numbers.forEach((x,j)=>{let el=$('num'+j);el.value=x;el.oninput=()=>numbers[j]=el.value})
  $('grid').querySelectorAll('button').forEach(el=>el.onclick=()=>{
   const n=+el.dataset.n,j=+el.dataset.j
   if(!t){a[n]=a[n]==='ABCD'[j]?'_':'ABCD'[j];el.parentElement.firstChild.textContent=n+1
    for(const b of el.parentElement.querySelectorAll('button'))b.className=b.textContent===a[n]?'on':''
   }else{const p=40+4*n+j;a[p]=a[p]==='D'?'S':a[p]==='S'?'_':'D';el.textContent={D:'Đ',S:'S',_:'—'}[a[p]];el.className=a[p]==='D'?'on':a[p]==='S'?'no':''}
  })
  window.scrollTo(0,0)
 }
 for(let j=0;j<3;j++)action('t'+j,()=>tab(j))
 tab(0)
 action('save',async()=>{
  const values=numbers.map(v=>v.trim().replace('.',','))
  if(values.some(v=>v&&!/^-?\d+(,\d+)?$/.test(v))){tab(2);return alert('Kiểm tra các số phần III.')}
  const val=a.slice(0,72).join('')+values.map(v=>v.padEnd(4,'_')).join('')
  if(isKey){
   if(/^_+$/.test(val)||val.includes('*'))return alert('Nhập đáp án và sửa các ô tô nhiều có dấu ! hoặc ?.')
   const title=$('title').value.trim(),code=$('examCode').value.trim()
   if(!title||!/^(\d{3})?$/.test(code))return alert('Nhập tên đề. Mã đề gồm 3 số hoặc để trống.')
   if(exams.some(e=>e.id!==examId&&e.title.toLowerCase()===title.toLowerCase()&&e.code===code))return alert('Đề này đã tồn tại. Hãy chọn tên hoặc mã khác.')
   if(code&&rows.some(r=>r.raw.slice(6,9)!==code))return alert('Có bài đã lưu khác mã này. Hãy tạo đề mới.')
   if(rows.length&&val!==key&&!confirm('Tính lại điểm '+rows.length+' bài của đề này?'))return
   await commit(val,rows,title,code)
  }else{
   const id=$('id').value,code=$('code').value
   if(!/^[0-9_*]{6}$/.test(id)||!/^[0-9_*]{3}$/.test(code))return alert('SBD cần 6 chữ số, mã đề cần 3 chữ số. Dùng _ cho ô trống.')
   validateExam(currentExam().code,id+code)
   if(duplicate(id,i))return alert('Trùng số báo danh')
   const copy=rows.slice();copy[i]={...r,raw:id+code+val,flags:[]}
   await commit(key,copy)
  }
  home()
 })
}
function duplicate(id,except=-1){
 return /^\d{6}$/.test(id)&&rows.some((r,i)=>i!==except&&r.raw.startsWith(id))
}
function analyze(img,automatic=false){
 const w=img.videoWidth||img.naturalWidth,h=img.videoHeight||img.naturalHeight
 const scale=Math.min(1,2200/Math.max(w,h)),canvas=document.createElement('canvas')
 canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale)
 const ctx=canvas.getContext('2d',{willReadFrequently:true})
 ctx.drawImage(img,0,0,canvas.width,canvas.height)
 const {raw,paper,flags,positions}=readSheet(ctx.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height)
 const sharp=automatic?checkFocus(paper):0
 canvas.width=1080;canvas.height=1590;ctx.putImageData(new ImageData(paper,1080,1590),0,0)
 const photo=canvas.toDataURL('image/jpeg',.84),crop=ctx.getImageData(462,302,290,88)
 canvas.width=290;canvas.height=88;ctx.putImageData(crop,0,0)
 const name=canvas.toDataURL('image/png');canvas.width=canvas.height=1
 if(!name.startsWith('data:image')||!photo.startsWith('data:image'))throw Error('Không lưu được ảnh')
 return {raw,flags,name,photo,positions,sharp}
}
function pick(isKey,camera=false){
 sheetKey=isKey
 const input=$(camera?'camera':'library')
 input.multiple=!camera&&!isKey;input.value='';input.click()
}
async function saveSheet(r){
 validateExam(currentExam().code,r.raw)
 if(duplicate(r.raw.slice(0,6)))throw Error('Trùng SBD '+r.raw.slice(0,6))
 const {raw,flags,name,photo,positions}=r
 if(rows.some(v=>v.raw===raw&&v.name===name))throw Error('Ảnh này đã được lưu')
 const img=new Image();img.src=photo;await img.decode()
 const canvas=document.createElement('canvas');canvas.width=1080;canvas.height=1590
 try{
  canvas.getContext('2d').drawImage(img,0,0)
  const marked=markedPhoto(canvas,key,raw.slice(9),positions)
  await commit(key,rows.concat({raw,flags,name}),undefined,undefined,{photo,positions,marked,version:key+raw.slice(9)})
 }finally{canvas.width=canvas.height=1;img.src=''}
}
async function loadFiles(event){
 const files=Array.from(event.target.files)
 if(!files.length)return
 const failed=[]
 for(let i=0;i<files.length;i++){
  busy('Đang đọc phiếu '+(i+1)+' / '+files.length);await pause(35)
  const url=URL.createObjectURL(files[i])
  try{
   let img=new Image();img.src=url;await img.decode()
   const r=analyze(img);img.src=''
   if(sheetKey){progress.close();editor(-1,r);return}
   await saveSheet(r)
  }catch(e){failed.push('Ảnh '+(i+1)+' · '+e.message)}
  finally{URL.revokeObjectURL(url)}
 }
 progress.close();home()
 if(failed.length)alert('Đã lưu '+(files.length-failed.length)+'/'+files.length+'\n'+failed.join('\n'))
}
$('library').onchange=loadFiles;$('camera').onchange=loadFiles
function stopCamera(){
 watch++;if(stream)stream.getTracks().forEach(t=>t.stop());stream=null
}
async function scan(isKey){
 if(!navigator.mediaDevices?.getUserMedia)return pick(isKey,true)
 mode='camera';const id=++watch
 main.innerHTML='<div class="line between"><h2>'+(isKey?'Quét đáp án':'Quét bài thi')+'</h2>'+btn('close','Đóng','link')+'</div><video muted autoplay playsinline></video><p id="tip">Đặt cả bốn góc vào khung và giữ yên 4 giây.</p><div class="actions">'+btn('snap','Chụp ngay','primary')+btn('fallback','Máy ảnh iPhone','secondary')+'</div>'
 action('close',home);action('fallback',()=>{home();pick(isKey,true)})
 const video=main.querySelector('video');video.style.maxHeight='55vh'
 try{
  const media=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1080}},audio:false})
  if(id!==watch){media.getTracks().forEach(t=>t.stop());return}
  stream=media;video.srcObject=media;video.muted=true;await video.play()
 }catch(e){if(id===watch)$('tip').textContent='Không mở được camera trực tiếp. Chọn Máy ảnh iPhone hoặc dùng ảnh trong thư viện.';return}
 const windowScan=new StableScan()
 let working=false,last=''
 async function frame(manual){
  if(id!==watch||working||!video.videoWidth)return
  working=true
  try{
   const captured=performance.now()
   let r=analyze(video,!manual)
   if(!isKey){
    validateExam(currentExam().code,r.raw)
    if(duplicate(r.raw.slice(0,6))&&r.raw!==last)throw Error('Trùng SBD '+r.raw.slice(0,6)+'. Đổi bài tiếp theo.')
   }
   if(isKey&&/^_+$/.test(r.raw.slice(9)))throw Error('Chưa thấy ô đáp án đã tô.')
   if(!manual&&last===r.raw){windowScan.reset();$('tip').textContent='Đã đọc phiếu này. Đổi bài tiếp theo.';return}
   if(!manual){
    const best=windowScan.add(r,captured)
    if(!best){$('tip').textContent='Giữ yên · Đang chọn ảnh rõ nhất · '+windowScan.remaining+' giây';return}
    r=best
   }
   windowScan.reset()
   if(isKey){stopCamera();editor(-1,r);return}
   const flags=warnings(r,key)
   if(flags.length&&!confirm('Điểm tạm tính '+grade(key,r.raw.slice(9))+' · Kiểm tra '+flags.join(', ')+'. Lưu để xem lại?')){
    last=r.raw;return
   }
   busy('Đang lưu ảnh đã chấm…');try{await saveSheet(r);last=r.raw}finally{progress.close()}
   if(id===watch)$('tip').textContent='Đã lưu bài '+rows.length+' · '+grade(key,r.raw.slice(9))+' điểm'
  }catch(e){windowScan.reset();if(id===watch)$('tip').textContent=e.message}
  finally{working=false}
 }
 action('snap',()=>frame(true))
 while(id===watch){
  const started=performance.now()
  await frame(false)
  await pause(Math.max(90,500-(performance.now()-started)))
 }
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&mode==='camera')home()})
async function saveBook(){
 if(rows.some(r=>warnings(r,key).length)&&!confirm('Còn bài cần kiểm tra. Xuất kèm cảnh báo?'))return
 busy('Đang nhúng ảnh phiếu vào Excel…')
 let book
 try{book=await workbook(key,rows,currentExam().title,getPhoto)}finally{progress.close()}
 const file=new File([book],'Bang-diem-'+currentExam().title.replace(/[^\p{L}\d -]/gu,'_')+(currentExam().code?'-'+currentExam().code:'')+'.xlsx',{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})
 if(navigator.canShare?.({files:[file]})){
  try{await navigator.share({files:[file]});return}catch(e){if(e.name==='AbortError')return}
 }
 const a=document.createElement('a');a.href=URL.createObjectURL(file);a.download=file.name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),60000)
}
window.onunhandledrejection=e=>{progress.close();alert(e.reason?.message||'Không lưu được dữ liệu.')}
if('serviceWorker' in navigator)navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready).then(()=>{$('offline').textContent='Sẵn sàng ngoại tuyến'}).catch(()=>{$('offline').textContent='Chưa lưu ngoại tuyến'})
