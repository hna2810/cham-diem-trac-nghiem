'use strict'
// Use the same active positions and numeric alignment as grade().
function corrections(k,s){
 const errors=[]
 for(let i=0;i<96;i+=i<72?1:4){
  const part=i<40?'I.'+(i+1):i<72?'II.'+(1+Math.floor((i-40)/4))+'abcd'[(i-40)%4]:'III.'+(1+(i-72)/4)
  const value=x=>i<72?x[i].replace('_',''):x.slice(i,i+4).replace(/^_+|_+$/g,'')
  const got=value(s),want=value(k)
  if(!want||got===want)continue
  const show=x=>i>=40&&i<72&&x==='D'?'Đ':x
  const reason=!got?'Bỏ trống':got.includes('*')?'Tô nhiều':show(got)
  errors.push({i,got,want,text:part+' · '+reason+' → '+show(want)})
 }
 return errors
}
function markedPhoto(canvas,k,s,positions){
 const ctx=canvas.getContext('2d'),red='#db1839',green='#00834e'
 const groups=Array.from({length:96},()=>[])
 for(const [x,y,g,v] of positions||layout.G.slice(2).flat(2))groups[g-9].push({x,y,v:String.fromCharCode(v)})
 const ring=(c,color,cross=false)=>{
  ctx.strokeStyle=color;ctx.lineWidth=3;ctx.beginPath()
  ctx.arc(c.x,c.y,10.5,0,Math.PI*2);ctx.stroke()
  if(cross){
   ctx.beginPath();ctx.moveTo(c.x-7,c.y-7);ctx.lineTo(c.x+7,c.y+7)
   ctx.moveTo(c.x-7,c.y+7);ctx.lineTo(c.x+7,c.y-7);ctx.stroke()
  }
 }
 for(let i=0;i<72;i++)if(k[i]!=='_'){
  for(const c of groups[i]){
   if(c.v===k[i])ring(c,green)
   else if(c.v===s[i])ring(c,red,true)
  }
  if(s[i]==='_'||s[i]==='*'){
   const c=groups[i][0];ctx.fillStyle=red;ctx.font='bold 21px sans-serif'
   ctx.fillText(s[i]==='_'?'–':'!',c.x-24,c.y+7)
  }
 }
 for(let i=72;i<96;i+=4){
  const want=k.slice(i,i+4).replaceAll('_','')
  if(!want)continue
  const ok=want===s.slice(i,i+4).replace(/^_+|_+$/g,'')
  const cells=groups.slice(i,i+4).flat(),xs=cells.map(c=>c.x),ys=cells.map(c=>c.y)
  const l=Math.min(...xs)-14,t=Math.min(...ys)-14,r=Math.max(...xs)+14,b=Math.max(...ys)+14
  ctx.lineWidth=3;ctx.strokeStyle=ok?green:red;ctx.strokeRect(l,t,r-l,b-t)
  ctx.fillStyle=ok?green:red;ctx.fillRect(l,b,r-l,28)
  ctx.fillStyle='white';ctx.font='bold 20px sans-serif';ctx.fillText((ok?'✓ ':'→ ')+want,l+6,b+21)
 }
 ctx.fillStyle='#073f40';ctx.fillRect(70,1505,940,56)
 ctx.fillStyle='white';ctx.font='bold 24px sans-serif'
 ctx.fillText(grade(k,s)+' / 10     •     '+corrections(k,s).length+' lỗi     •     Xanh  Đáp án đúng      Đỏ  Sai / thiếu',95,1542)
 const jpeg=canvas.toDataURL('image/jpeg',.89)
 if(!jpeg.startsWith('data:image/jpeg'))throw Error('Không tạo được ảnh đã chấm')
 return jpeg
}
// Only count uninterrupted reads of one sheet. Prefer fewer doubtful bubbles, then focus.
class StableScan{
 reset(){this.best=null;this.count=0}
 add(candidate,now){
  if(!this.best||this.best.raw!==candidate.raw||now-this.last>2300){
   this.reset();this.start=now
  }
  this.last=now;this.count++
  if(!this.best||candidate.flags.length<this.best.flags.length||
    (candidate.flags.length===this.best.flags.length&&candidate.sharp>this.best.sharp))this.best=candidate
  this.remaining=Math.max(0,Math.ceil((4000-now+this.start)/1000))
  return this.remaining===0&&this.count>=3?this.best:null
 }
}
function checkFocus(paper){
 let n=0,sum=0,lap=0
 for(let y=580;y<1470;y+=4)for(let x=80;x<1000;x+=4){
  const i=4*(y*1080+x)+1,v=paper[i]
  const d=4*v-paper[i-4]-paper[i+4]-paper[i-4320]-paper[i+4320]
  n++;sum+=v;lap+=d*d
 }
 if(sum/n<55||sum/n>250||lap/n<9)throw Error('Ảnh mờ hoặc lóa. Điều chỉnh ánh sáng và giữ yên máy.')
 return lap/n
}
