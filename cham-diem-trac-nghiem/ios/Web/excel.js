'use strict'
function zipFiles(parts){
 const chunks=[],entries=[],encode=new TextEncoder()
 const table=Uint32Array.from({length:256},(_,n)=>{
  for(let i=0;i<8;i++)n=n&1?0xedb88320^(n>>>1):n>>>1
  return n
 })
 const le=(n,size=4)=>Array.from({length:size},(_,i)=>n>>>(i*8)&255)
 let offset=0
 for(const [path,content] of Object.entries(parts)){
  const name=encode.encode(path),bytes=typeof content==='string'?encode.encode(content):content
  let crc=-1
  for(const v of bytes)crc=table[(crc^v)&255]^(crc>>>8)
  const header=[20,0,0,0,0,0,0,0,33,0,...le(~crc),...le(bytes.length),...le(bytes.length),...le(name.length,2),0,0]
  const local=Uint8Array.from([80,75,3,4,...header,...name])
  chunks.push(local,bytes)
  entries.push(Uint8Array.from([80,75,1,2,20,0,...header,0,0,0,0,0,0,0,0,0,0,...le(offset),...name]))
  offset+=local.length+bytes.length
 }
 const n=entries.length
 return new Blob([...chunks,...entries,Uint8Array.from([80,75,5,6,0,0,0,0,...le(n,2),...le(n,2),...le(entries.reduce((s,e)=>s+e.length,0)),...le(offset),0,0])],
  {type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})
}
function workbook(key,rows){
 const parts={...excelParts}
 let sheet=excelHeader,pics='',links=''
 const escape=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
 rows.forEach((record,i)=>{
  const n=i+1,{raw,name}=record,s=raw.slice(9)
  const vals=[n,raw.slice(0,6),'',raw.slice(6,9),grade(key,s),warnings(record,key).join(' • '),s.slice(0,40),s.slice(40,72).match(/..../g).join(' '),s.slice(72).match(/..../g).map(x=>x.replace(/^_+|_+$/g,'')||'_').join(' ')]
  sheet+="<row r='"+(n+1)+"' ht='54' customHeight='1'>"
  vals.forEach((v,c)=>{
   sheet+="<c r='"+String.fromCharCode(65+c)+(n+1)+"' s='0' "+(c===0||c===4?"><v>"+v+"</v>":"t='inlineStr'><is><t>"+escape(v)+"</t></is>")+"</c>"
  })
  sheet+='</row>'
  parts['xl/media/name-'+n+'.png']=Uint8Array.from(atob(name.split(',')[1]),v=>v.charCodeAt(0))
  pics+=excelPic.replaceAll('#ID#',n)
  links+="<Relationship Id='rId"+n+"' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image' Target='../media/name-"+n+".png'/>"
 })
 parts['xl/worksheets/sheet1.xml']=sheet+excelTail
 parts['xl/drawings/drawing1.xml']=excelDrawing+pics+'</xdr:wsDr>'
 parts['xl/drawings/_rels/drawing1.xml.rels']="<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"+links+"</Relationships>"
 return zipFiles(parts)
}