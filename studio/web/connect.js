// Pages reuses the demonstration media already in the catalogue. No new video in Git.
async function hydrate(){
 const banner=document.createElement('p')
 banner.id='hydration';banner.className='note'
 banner.textContent=libraryStart==='uk'?'Завантажуємо зразки…':'Loading samples…'
 document.body.prepend(banner)
 const ctrl=new AbortController(),cancel=setTimeout(()=>ctrl.abort(),15000)
 try{
   const response=await fetch('./index.html',{signal:ctrl.signal})
   if(!response.ok)throw Error('Missing catalogue')
   const source=await response.text()
   const line=source.split('\n').find(l=>l.startsWith('const clipAssets='))
   const media=JSON.parse(line.slice('const clipAssets='.length))
   for(let kind of ['audio','video'])if(!Array.isArray(media[kind])||media[kind].length!==2||!media[kind].every(s=>typeof s==='string'&&s.startsWith('data:'+kind+'/')))throw Error('Invalid media')
   library.media=media
   banner.remove()
 }catch{
   banner.textContent=libraryStart==='uk'?'Не вдалося завантажити зразки медіа. Для M2, M3 і P4 додайте власний файл або перезавантажте сторінку.':'Media samples unavailable. For M2, M3 and P4 provide a file or reload this page.'
 }finally{clearTimeout(cancel);document.body.classList.remove('loading')}
}
const libraryStart=new URLSearchParams(location.search).get('lang')==='en'?'en':'uk'
hydrate().then(launchStudio)


// Published, read-only examples are separate from the author's current draft.
const sampleNav=document.createElement('section')
sampleNav.className='panel settings'
sampleNav.style.marginTop='20px'
function updateSamples(){
 const en=document.documentElement.lang==='en', lang=en?'en':'uk'
 const title=document.createElement('h2'),links=document.createElement('div')
 title.textContent=en?'Four-part example · original files':'Приклад із чотирьох елементів · вихідні файли'
 links.className='actions'
 links.style.marginTop='12px'
 for(const [ext,label] of [['.html',en?'Open as learner':'Відкрити як слухач'],['.json',en?'Project JSON':'Проєкт JSON'],['-SCORM12.zip','SCORM 1.2 ZIP']]){
   const a=document.createElement('a')
   a.textContent=label
   a.href='studio/examples/Course-'+lang+ext
   if(ext==='.html'){a.target='_blank';a.rel='noopener'}else a.download=''
   a.style.marginRight='18px'
   links.append(a)
 }
 const title2=document.createElement('h2'),links2=document.createElement('div')
 title2.textContent=en?'From a source · Python and MCP':'Курс із джерела · Python та MCP'
 title2.style.marginTop='22px'
 links2.className='actions';links2.style.marginTop='12px'
 for(const [ext,label] of [['-source.md',en?'Source':'Джерело'],['-plan.json',en?'Plan':'План'],['.html',en?'Open as learner':'Відкрити як слухач'],['.json',en?'Project JSON':'Проєкт JSON'],['-SCORM12.zip','SCORM 1.2 ZIP']]){
   const a=document.createElement('a')
   a.textContent=label;a.href='studio/examples/MCP-'+lang+ext
   if(ext==='.html'){a.rel='noopener';a.target='_blank'}else a.download=''
   a.style.marginRight='18px';links2.append(a)
 }
 sampleNav.replaceChildren(title,links,title2,links2)
}
document.querySelector('#courseMain footer').before(sampleNav)
new MutationObserver(updateSamples).observe(document.documentElement,{attributes:true,attributeFilter:['lang']})
updateSamples()
