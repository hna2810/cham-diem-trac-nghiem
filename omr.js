'use strict'
function readSheet(rgba,w,h){
 const {max,min,abs,round,hypot,floor}=Math,W=1080,H=1590,{M,G}=layout
 if(min(w,h)<500)throw Error('Ảnh quá nhỏ')
 const gray=new Uint8Array(w*h),mask=new Uint8Array(w*h),queue=new Int32Array(w*h)
 const side=max(w,h),k=max(12,floor(side/60)),dots=[],steps=[1,-1,w,-w]
 for(let i=0;i<w*h;i++)gray[i]=(77*rgba[i*4]+150*rgba[i*4+1]+29*rgba[i*4+2])>>8
 for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){
  const i=y*w+x,g=gray[i]
  if(g<=145&&g*100<58*max(gray[i-min(x,k)],gray[i+min(w-1-x,k)],gray[i-w*min(y,k)],gray[i+w*min(h-1-y,k)]))mask[i]=1
 }
 for(let i=0;i<mask.length;i++)if(mask[i]){
  let l=w,r=0,t=h,b=0,n=1,sx=0,sy=0
  queue[0]=i;mask[i]=0
  for(let j=0;j<n;j++){
   let z=queue[j],x=z%w,y=floor(z/w)
   l=min(x,l);r=max(x,r);t=min(t,y);b=max(y,b);sx+=x;sy+=y
   for(let d of steps)if(mask[z+d]){mask[z+d]=0;queue[n++]=z+d}
  }
  let a=r-l+1,c=b-t+1
  if(min(a,c)<side*.0035||max(a,c)>side*.043||max(a,c)>min(a,c)*2.1||n<.53*a*c)continue
  dots.push({x:sx/n,y:sy/n,size:Math.sqrt(n)})
 }
 dots.sort((a,b)=>b.size-a.size);dots.length=min(240,dots.length)
 const ids=new Int32Array(M.length)
 function fit(){
  const a=Array.from({length:8},()=>new Float64Array(9))
  for(let i=0;i<ids.length;i++)if(ids[i]>=0){
   const p=dots[ids[i]],x=M[i][0]/1000,y=M[i][1]/1000
   for(let v of [[x,y,1,0,0,0,-x*p.x,-y*p.x,p.x],[0,0,0,x,y,1,-x*p.y,-y*p.y,p.y]])
    for(let j=0;j<8;j++)for(let k=0;k<9;k++)a[j][k]+=v[j]*v[k]
  }
  for(let j=0;j<8;j++){
   let b=j
   for(let i=j+1;i<8;i++)if(abs(a[i][j])>abs(a[b][j]))b=i
   let v=a[b];a[b]=a[j];a[j]=v
   let s=v[j];if(abs(s)<1e-9)return null
   for(let k=j;k<9;k++)v[k]/=s
   for(let i=0;i<8;i++)if(i!==j){s=a[i][j];for(let k=j;k<9;k++)a[i][k]-=s*v[k]}
  }
  return a.map(v=>v[8])
 }
 function match(f,tol){
  let count=0;ids.fill(-1)
  for(let i=0;i<M.length;i++){
   let x=M[i][0]*.001,y=M[i][1]*.001,z=f[6]*x+f[7]*y+1
   let u=(f[0]*x+f[1]*y+f[2])/z,v=(f[3]*x+f[4]*y+f[5])/z,best=tol*tol
   for(let j=0;j<dots.length;j++){
    let p=dots[j],dx=p.x-u,dy=p.y-v,d=dx*dx+dy*dy
    if(d<best){best=d;ids[i]=j}
   }
   if(ids[i]>=0){if(ids.indexOf(ids[i])!==i)ids[i]=-1;else count++}
  }
  return count
 }
 const cand=[],first=dots.slice(0,22)
 for(let o of first)for(let p of first)for(let q of first){
  let ax=p.x-o.x,ay=p.y-o.y,bx=q.x-o.x,by=q.y-o.y,det=ax*by-ay*bx
  if(det<side*side*.13||abs(ax*bx+ay*by)>det*.42)continue
  let aspect=(bx*bx+by*by)/(ax*ax+ay*ay)
  if(aspect<1.2||aspect>4)continue
  for(let sign of [1,-1]){
   let x=sign>0?.04:1.04,y=sign>0?.04:1.55
   let f=[sign*ax,sign*bx/1.51,0,sign*ay,sign*by/1.51,0,0,0]
   f[2]=o.x-f[0]*x-f[1]*y;f[5]=o.y-f[3]*x-f[4]*y
   f[8]=match(f,side*.045)
   if(f[8]>=7)cand.push(f)
  }
 }
 let f,top=0,matched=0
 for(let trial of cand.sort((a,b)=>b[8]-a[8]).slice(0,100)){
  for(let step of [.045,.032,.023,.016,.011,.009]){
   if(match(trial,side*step)<6)break
   trial=fit();if(!trial)break
   let count=match(trial,side*.011),score=count+match(trial,side*.005)*.3
   if(score>top){top=score;f=trial;matched=count}
  }
  if(matched>=30)break
 }
 if(!f||matched<15)throw Error('Chưa thấy đủ mốc. Chụp rõ bốn góc phiếu.')
 const paper=new Uint8ClampedArray(W*H*4),light=new Uint8Array(W*H),bg=new Uint8Array(W*H),ink=new Uint8Array(W*H)
 for(let y=0,i=0;y<H;y++)for(let x=0;x<W;x++,i++){
  let z=f[6]*x+f[7]*y+1000,u=(f[0]*x+f[1]*y+1000*f[2])/z,v=(f[3]*x+f[4]*y+1000*f[5])/z
  if(u<0||v<0||u>=w-1||v>=h-1)continue
  let at=(floor(v)*w+floor(u))*4;u-=floor(u);v-=floor(v)
  for(let j=0;j<3;j++,at++)paper[4*i+j]=floor((rgba[at]*(1-u)+rgba[at+4]*u)*(1-v)+(rgba[at+w*4]*(1-u)+rgba[at+w*4+4]*u)*v+.5)
  paper[4*i+3]=255;light[i]=(77*paper[4*i]+150*paper[4*i+1]+29*paper[4*i+2])>>8
 }
 for(let y=0;y<H;y+=16)for(let x=0;x<W;x+=16){
  let peak=0
  for(let yy=max(0,y-12);yy<min(H,y+28);yy+=2)for(let xx=max(0,x-12);xx<min(W,x+28);xx+=2)peak=max(peak,light[yy*W+xx])
  for(let yy=y;yy<min(H,y+16);yy++)bg.fill(peak,yy*W+x,yy*W+min(W,x+16))
 }
 let visible=0,green=0,red=0
 for(let [mx,my] of M){
  let i=my*W+mx,s=0
  for(let y=-3;y<=3;y++)for(let x=-3;x<=3;x++)s+=light[i+y*W+x]
  if(s<bg[i]*49*.62)visible++
 }
 if(visible<16)throw Error('Khung phiếu chưa khớp')
 const flags=new Set()
 if(visible<26)flags.add('Mốc bị khuất')
 for(let i=0;i<ink.length;i++){
  let r=paper[4*i],g=paper[4*i+1],b=paper[4*i+2]
  if(i>=580*W&&i<1500*W){if(g-r>45&&g-b>25)green++;if(r-g>65&&r-b>70)red++}
  ink[i]=min(255,max(0,max(r,g,b)-min(r,g,b)-22,200*max(0,bg[i]-light[i])/max(40,bg[i])))
 }
 if(green>4200&&red>350)throw Error('Ảnh có vòng màu chấm điểm. Hãy chọn ảnh gốc.')
 const cells=[],off=[[],[],[],[],[]],digitOffsets=[]
 for(let y=-10;y<=10;y++)for(let x=-10;x<=10;x++){
  let r=hypot(x,y)
  if(r<=6)off[4].push(y*W+x)
  if(r>=7.4&&r<=10)[y<=-.4*abs(x),y>=.4*abs(x),x<=-.4*abs(y),x>=.4*abs(y)].forEach((ok,i)=>{if(ok)off[i].push(y*W+x)})
 }
 function avg(i,k){
  let s=0,arr=off[k]
  for(let j=0;j<arr.length;j++)s+=ink[i+arr[j]]
  return s/arr.length
 }
 function align(list,origin,range,step){
  let top=-1e9,best=origin,scores=new Float64Array(list.length)
  for(let y=-range;y<=range;y+=step)for(let x=-range;x<=range;x+=step){
   let shift=origin+y*W+x,j=0
   for(let c of list){
    let i=c.y*W+c.x+shift
    scores[j++]=min(avg(i,0),avg(i,1),avg(i,2),avg(i,3))-avg(i,4)*.5
   }
   scores.sort()
   let s=scores[floor((scores.length-1)*3/4)]-.015*(x*x+y*y)
   if(s>top){top=s;best=shift}
  }
  return step===1?best:align(list,best,1,1)
 }
 function move(c,shift){
  const dy=round(shift/W)
  c.x+=shift-W*dy;c.y+=dy
  if(c.x<10||c.x>=W-10||c.y<10||c.y>=H-10)throw Error('Phiếu lệch khung')
  c.score=avg(c.y*W+c.x,4);cells.push(c)
 }
 function section(sec,start){
  const blocks=G[sec].map(block=>block.map(([x,y,group,val])=>({x,y,group,value:String.fromCharCode(val)}))),all=blocks.flat()
  if(sec<2){
   let shift=0
   for(let y=0;y<10;y++){
    let around=all.filter(c=>abs(c.value-y)<=1)
    if(sec===0)digitOffsets[y]=shift=align(around,shift,y?4:12,y?1:2)
    else shift=align(around,y?shift:digitOffsets[y],y?3:8,1)
    for(let c of around)if(+c.value===y)move(c,shift)
   }
   return
  }
  const mid=floor(blocks.length/2),base=align(all,start,sec===4?10:16,2)
  let total=0,totalY=0
  for(let dir of [-1,1]){
   let shift=base
   for(let b=dir<0?mid-1:mid;b>=0&&b<blocks.length;b+=dir){
    let block=blocks[b];shift=align(block,shift,sec===4?6:sec===3?10:8,2)
    let sy=round(shift/W);totalY+=sy;total+=shift-sy*W
    if(sec===3){for(let c of block)move(c,shift);continue}
    const a=align(block.filter(c=>c.y<(sec===2?715:1340)),shift,sec===2?4:6,1)
    const d=align(block.filter(c=>c.y>(sec===2?715:1320)),shift,sec===2?4:6,1)
    const ay=round(a/W),dy=round(d/W)
    for(let c of block){
     let t=sec===2?(c.y-654)/122:(c.y-1268)/126
     move(c,round((a-ay*W)*(1-t)+(d-dy*W)*t)+W*round(ay*(1-t)+dy*t))
    }
   }
  }
  if(sec===3)section(4,round(totalY/blocks.length)*W+6*W+round(total/blocks.length))
 }
 for(let i=0;i<4;i++)section(i,0)
 const out=Array(105).fill('_'),limits=[0,6,9,49,81,105],asc=(a,b)=>a-b
 const high=cells.map(c=>c.score).filter(s=>s>75).sort(asc),level=high.length<5?0:high[floor(high.length/2)]
 for(let s=0;s<5;s++){
  let vals=cells.filter(c=>c.group>=limits[s]&&c.group<limits[s+1]).map(c=>c.score).sort(asc)
  const base=vals[floor(vals.length*.4)],low=max(26,base+18,level*.45),sure=max(base+32,level*.62)
  for(let g=limits[s];g<limits[s+1];g++){
   let best=0,next=0,ch='_'
   for(let c of cells)if(c.group===g){
    if(c.score>best){next=best;best=c.score;ch=c.value}else next=max(next,c.score)
   }
   if(best>=low)out[g]=next>=low&&!(best>=sure&&next<best*.55)?'*':ch
   if(best>=low-3&&(best<sure||next>=max(low-3,.35*best)))flags.add(g<6?'SBD':g<9?'Mã đề':g<49?'I.'+(g-8):g<81?'II.'+(1+floor((g-49)/4)):'III.'+(1+floor((g-81)/4)))
  }
 }
 return {raw:out.join(''),flags:[...flags],paper,positions:cells.filter(c=>c.group>=9).map(c=>[c.x,c.y,c.group,c.value.charCodeAt(0)])}
}
function grade(key,s){
 let total=0,mx=0
 for(let i=0;i<40;i++)if(key[i]!=='_'){mx+=25;if(key[i]===s[i])total+=25}
 for(let i=40;i<72;i+=4){
  let n=0,ok=0
  for(let j=i;j<i+4;j++)if(key[j]!=='_'){n++;if(key[j]===s[j])ok++}
  if(n){mx+=100;total+=ok===n?100:[0,10,25,50,100][ok]}
 }
 for(let i=72;i<96;i+=4){
  let v=key.slice(i,i+4).replaceAll('_','')
  if(v){mx+=50;if(v===s.slice(i,i+4).replace(/^_+|_+$/g,''))total+=50}
 }
 if(!mx)throw Error('Chưa có đáp án')
 return (10*total/mx).toFixed(2)
}
