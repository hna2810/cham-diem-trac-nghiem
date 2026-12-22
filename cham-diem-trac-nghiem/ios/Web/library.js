'use strict'
let exams=[],examId='',lastExam=''
const currentExam=()=>exams.find(e=>e.id===examId)
function transaction(work){
 return new Promise((resolve,reject)=>{
  const tx=db.transaction(['sessions','images'],'readwrite')
  tx.oncomplete=resolve
  tx.onabort=()=>reject(Error('Không lưu được. Kiểm tra dung lượng máy.'))
  try{work(tx.objectStore('sessions'),tx.objectStore('images'))}catch(e){tx.abort();reject(e)}
 })
}
function getItem(store,id){
 return new Promise((resolve,reject)=>{
  const q=db.transaction(store).objectStore(store).get(id)
  q.onsuccess=()=>resolve(q.result)
  q.onerror=()=>reject(q.error)
 })
}
function validateExam(code,raw){
 if(code&&code!==raw.slice(6,9))throw Error('Mã trên phiếu '+raw.slice(6,9)+' khác mã đề đã chọn '+code+'. Kiểm tra hoặc đổi đề.')
}
async function commit(nextKey,nextRows,title=currentExam()?.title,code=currentExam()?.code,addImage=null){
 const id=examId||'exam-'+Date.now()+'-'+Math.random().toString(36).slice(2)
 const item={id,title,code,count:nextRows.length}
 const next=exams.filter(x=>x.id!==id)
 next.unshift(item)
 await transaction((sessions,images)=>{
  sessions.put({key:nextKey,rows:nextRows},id)
  sessions.put({exams:next,selected:id},'catalog')
  if(addImage)images.put(addImage,[id,nextRows.length-1])
 })
 exams=next;lastExam=examId=id;key=nextKey;rows=nextRows
}
async function openExam(id){
 busy('Đang mở đề…')
 try{await selectExam(id)}finally{progress.close()}
}
async function selectExam(id){
 if(id){
  const data=await getItem('sessions',id)
  if(!data)throw Error('Không tìm thấy đề. Hãy mở lại ứng dụng.')
  await transaction(s=>s.put({exams,selected:id},'catalog'))
  lastExam=id;key=data.key;rows=data.rows
 }else{key='';rows=[]}
 examId=id;home()
}
async function deleteExam(){
 const item=currentExam()
 if(!confirm('Xóa đề “'+item.title+'”, đáp án và '+rows.length+' bài kèm ảnh? Hãy xuất Excel trước khi xóa.'))return
 const next=exams.filter(x=>x.id!==examId),selected=next[0]?.id||''
 await transaction((sessions,images)=>{
  sessions.delete(examId)
  images.delete(IDBKeyRange.bound([examId,0],[examId,Number.MAX_SAFE_INTEGER]))
  sessions.put({exams:next,selected},'catalog')
 })
 exams=next;lastExam=selected;await openExam(selected)
}
async function getPhoto(index){
 const data=await getItem('images',[examId,index])
 if(!data?.photo)return null
 const s=rows[index].raw.slice(9)
 if(data.marked&&data.version===key+s)return data
 const img=new Image();img.src=data.photo;await img.decode()
 const canvas=document.createElement('canvas');canvas.width=1080;canvas.height=1590
 try{
  canvas.getContext('2d').drawImage(img,0,0,1080,1590)
  // Legacy images and changed answers use the saved clean image.
  return {...data,marked:markedPhoto(canvas,key,s,data.positions)}
 }finally{canvas.width=canvas.height=1;img.src=''}
}
const openDB=indexedDB.open('champhieu-ios',2)
openDB.onupgradeneeded=event=>{
 const database=openDB.result,images=database.createObjectStore('images')
 if(event.oldVersion===0){database.createObjectStore('sessions');return}
 const sessions=openDB.transaction.objectStore('sessions'),q=sessions.get('active')
 q.onsuccess=()=>{
  const old=q.result
  if(!old?.key)return
  const id='legacy'
  const records=old.rows.map(({photo,...row},i)=>{images.put({photo},[id,i]);return row})
  sessions.put({key:old.key,rows:records},id)
  sessions.put({exams:[{id,title:'Đợt chấm cũ',code:'',count:records.length}],selected:id},'catalog')
  sessions.delete('active')
 }
}
openDB.onblocked=()=>main.textContent='Đóng tab Chấm Phiếu cũ rồi mở lại để cập nhật.'
openDB.onerror=()=>main.textContent='Không mở được bộ nhớ. Hãy kiểm tra dung lượng máy và dùng chế độ thường.'
openDB.onsuccess=async()=>{
 db=openDB.result
 db.onversionchange=()=>db.close()
 const catalog=await getItem('sessions','catalog')
 if(catalog){exams=catalog.exams;await openExam(catalog.selected)}
 else home()
}
