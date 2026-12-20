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

