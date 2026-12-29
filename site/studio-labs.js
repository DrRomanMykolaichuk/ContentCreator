// Use exactly the same lessons, player, standards checks and exports as Studio.
// Each instance has its own lesson (spec), with CSS isolated from the gallery.
const labs=(()=>{
 const library={items:studioNative,media:clipAssets,schemas}
 /* STUDIO_SHARED */
 function player(spec){
  /* STUDIO_RUNTIME */
  return runModule
 }
 const runModule=player(null) // Studio serializes this function for HTML and SCORM.
 const cache=new Map()
 function mount(host,lesson,commit){
  const key=lesson.code+'-'+lesson.lang
  if(!cache.has(key)){
   const panel=document.createElement('div')
   const shadow=panel.attachShadow({mode:'open'})
   const style=document.createElement('style')
   style.textContent=readerCSS+labCSS+
    ':host{display:block;overflow-wrap:anywhere;--pine:#096859} .box,.row{min-width:0} .lab-ref code{white-space:normal}'
   const content=document.createElement('div')
   if(lesson.code==='T5')content.className='workshop'
   shadow.append(style,content)
   player(lesson)(content,lesson.lang,null,null,commit)
   cache.set(key,panel)
  }
  // Preserve in-progress answers and downloads when the learner returns to a card.
  host.replaceChildren(cache.get(key))
 }
 return {mount,original,produce,studioSkills}
})()

const studioCards=new Map()
for(const item of studioNative){
 const {id,code}=item
 const examples=['uk','en'].map(lang=>labs.original(code,lang))
 studioCards.set(ids.length,{item,examples})
 ids.push(id)
 codes.push(code)
 minutes.push(item.minutes)
 names.push(item.names)
 desc.push(examples.map(d=>d.goal))
 outcomes.push(examples.map(d=>d.goal))
 families.find(f=>f.code===item.family).items.push({id:code,names:item.names})
}
