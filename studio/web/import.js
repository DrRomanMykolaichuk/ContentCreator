// Read the main Word document only. No external links, macros, embedded code or media are loaded.
async function readTeachingFile(file,lang){
 const t=draftText(lang)
 const invalid=()=>{throw Error(t('Не вдалося прочитати DOCX. Вставте текст вручну.','Cannot read this DOCX. Paste the text instead.'))}
 if(file.size>16*1024*1024)throw Error(t('Файл завеликий. Межа 16 МіБ.','File exceeds 16 MiB.'))
 if(/\.(txt|md|markdown)$/i.test(file.name))return new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer())
 if(!/\.docx$/i.test(file.name))throw Error(t('Оберіть TXT, MD або DOCX. Для інших форматів вставте текст.','Choose TXT, MD or DOCX. Paste text from other formats.'))
 const a=new Uint8Array(await file.arrayBuffer()),v=new DataView(a.buffer)
 const u=i=>v.getUint16(i,true),l=i=>v.getUint32(i,true)
 let end=a.length-22
 while(end>=Math.max(0,a.length-65557)&&l(end)!==0x06054b50)end--
 if(end<Math.max(0,a.length-65557)||u(end+8)>5000)invalid()
 let offset=l(end+16)
 for(let j=0;j<u(end+10);j++){
  if(l(offset)!==0x02014b50)invalid()
  const name=new TextDecoder().decode(a.subarray(offset+46,offset+46+u(offset+28)))
  if(name==='word/document.xml'){
    const start=l(offset+42),size=l(offset+20),method=u(offset+10)
    if(l(start)!==0x04034b50||u(offset+8)&1||![0,8].includes(method)||l(offset+24)>6000000)invalid()
    const first=start+30+u(start+26)+u(start+28)
    if(first+size>a.length)invalid()
    let stream=new Blob([a.subarray(first,first+size)]).stream()
    if(method===8)stream=stream.pipeThrough(new DecompressionStream('deflate-raw'))
    const reader=stream.getReader(),chunks=[]
    let length=0
    for(;;){
      const {done,value}=await reader.read()
      if(done)break
      length+=value.length
      if(length>6000000){await reader.cancel();invalid()}
      chunks.push(value)
    }
    if(length!==l(offset+24))invalid()
    const xml=await new Blob(chunks).text()
    if(/<!DOCTYPE/i.test(xml))invalid()
    const doc=new DOMParser().parseFromString(xml,'application/xml')
    if(doc.querySelector('parsererror'))invalid()
    const nodes=(x,k)=>[...x.getElementsByTagNameNS('*',k)]
    const words=p=>nodes(p,'t').map(x=>x.textContent).join('').trim()
    const paras=[];let number=0
    for(const child of nodes(doc,'body')[0].children){
     if(child.localName==='tbl'){
       for(const tr of nodes(child,'tr'))paras.push(nodes(tr,'tc').map(words).join(' | '))
       continue
     }
     if(child.localName!=='p')continue
     let text=words(child)
     if(!text)continue
     const style=nodes(child,'pStyle')[0]?.getAttribute('w:val')||''
     if(/^Heading|^Title/i.test(style))text='# '+text
     if(nodes(child,'numPr').length&&/ListNumber/i.test(style))text=(++number)+'. '+text
     else number=0
     paras.push(text)
    }
    return paras.join('\n')
  }
  offset+=46+u(offset+28)+u(offset+30)+u(offset+32)
 }
 invalid()
}
