// Standalone visual formats: no network, assets or helpers outside each controller.
function hotspotMap({d,t,s,head,rows,unit,submit,complete,action,note,draw}){
 const cap=d.cap, xy=[[58,66],[157,36],[260,65],[112,143],[228,139]]
 s.seen??=[]
 function visit(k){s.point=k;if(!s.seen.includes(k))s.seen.push(k);draw(false)}
 const region=rows.map(([k,time,q],i)=>{
   action('region'+k,()=>visit(k))
   const [x,y]=xy[i],open=s.point===k
   return '<g data-do="region'+k+'" style="cursor:pointer"><rect x="'+(x-31)+'" y="'+(y-16)+'" width="62" height="32" rx="7" fill="'+(open?'#e3ff79':'#eaf0ff')+'" stroke="#2746bd" stroke-width="2"/><text x="'+x+'" y="'+(y+5)+'" text-anchor="middle">'+k+'</text></g>'
 }).join('')
 const chosen=rows.find(r=>r[0]===s.point)
 let body=head(t('Схема з активними зонами','Hotspot diagram'),t('Огляньте стенди A–E на схемі синтетичної лабораторії. Натисніть ділянку або відповідну кнопку.','Inspect stations A–E on the synthetic lab floor plan. Select a region or its equivalent button.'))
 body+='<figure><svg role="img" aria-label="'+t('Схема п’яти стендів A–E. Еквівалентні кнопки нижче.','Five lab stations A–E. Equivalent controls follow.')+'" class="plot" viewBox="0 0 320 184"><rect x="12" y="12" width="295" height="160" rx="14" fill="#fff" stroke="#b7c6ef"/><path d="M24 102H292" stroke="#a8b6d8" stroke-dasharray="4 3"/>'+region+'</svg><figcaption>'+t('Зони відкривають дані конкретного стенда.','Each zone opens its own station record.')+'</figcaption></figure>'
 body+='<div class="picks">'+rows.map(([k])=>submit('station'+k,t('Стенд ','Station ')+k,()=>visit(k),true,'chip'+(s.point===k?' selected':''))).join('')+'</div>'
 if(chosen){const [k,time,q]=chosen
   body+=note(t('Стенд ','Station ')+k+': '+time+' '+unit+', '+q+'/100. '+(time<=cap?t('Вкладається в ліміт ','Meets the cap of '):t('Не вкладається в ліміт ','Exceeds the cap of '))+cap+' '+unit+'.')
 }
 body+=note(t('Оглянуто стендів: ','Stations inspected: ')+s.seen.length+' / '+rows.length)
 return body+(!s.done?submit('hotspot-finish',t('Завершити огляд','Finish inspection'),()=>complete(),s.seen.length===rows.length):'')
}
function prerequisiteGraph({d,t,s,head,submit,complete,note,draw,unit,pick,toggle}){
 const nodes=[
  ['limit',t('Ліміт','Cap'),[],46,39,t('Встановіть часову межу. Рівність допустима.','Set a time limit. Equality is feasible.')],
  ['metrics',t('Показники','Metrics'),[],46,122,t('Якість максимізуємо; затримку вимірюємо в ','Maximise quality; measure latency in ')+unit+'.'],
  ['screen',t('Відбір','Screen'),['limit'],145,39,t('Відкиньте лише варіанти за лімітом.','Discard only options over the cap.')],
  ['rank',t('Рейтинг','Rank'),['metrics','screen'],226,82,t('Порівняйте якість після відбору.','Compare quality after screening.')],
  ['memo',t('Висновок','Memo'),['rank'],317,82,t('Назвіть варіант і межу чинності рішення.','State the option and the scope of the decision.')]
 ]
 s.seen??=[]
 const ready=x=>x[2].every(k=>s.seen.includes(k))
 const lines=nodes.map(([, ,requires,x,y])=>requires.map(k=>{
   const a=nodes.find(z=>z[0]===k), end=x-39,y0=a[4],start=a[3]+38
   return '<path d="M'+start+' '+y0+'L'+end+' '+y+'" fill="none" stroke="#304be0" stroke-width="2" marker-end="url(#prereq-arrow)"/>'
 }).join('')).join('')
 const shapes=nodes.map(x=>'<g transform="translate('+x[3]+' '+x[4]+')"><rect x="-35" y="-13" width="70" height="26" rx="5" fill="'+(s.seen.includes(x[0])?'#e3ff79':ready(x)?'#eff3ff':'#e1e4ed')+'" stroke="#304be0"/><text y="4" text-anchor="middle" font-size="11">'+x[1]+'</text></g>').join('')
 let body=head(t('Граф передумов','Prerequisite graph'),t('Стрілка веде від передумови до наступного кроку. Відвідуйте доступні вузли, щоб відкрити їхніх наступників.','Each arrow leads from a prerequisite to a successor. Visit available nodes to unlock the next ones.'))
 body+='<svg aria-hidden="true" class="plot" viewBox="0 0 360 155"><defs><marker id="prereq-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#304be0"/></marker></defs>'+lines+shapes+'</svg>'
 body+='<ol>'+nodes.map(x=>'<li><b>'+x[1]+'</b> · '+(x[2].length?t('Передумови: ','Prerequisites: ')+x[2].map(k=>nodes.find(z=>z[0]===k)[1]).join(', '):t('Без передумов','No prerequisites'))+' '+(s.seen.includes(x[0])?'✓':'')+' '+submit('vertex'+x[0],t('Відкрити ','Open ')+x[1],()=>{s.active=x[0];if(!s.seen.includes(x[0]))s.seen.push(x[0]);draw(false)},ready(x),'secondary')+'</li>').join('')+'</ol>'
 if(s.active)body+=note(nodes.find(x=>x[0]===s.active)[5])
 if(s.seen.length===nodes.length){
   const focus=nodes.find(x=>x[0]==='rank'), required=focus[2]
   const label=k=>nodes.find(x=>x[0]===k)[1]
   body+='<section class="sheet"><h3>'+t('Перевірте безпосередні передумови','Check the direct prerequisites')+'</h3><p>'+t('Оберіть усі вузли, з яких стрілка входить прямо у «Рейтинг».','Select every node with an arrow pointing directly into Rank.')+'</p>'
   if(!s.verified)body+=pick('pred',nodes.filter(x=>x[0]!==focus[0]).map(x=>[x[0],x[1]]),s.candidates||[],k=>{s.candidates=toggle(s.candidates||[],k);s.tried=false;draw(false)})+
     submit('pred-check',t('Перевірити множину','Check the set'),()=>{s.tried=true;s.verified=s.candidates.length===required.length&&required.every(k=>s.candidates.includes(k));draw(false)},Boolean(s.candidates?.length))
   if(s.tried&&!s.verified){
     const messages=[]
     if(required.some(k=>!s.candidates.includes(k)))messages.push(t('Бракує принаймні одного вузла з вхідною стрілкою.','At least one node with an incoming arrow is missing.'))
     if(s.candidates.includes('limit'))messages.push(t('Ліміт впливає через «Відбір», а не напряму.','Cap affects Rank through Screen, not directly.'))
     if(s.candidates.includes('memo'))messages.push(t('Висновок стоїть після «Рейтингу», а не перед ним.','Memo follows Rank; it is not a prerequisite.'))
     body+=note(messages.join(' '),true)
   }
   if(s.verified)body+=note(t('Безпосередні передумови: ','Direct prerequisites: ')+required.map(label).join(', ')+'.')
   body+='</section>'
 }
 return body+(!s.done?submit('graph-finish',t('Завершити маршрут','Finish pathway'),()=>complete(),Boolean(s.verified)):'')
}
function layeredMap({d,t,s,head,rows,unit,pick,submit,complete,note,draw}){
 const xy=[[82,51],[153,64],[194,135],[279,62],[286,139]]
 s.layers??=['latency'];s.used??=['latency'];s.zoom??=1
 const layers=[['latency',t('Затримка','Latency')],['quality',t('Якість','Quality')]]
 const target=s.point?xy[rows.findIndex(r=>r[0]===s.point)]:[180,102],w=360/s.zoom,h=202/s.zoom
 const x=Math.min(360-w,Math.max(0,target[0]-w/2)), y=Math.min(202-h,Math.max(0,target[1]-h/2))
 const pins=rows.map(([k,time,q],i)=>{
  const [u,v]=xy[i], sel=s.point===k, val=[s.layers.includes('latency')?time+' '+unit:'',s.layers.includes('quality')?q+'/100':''].filter(Boolean).join(' · ')
  return '<g transform="translate('+u+' '+v+')"><circle r="'+(sel?13:10)+'" fill="'+(sel?'#e3ff79':'#d3dcff')+'" stroke="#304be0" stroke-width="1.6"/><text y="3.5" text-anchor="middle" font-size="9">'+k+'</text>'+(val?'<text y="23" text-anchor="middle" font-size="8" stroke="white" stroke-width="2" paint-order="stroke">'+val+'</text>':'')+'</g>'
 }).join('')
 const shape='<rect width="360" height="202" fill="#f4f7ff"/><path d="M180 4C155 65 226 102 185 196" stroke="#cbe6f1" stroke-width="19" fill="none"/><path d="M18 100 H343 M102 17V186 M255 17V186" stroke="#d7e1f9" stroke-width="7" fill="none"/><rect x="30" y="28" width="42" height="15" rx="4" fill="#d9ebce"/><rect x="265" y="163" width="55" height="15" rx="3" fill="#d9ebce"/>'
 let body=head(t('Інтерактивна карта кампусу','Interactive campus map'),t('Увімкніть шари даних, оберіть стенд для центрування та збільште потрібну ділянку. Позиції на схемі умовні.','Toggle data layers, choose a station as the map centre and zoom the region. Locations are synthetic.'))
 body+=pick('layer',layers,s.layers,k=>{s.layers=s.layers.includes(k)?s.layers.filter(v=>v!==k):s.layers.concat(k);if(s.layers.includes(k)&&!s.used.includes(k))s.used.push(k);draw(false)})
 body+='<svg aria-hidden="true" class="plot" viewBox="'+x+' '+y+' '+w+' '+h+'">'+shape+pins+'</svg>'
 body+=pick('mappin',rows.map(([k])=>[k,t('Центр ','Centre ')+k]),s.point,k=>{s.point=k;draw(false)})
 body+=submit('map-zoomin',t('Збільшити','Zoom in'),()=>{s.zoom+=.5;s.zoomed=true;draw(false)},s.zoom<2,'secondary')+
 submit('map-zoomout',t('Зменшити','Zoom out'),()=>{s.zoom-=.5;draw(false)},s.zoom>1,'secondary')
 const placed=['NW','N','S','NE','SE']
 body+='<details><summary>'+t('Текстовий еквівалент карти','Map text equivalent')+'</summary><ul>'+rows.map(([k,time,q],i)=>'<li>'+k+' · '+t(['північний захід','північ','південь','північний схід','південний схід'][i],placed[i])+': '+time+' '+unit+', '+q+'/100.</li>').join('')+'</ul></details>'
 body+=note(t('Масштаб: ','Zoom: ')+s.zoom+'×. '+t('Активні шари: ','Active layers: ')+(layers.filter(([k])=>s.layers.includes(k)).map(([,v])=>v).join(', ')||t('немає','none'))+'.')
 return body+(!s.done?submit('map-finish',t('Завершити огляд','Finish exploration'),()=>complete(),Boolean(s.used.length===2&&s.point&&s.zoomed)):'')
}
function yawPanorama({t,s,rows,head,range,unit,pick,input,save,submit,complete,note,draw,root,action,btn}){
 s.yaw??=0;s.seen??=[]
 const wrap=a=>((a%360)+360)%360, delta=(a,b)=>wrap(a-b+180)-180
 const station=(i)=>i*360/rows.length
 const near=()=>rows.map((r,i)=>({r,i,angle:delta(station(i),s.yaw)})).filter(v=>Math.abs(v.angle)<=39).sort((a,b)=>Math.abs(a.angle)-Math.abs(b.angle))
 const captions=()=>near().map(({r:[k,time,q]})=>k+' · '+time+' '+unit+' · '+q+'/100').join('; ')||t('Між стендами','Between stations')
 const panorama=()=>{
   const X=a=>180+Math.tan(a*Math.PI/180)*206
   const ticks=Array.from({length:36},(_,i)=>delta(i*10,s.yaw)).filter(a=>Math.abs(a)<=42)
   const tiles=ticks.map(a=>'<path d="M'+X(a)+' 130L'+(180+1.55*(X(a)-180))+' 233" stroke="#9db1e5" fill="none"/>').join('')
   const posts=near().map(({r:[k],angle})=>{
     const width=58*Math.cos(angle*Math.PI/180),x=X(angle)-width/2
     return '<g><path d="M'+x+' 95h'+width+'v60h-'+width+'Z" fill="#eaf0ff" stroke="#304be0" stroke-width="2"/><path d="M'+x+' 155h'+width+'l8 20h-'+(width+16)+'Z" fill="#bac9f3" stroke="#304be0"/><text x="'+X(angle)+'" y="126" text-anchor="middle" font-size="20" font-weight="700">'+k+'</text></g>'
   }).join('')
   return '<rect width="360" height="130" fill="#e9f1ff"/><path d="M0 130h360v103H0Z" fill="#d5dff8"/><path d="M0 151H360M0 178H360M0 217H360" stroke="#9db1e5"/>'+tiles+posts+'<path d="M173 75h14M180 68v14" stroke="#576bad" fill="none"/>'
 }
 const rotate=a=>{s.yaw=wrap(a);draw(false)}
 input(el=>{
   if(el.id!=='yaw')return
   s.yaw=wrap(Number(el.value))
   root.querySelector('#yaw-out').textContent=s.yaw+'°'
   root.querySelector('#yaw-view').innerHTML=panorama()
   root.querySelector('#yaw-caption').textContent=captions()
   const inspect=root.querySelector('[data-do="yaw-inspect"]')
   if(inspect)inspect.disabled=!near().length
   save()
 })
 let body=head(t('Панорама лабораторії 360°','360° lab panorama'),t('Повертайте камеру на будь-який кут. Оглядайте стенди в поточному полі зору або перейдіть до них за текстовим списком.','Rotate the camera to any angle. Inspect stations in the current field of view or jump to them through the text list.'))
 body+='<figure><svg id="yaw-view" aria-hidden="true" class="plot" viewBox="0 0 360 233">'+panorama()+'</svg><figcaption id="yaw-caption" role="status">'+captions()+'</figcaption></figure>'
 body+=range('yaw',t('Кут повороту камери','Camera yaw'),0,359,1,s.yaw,'°')+
 submit('yaw-left',t('Ліворуч на 15°','Turn left 15°'),()=>rotate(s.yaw-15),true,'secondary')+
 submit('yaw-right',t('Праворуч на 15°','Turn right 15°'),()=>rotate(s.yaw+15),true,'secondary')
 body+=pick('yaw-station',rows.map(([k],i)=>[k,k+' · '+station(i)+'°']),null,k=>rotate(station(rows.findIndex(r=>r[0]===k))))
 action('yaw-inspect',()=>{
   const v=near()[0];if(!v)return
   const k=v.r[0];if(!s.seen.includes(k))s.seen.push(k);draw(false)
 })
 body+=btn('yaw-inspect',t('Оглянути видимий стенд','Inspect visible station'),'primary',near().length?'':'disabled')
 body+=note(t('Оглянуто: ','Inspected: ')+(s.seen.join(', ')||t('ще ні','none yet'))+' · '+s.seen.length+'/'+rows.length)
 return body+(!s.done?submit('yaw-finish',t('Завершити екскурсію','Finish tour'),()=>complete(),s.seen.length===rows.length):'')
}
