// From ContentCreator 9037efb. Forward readOnly explicitly to the learner player.
function archive(files){
 const encode=s=>new TextEncoder().encode(s)
 const header=(...entries)=>{
    const b=new Uint8Array(entries.reduce((n,[v,w])=>n+w,0))
    let offset=0
    for(let [v,w] of entries)for(let j=0;j<w;j++)b[offset++]=(v>>>(8*j))&255
    return b
 }
 const short=v=>[v,2],long=v=>[v,4],local=[],directory=[]
 let offset=0,size=0
 for(const [path,body] of Object.entries(files)){
   const name=encode(path),payload=encode(body)
   let crc=-1
   for(const b of payload){crc^=b;for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}
   const shared=[short(20),short(2048),short(0),short(0),short(0x5c21),long(~crc),long(payload.length),long(payload.length),short(name.length),short(0)]
   const start=header(long(0x04034b50),...shared)
   const listing=header(long(0x02014b50),short(20),...shared,short(0),short(0),short(0),long(0),long(offset))
   local.push(start,name,payload);directory.push(listing,name)
   offset+=start.length+name.length+payload.length;size+=listing.length+name.length
 }
 const count=Object.keys(files).length
 const end=header(long(0x06054b50),short(0),short(0),short(count),short(count),long(size),long(offset),short(0))
 return new Blob([...local,...directory,end],{type:'application/zip'})
}
function scoPlayer(root,lang,fn,id){
 const text=(uk,en)=>lang==='uk'?uk:en
 const log=document.getElementById('session'),exit=document.getElementById('exit')
 const say=(a,b)=>{log.textContent=text(a,b)}
 function locate(w){
  for(let n=0;w&&n<32;n++)try{
    if(w.API&&typeof w.API.LMSInitialize==='function')return w.API
    if(w===w.parent)break
    w=w.parent
  }catch{break}
 }
 let api=locate(window),initialized=false,readOnly=false,finished=false,state=null,attempt=null
 if(!api)try{api=locate(window.opener)||locate(window.top.opener)}catch{}
 const start=Date.now()
 function check(method,...args){
   const value=api[method](...args)
   if(method==='LMSGetValue'){
     const code=String(api.LMSGetLastError())
     if(code==='403')return ''
     if(code!=='0')throw Error(code)
     return String(value||'')
   }
   if(String(value)!=='true')throw Error(method)
 }
 const get=k=>check('LMSGetValue',k),set=(k,v)=>check('LMSSetValue',k,String(v))
 const fail=()=>say('LMS не підтвердила операцію. Перевірте збереження.','LMS operation failed. Check whether your work was saved.')
 if(api)try{
   check('LMSInitialize','');initialized=true
   const previous=get('cmi.core.lesson_status'),mode=get('cmi.core.lesson_mode')
   readOnly=['review','browse'].includes(mode)||['passed','failed','completed'].includes(previous)
   if(readOnly||get('cmi.core.entry')==='resume'){
     const saved=get('cmi.suspend_data')
     if(saved){
       const data=JSON.parse(saved)
       if(data.v!==2||data.id!==id||!data.s||!Number.isInteger(data.s.n))throw Error('state')
       state=data.s;attempt=state
     }
   }
   if(readOnly)say('Режим перегляду без змін','Read-only review')
 }catch{readOnly=true;fail()}
 else say('Автономний перегляд без запису в LMS','Offline preview without LMS tracking')
 function commit(s,closing=false){
   attempt=s
   if(!initialized||finished||readOnly)return true
   try{
     const data=JSON.stringify({v:2,id,s})
     if(new TextEncoder().encode(data).length>4096)throw Error('state')
     set('cmi.suspend_data',data)
     set('cmi.core.lesson_location',id+'-'+s.n)
     let status=s.done?'completed':'incomplete'
     if(s.done&&s.score!==null){
       set('cmi.core.score.min',0);set('cmi.core.score.max',100);set('cmi.core.score.raw',s.score)
       status=s.passed===true?'passed':'failed'
     }
     set('cmi.core.lesson_status',status);set('cmi.core.exit',s.done?'':'suspend')
     if(closing){
        const ticks=Math.max(0,Math.floor((Date.now()-start)/10)),pad=(x,n=2)=>String(Math.floor(x)).padStart(n,'0')
        set('cmi.core.session_time',pad(Math.min(9999,ticks/360000),4)+':'+pad(ticks/6000%60)+':'+pad(ticks/100%60)+'.'+pad(ticks%100))
     }
     check('LMSCommit','');say('SCORM 1.2 · Збережено','SCORM 1.2 · Saved');return true
   }catch{fail();return false}
 }
 function finish(force){
   if(!initialized||finished)return
   if(!commit(attempt,true)&&!force)return
   try{check('LMSFinish','');finished=true;exit.hidden=true;root.hidden=true;say('Сеанс завершено. Поверніться до LMS.','Session ended. Return to the LMS.')}catch{fail()}
 }
 if(initialized){
   exit.hidden=false;exit.textContent=readOnly?text('Завершити перегляд','Exit review'):text('Зберегти й вийти','Save and exit')
   exit.onclick=()=>finish(false);window.addEventListener('pagehide',()=>finish(true))
 }
 runModule(root,lang,fn,state,commit,!!api,readOnly)
}

function makePackage(config,lang,spec,runtime,css,schemas){
 const title=config.names[lang==='uk'?0:1].replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
 const key='CC2_'+config.id+'_'+lang
 const manifest='<?xml version="1.0" encoding="UTF-8"?>\n<manifest identifier="'+key+'" version="1.0" xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2" xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">\n<metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>\n<organizations default="ORG"><organization identifier="ORG" structure="hierarchical"><title>'+title+'</title><item identifier="ITEM" identifierref="RES"><title>'+title+'</title></item></organization></organizations>\n<resources><resource identifier="RES" type="webcontent" adlcp:scormtype="sco" href="index.html"><file href="index.html"/></resource></resources></manifest>'
 return {'imsmanifest.xml':manifest,'index.html':renderDoc(config,lang,spec,runtime,css,true),...schemas}
}
