function safe(v){return String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')}
function token(d){
 // Stable revision discriminator for SCORM resume, not a security check.
 let a=0;for(const ch of JSON.stringify(d))a=(Math.imul(a,31)+ch.charCodeAt(0))>>>0
 return d.code+'_'+a.toString(36)
}
function renderDoc(config,lang,d,runtime,css,sco){
 const t=(u,e)=>lang==='uk'?u:e
 const lab=d.blocks.some(b=>b.type==='lab')
 if(lab){css+='\n'+labCSS;runtime+='\n'+compareLab.toString()}
 if(d.blocks.some(b=>Object.hasOwn(researchTags,b.type)))runtime+='\n'+researchPlayer.toString()
 const obj=JSON.stringify(d).replace(/</g,'\\u003c')
 const js='const spec='+obj+';\n'+runtime+'\n'+(sco?scoPlayer.toString():'')+'\n'+
  (sco?'scoPlayer':'runModule')+'(document.getElementById("run"),spec.lang,null,'+(sco?JSON.stringify(config.id):'null,()=>{}')+');'
 return '<!doctype html><html lang="'+lang+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+safe(d.title)+'</title><style>'+css+'</style></head><body'+(lab?' class="workshop"':'')+'><main><header><div class="cap">'+safe(d.name)+' · '+d.minutes+t(' хв',' min')+(lab&&d.chapters?' · '+d.chapters.length+t(' елементів',' activities'):'')+'</div><h1>'+safe(d.title)+'</h1><p>'+safe(d.goal)+'</p><p class="meta">'+safe(d.audience)+(d.mode==='score'?t(' · Прохідний бал ',' · Pass mark ')+d.pass+'%':'')+'</p></header><div id="run"></div><footer class="meta">'+safe(d.code)+' · ContentCreator<div id="session" role="status"></div><button id="exit" hidden></button></footer></main><script>'+js+'<\/script></body></html>'
}
function runtimeSource(){
 return [lines,cells,norm,keys].map((fn,i)=>'const '+['lines','cells','norm','keys'][i]+'='+fn.toString()+';').join('\n')+'\nconst gradeTypes='+JSON.stringify(gradeTypes)+';\n'+runModule.toString()
}
function produce(d,kind,from=0){
 const errors=inspect(d)
 if(errors.length)throw Error(errors[0])
 const config={id:kind==='preview'?'preview':token(d),names:[d.title,d.title]}
 const runtime=runtimeSource()
 if(kind==='scorm')requireReview(d)
 if(kind==='scorm')return makePackage(config,d.lang,d,runtime,readerCSS,library.schemas)
 return renderDoc(config,d.lang,kind==='preview'?{...d,preview:true,start:from}:d,runtime,readerCSS,false)
}
function download(blob,name){
 let a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(blob);document.body.append(a);a.click();a.remove()
 setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
